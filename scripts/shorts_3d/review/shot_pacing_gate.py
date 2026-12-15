"""Pre-render anti-slideshow, cue alignment, and TTS punctuation-leak gates.

Clean-room implementation inspired by OpenMontage's variation/pacing/transcript
gates, adapted for Samleng 3D Studio shot blueprints and timelines.
"""
import re

TTS_PUNCTUATION_LEAK_WORDS = frozenset({
    'dot', 'ellipsis', 'asterisk', 'slash', 'backslash', 'underscore', 'hashtag',
})

_STATIC_CAMERAS = frozenset({'static', 'locked', 'hold', 'none', ''})


def check_shot_variation(shots):
    """Detect slideshow risks: >=3 identical consecutive shots, >60% static, or missing reveal."""
    issues = []
    if not shots:
        return [{'code': 'empty_shots', 'message': 'Blueprint contains zero shots.'}]

    consec = 1
    prev_size = None
    static_count = 0
    has_reveal = False

    for idx, shot in enumerate(shots):
        size = str(shot.get('shotSize') or shot.get('shot_size') or shot.get('framing') or 'medium').lower()
        cam = str(shot.get('camera') or shot.get('camera_movement') or '').lower()
        beat = str(shot.get('beat') or '').lower()

        if size == prev_size:
            consec += 1
            if consec == 3:
                issues.append({
                    'code': 'repetitive_shot_size',
                    'shotIndex': idx,
                    'message': f'3+ consecutive "{size}" shots starting around shot {idx - 2}',
                })
        else:
            consec = 1
        prev_size = size

        if cam in _STATIC_CAMERAS:
            static_count += 1
        if beat in ('reveal', 'hero_moment', 'cutaway') or shot.get('heroMoment'):
            has_reveal = True

    static_ratio = static_count / len(shots)
    if len(shots) >= 4 and static_ratio > 0.60:
        issues.append({
            'code': 'excessive_static_camera',
            'ratio': round(static_ratio, 2),
            'message': f'{round(static_ratio * 100)}% of shots have static camera (> 60% slideshow risk)',
        })

    if len(shots) >= 4 and not has_reveal:
        issues.append({
            'code': 'missing_hero_reveal',
            'message': 'No reveal/cutaway/heroMoment shot found in sequence.',
        })

    return issues


def check_cue_alignment(visual_times, cue_times, tolerance_sec=1.0):
    """Assert every narration cue has a visual event/cut within +/- tolerance_sec."""
    if not cue_times:
        return []
    if not visual_times:
        return [{'code': 'no_visual_events', 'message': 'No visual timestamps available for cue alignment.'}]

    drifts = []
    for idx, cue_t in enumerate(cue_times):
        nearest = min(abs(float(cue_t) - float(vt)) for vt in visual_times)
        if nearest > tolerance_sec:
            drifts.append({
                'code': 'cue_visual_drift',
                'cueIndex': idx,
                'cueSec': round(float(cue_t), 3),
                'nearestDeltaSec': round(nearest, 3),
                'message': f'Narration cue {idx} at {cue_t:.2f}s has no visual landmark within {tolerance_sec}s (nearest {nearest:.2f}s)',
            })
    return drifts


def check_tts_punctuation_leaks(transcript_text, source_text):
    """Catch TTS reading punctuation aloud (e.g. '...' -> 'dot') when absent from source."""
    if not transcript_text or not source_text:
        return []
    src_words = set(re.findall(r'[a-z]+', source_text.lower()))
    stt_words = re.findall(r'[a-z]+', transcript_text.lower())
    leaks = sorted({w for w in stt_words if w in TTS_PUNCTUATION_LEAK_WORDS and w not in src_words})
    if not leaks:
        return []
    return [{
        'code': 'tts_punctuation_leak',
        'words': leaks,
        'message': f'TTS spoke punctuation word(s) absent from script: {", ".join(leaks)}',
    }]
