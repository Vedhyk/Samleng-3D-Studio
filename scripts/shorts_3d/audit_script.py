"""Automated Viral 3D Shorts Script Auditor (Gate 1 before Blender rendering)."""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

PIVOTS = re.compile(r'\b(but|until|problem|catch|except|fix|trick|wait|trouble|instead|why|how)\b', re.I)
NUMS = re.compile(r'\b(\d[\d,.]*|six|nine|twelve|forty|sixty|ninety)\b', re.I)
HEDGE = re.compile(r'\b(today we|in this video|let me show you|smash that like|hit the bell|welcome back|hey guys|delve|tapestry|game-changer|seamlessly)\b', re.I)
SLOW_OPEN = re.compile(r'^(welcome|hello|hey guys|today|in this video)\b', re.I)


def audit_beats(name, beats):
    """Audit a list of (start, end, stage, text) beats against the V3 Viral Benchmark."""
    if not beats:
        raise ValueError('Missing beats')
    seen=set()
    prev=0
    for a,b,stage,txt in beats:
        if a!=prev or b<=a or stage in seen or not all(c.strip() for c in txt.split('|')):
            raise ValueError(f'Invalid beat: {stage}')
        seen.add(stage)
        prev=b
    dur = beats[-1][1]
    full = ' '.join(t.replace('|', ' ') for _, _, _, t in beats)
    words = full.split()
    wpm = len(words) / (dur / 60.0)
    em_dashes = full.count('—')
    pivots = len(PIVOTS.findall(full))
    nums = len(NUMS.findall(full))
    sentences = [s.strip() for s in re.split(r'[.!?]+', full) if s.strip()]
    max_sent_words = max((len(s.split()) for s in sentences), default=0)
    hedges = HEDGE.findall(full)
    issues, warnings = [], []
    if em_dashes > 0:
        issues.append(f'em-dash AI tell found ({em_dashes})')
    if not (135 <= wpm <= 185):
        warnings.append(f'WPM {wpm:.1f} outside 135..185')
    if pivots < 4:
        warnings.append(f'pivots {pivots} < 4 (too flat)')
    if nums < 2:
        warnings.append(f'concrete numbers {nums} < 2')
    if max_sent_words > 26:
        issues.append(f'sentence-too-long ({max_sent_words} words > 26)')
    if hedges:
        issues.append(f'hedge/creator-voice filler ({hedges[0]})')
    return {
        'name': name, 'dur': dur, 'words': len(words), 'wpm': round(wpm, 1),
        'em_dashes': em_dashes, 'pivots': pivots, 'nums': nums, 'max_sent': max_sent_words,
        'ok': len(issues) == 0, 'issues': issues, 'warnings':warnings,
    }


def load_all_scripts():
    from legacy import run_rice_cooker_v3 as rc3
    from legacy import run_bunker_v2 as bv2
    from legacy import run_igloo_v3 as iv3
    pool = json.loads(subprocess.check_output(
        ['node', '-e', 'import("./core/video/buildEpisodes.js").then(m=>console.log(JSON.stringify(m.buildEpisode("pool",0,0))))'],
        cwd=ROOT,
    ))
    cabin = json.loads(subprocess.check_output(
        ['node', '-e', 'import("./core/video/buildEpisodes.js").then(m=>console.log(JSON.stringify(m.buildEpisode("cabin",0,0))))'],
        cwd=ROOT,
    ))
    return [
        ('rice_v3',rc3.BEATS),
        ('pool (40s)', [(b['start'], b['end'], b['stage'], '|'.join(b['cards'])) for b in pool['beats']]),
        ('cabin (40s)', [(b['start'], b['end'], b['stage'], '|'.join(b['cards'])) for b in cabin['beats']]),
        ('bunker_v2 (48s)', bv2.BEATS),
        ('igloo_v3 (48s)', iv3.BEATS),
    ]


def main():
    results = [audit_beats(name, beats) for name, beats in load_all_scripts()]
    print(f'{"SCRIPT":17s} | {"DUR":4s} | {"WPM":5s} | {"EM":2s} | {"PIV":3s} | {"NUM":3s} | STATUS')
    print('-' * 78)
    failed = 0
    for r in results:
        status = 'PASS' if r['ok'] else 'FAIL: ' + '; '.join(r['issues'])
        if not r['ok']:
            failed += 1
        print(f"{r['name']:17s} | {r['dur']:3.0f}s | {r['wpm']:5.1f} | {r['em_dashes']:2d} | {r['pivots']:3d} | {r['nums']:3d} | {status}")
    sys.exit(1 if failed else 0)




