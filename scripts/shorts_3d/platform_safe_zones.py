"""Platform UI safe zones, static-hold (dead air) detection, and caption dwell checks.

Adapted from patterns in kajisho5/ffmpeg-skill (_platforms.py, _common/wrap.py),
heygen-com/hyperframes (sweep_static), and alexgreensh/anidoodle (craft-bar.md).
"""
import unicodedata

# Approximate per-character em widths for proportional sans-serif (Arial Black / Kantumruy).
_NARROW_EM = frozenset("iljtfrI1.,;:'|! ")
_WIDE_EM = frozenset("mwMW@#%&QOG")

# Fractions of 1080x1920 covered by each platform's persistent mobile UI chrome.
PLATFORM_SAFE_MARGINS = {
    'youtube_shorts': {'top': 0.10, 'bottom': 0.20, 'left': 0.04, 'right': 0.14},
    'tiktok': {'top': 0.11, 'bottom': 0.24, 'left': 0.04, 'right': 0.15},
    'reels': {'top': 0.11, 'bottom': 0.22, 'left': 0.04, 'right': 0.14},
}

# Union of all three vertical platforms so one render stays readable everywhere.
PLATFORM_SAFE_MARGINS['vertical_union'] = {
    edge: max(p[edge] for p in (
        PLATFORM_SAFE_MARGINS['youtube_shorts'],
        PLATFORM_SAFE_MARGINS['tiktok'],
        PLATFORM_SAFE_MARGINS['reels'],
    ))
    for edge in ('top', 'bottom', 'left', 'right')
}


def safe_bounds(platform='vertical_union', width=1080, height=1920):
    """Return pixel bounds (x_min, y_min, x_max, y_max) clear of platform UI chrome."""
    margins = PLATFORM_SAFE_MARGINS[platform]
    return (
        int(round(margins['left'] * width)),
        int(round(margins['top'] * height)),
        int(round((1.0 - margins['right']) * width)),
        int(round((1.0 - margins['bottom']) * height)),
    )


def check_point_safe(x, y, platform='vertical_union', width=1080, height=1920):
    """Return list of violated edge names if (x, y) falls inside platform UI chrome."""
    x_min, y_min, x_max, y_max = safe_bounds(platform, width, height)
    violations = []
    if x < x_min:
        violations.append('left')
    if x > x_max:
        violations.append('right')
    if y < y_min:
        violations.append('top')
    if y > y_max:
        violations.append('bottom')
    return violations


def detect_static_holds(deltas, fps=30, min_hold_sec=1.2, threshold=0.05):
    """Find contiguous spans where frame-to-frame luma delta stays below threshold."""
    min_frames = max(2, int(round(min_hold_sec * fps)))
    holds = []
    run_start = None
    for idx, delta in enumerate(deltas):
        if idx == 0:
            continue
        if delta < threshold:
            if run_start is None:
                run_start = idx + 1
        else:
            if run_start is not None:
                length = (idx + 1) - run_start
                if length >= min_frames:
                    holds.append({
                        'startFrame': run_start,
                        'endFrame': idx,
                        'durationSec': round(length / fps, 2),
                    })
                run_start = None
    if run_start is not None:
        length = (len(deltas) + 1) - run_start
        if length >= min_frames:
            holds.append({
                'startFrame': run_start,
                'endFrame': len(deltas),
                'durationSec': round(length / fps, 2),
            })
    return holds


def check_caption_dwell(cards, fps=30, min_sec=0.35):
    """Return cards whose on-screen duration is below min_sec."""
    too_fast = []
    for card in cards or []:
        frames = int(card['last']) - int(card['first']) + 1
        dur = round(frames / fps, 3)
        if dur < min_sec:
            too_fast.append({
                'id': card.get('id'),
                'frame': int(card['first']),
                'durationSec': dur,
                'text': card.get('text', ''),
            })
    return too_fast


def measure_text_em(text):
    """Estimate visual width in em, ignoring zero-width combining marks (e.g. Khmer vowels/coeng)."""
    total = 0.0
    for ch in text:
        if unicodedata.combining(ch) or unicodedata.category(ch) in ('Mn', 'Mc'):
            continue
        if ch in _NARROW_EM:
            total += 0.36
        elif ch in _WIDE_EM:
            total += 0.88
        elif ch.isupper() or ch.isdigit():
            total += 0.68
        else:
            total += 0.58
    return round(total, 3)


def wrap_caption_line(text, max_em=14.0):
    """Balance a single caption card into two lines when its visual em width exceeds max_em."""
    if '\n' in text or ' ' not in text or measure_text_em(text) <= max_em:
        return text
    spaces = [i for i, ch in enumerate(text) if ch == ' ']
    best = min(
        spaces,
        key=lambda idx: abs(measure_text_em(text[:idx]) - measure_text_em(text[idx + 1:])),
    )
    return text[:best] + '\n' + text[best + 1:]