def validate_edit(data):
    """Frame-accurate edit checks. Card gaps may intentionally carry mechanical sound."""
    if data['fps']!=30 or data['frames']<1:
        raise ValueError('Expected positive frame count at 30 fps')
    last=0
    names=set()
    for s in data['shots']:
        if s['first']!=last+1 or s['last']<s['first'] or s['shot'] in names:
            raise ValueError(f'Invalid shot {s}')
        names.add(s['shot'])
        last=s['last']
    if last!=data['frames']:
        raise ValueError('Shot coverage mismatch')
    end=0
    for i,c in enumerate(data['cards'],1):
        if not (c['id']==i and c['shot'] in names and end<c['first']<=c['last']<=last
                and c['text'].strip() and c.get('cps',0)<=26):
            raise ValueError(f'Invalid caption {c}')
        end=c['last']
    if not end or not data['events'] or any(type(f)!=int or not 1<=f<=last for f in data['events'].values()):
        raise ValueError('Missing cards or invalid events')
    for a,b in data.get('holds',[]):
        if not 1<=a<=b<=last or any(a<f<=b for f in data['events'].values()):
            raise ValueError(f'Event during held frame range {a}–{b}')


def audit_manifest_pacing(data):
    """Report shot density, dead-air lead-ins, and ending tail for retention review."""
    fps = float(data.get('fps', 30))
    frames = int(data.get('frames', 0))
    shots = data.get('shots', [])
    cards = data.get('cards', [])
    avg_shot_sec = (frames / fps / len(shots)) if shots else 0.0
    max_lead_in_sec = 0.0
    shots_by_name = {s['shot']: s for s in shots}
    first_card_by_shot = {}
    for c in cards:
        first_card_by_shot.setdefault(c['shot'], c['first'])
    for name, s in shots_by_name.items():
        if name in first_card_by_shot:
            gap = max(0, first_card_by_shot[name] - s['first']) / fps
            max_lead_in_sec = max(max_lead_in_sec, gap)
    tail_sec = max(0, frames - cards[-1]['last']) / fps if cards else 0.0
    return {
        'durationSec': round(frames / fps, 2),
        'shotCount': len(shots),
        'avgShotSec': round(avg_shot_sec, 2),
        'maxLeadInSec': round(max_lead_in_sec, 2),
        'outroTailSec': round(tail_sec, 2),
    }

def audit_v5_plan(data):
    """Audit a V5 episode plan (cards, shots, creative_brief) for viral script & hook quality."""
    validate_edit(data)
    fps = float(data.get('fps', 30))
    dur = int(data['frames']) / fps
    cards = data['cards']
    full = ' '.join(c['text'].replace('\n', ' ').strip() for c in cards)
    words = full.split()
    wpm = len(words) / (dur / 60.0) if dur > 0 else 0.0
    em_dashes = full.count('—')
    pivots = len(PIVOTS.findall(full))
    nums = len(NUMS.findall(full))
    sentences = [s.strip() for s in re.split(r'[.!?]+', full) if s.strip()]
    max_sent = max((len(s.split()) for s in sentences), default=0)
    hedges = HEDGE.findall(full)
    first_card = cards[0]
    first_text = first_card['text'].replace('\n', ' ').strip()
    hook_delay_sec = round((first_card['first'] - 1) / fps, 2)

    issues, warnings = [], []
    if em_dashes > 0:
        issues.append(f'em-dash AI tell found ({em_dashes})')
    if hedges:
        issues.append(f'hedge/AI-cliche filler ({hedges[0]})')
    if max_sent > 26:
        issues.append(f'sentence-too-long ({max_sent} words > 26)')
    if SLOW_OPEN.search(first_text):
        issues.append(f'slow greeting opening ({first_text[:30]})')
    if hook_delay_sec > 3.0:
        warnings.append(f'first caption starts late at {hook_delay_sec}s (> 3.0s)')
    min_pivots = 2 if dur < 35.0 else 3
    if pivots < min_pivots:
        issues.append(f'pivots {pivots} < {min_pivots} (lacks tension/turn)')
    elif pivots < 4:
        warnings.append(f'pivots {pivots} < 4 (could add another re-hook)')
    if nums < 2:
        warnings.append(f'concrete numbers {nums} < 2')
    if not (120 <= wpm <= 185):
        warnings.append(f'WPM {wpm:.1f} outside 120..185')

    from story_pacing import story_issues
    if 'story_version' in data:
        issues.extend(story_issues(data))
    elif 'production' in data:
        warnings.extend(story_issues(data))
    brief = data.get('creative_brief')
    if isinstance(brief, dict):
        from trend_research import validate_research_evidence
        warnings.extend(validate_research_evidence(brief)['warnings'])

    return {
        'slug': data.get('production', {}).get('slug', ''),
        'dur': round(dur, 2),
        'words': len(words),
        'wpm': round(wpm, 1),
        'em_dashes': em_dashes,
        'pivots': pivots,
        'nums': nums,
        'max_sent': max_sent,
        'hook_delay_sec': hook_delay_sec,
        'pacing': audit_manifest_pacing(data),
        'ok': len(issues) == 0,
        'issues': issues,
        'warnings': warnings,
    }


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == '--plan':
        plan_data = json.loads(Path(sys.argv[2]).read_text())
        report = audit_v5_plan(plan_data)
        print(json.dumps(report, indent=2))
        sys.exit(0 if report['ok'] else 1)
    validate_edit(json.loads((HERE/'rice_v4.json').read_text()))
    main()
