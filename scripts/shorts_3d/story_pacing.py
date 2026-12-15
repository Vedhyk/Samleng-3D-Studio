"""Story checks shared by planning, the command-line audit and encoded production."""
import json

BEATS = ('hook', 'context', 'prediction', 'proof', 'twist', 'payoff', 'outro')


def story_issues(data):
    shots = data['shots']
    problems = []
    if shots[-1].get('beat', shots[-1]['shot']) != 'outro':
        problems.append('Missing dedicated spoken outro')
    if 'story_version' not in data:
        return problems
    if data['story_version'] != 1:
        raise ValueError('Unsupported story_version')
    roles = [s.get('beat') for s in shots]
    if any(role not in BEATS for role in roles):
        problems.append('Unknown or missing story beat')
    for role in BEATS:
        if role not in roles:
            problems.append(f'Missing protected beat: {role}')
    if roles[0] != 'hook' or roles[-2:] != ['payoff', 'outro'] or roles.count('outro') != 1:
        problems.append('Open on the hook and finish with a payoff followed by one outro')
    if all(role in roles for role in BEATS):
        if [roles.index(role) for role in BEATS] != sorted(roles.index(role) for role in BEATS):
            problems.append('Introduce each protected beat in story order')
    if len(shots) > 1 and roles[1] == 'hook':
        problems.append('Keep the opening question in one spoken take')
    for shot in shots:
        cards = [c for c in data['cards'] if c['shot'] == shot['shot']]
        if not cards or not shot.get('picture', '').strip():
            problems.append(f"Missing narration or action in {shot['shot']}")
        # A spoken answer must follow the visible cue, even after TTS realignment.
        if 'reveal_after' in shot:
            rule = shot['reveal_after']
            index = rule.get('card') if isinstance(rule, dict) else None
            event = rule.get('event') if isinstance(rule, dict) else None
            if (type(index) is not int or not 1 <= index <= len(cards)
                    or not isinstance(event, str) or event not in data['events']):
                problems.append(f"Invalid reveal_after in {shot['shot']}")
            elif cards[index-1]['first'] <= data['events'][event]:
                problems.append(f"Answer in {shot['shot']} card {index} must follow {event}")
        if shot.get('beat') in ('proof', 'twist', 'payoff', 'outro'):
            name = shot.get('cue')
            frame = data['events'].get(name, 0)
            if not shot['first'] <= frame <= shot['last']:
                problems.append(f"Missing in-shot event for {shot['shot']}")
            elif shot.get('beat') == 'proof' and name not in data['production']['checks']:
                problems.append('Proof must reference a checked motion event')
    if shots[-1]['last'] - shots[-1]['first'] + 1 < 2.5 * data['fps']:
        problems.append('Give the spoken outro at least 2.5 seconds')
    return problems


def pacing_report(data, takes):
    fps = data['fps']
    end = data['frames'] / fps
    cards = data['cards']
    issues, warnings, gaps = [], [], []
    if not takes or [i for t in takes for i in t['ids']] != [c['id'] for c in cards]:
        raise ValueError('Speech coverage differs from the script')
    shots = {s['shot']: s for s in data['shots']}
    prev = 0
    linger = []
    for i, take in enumerate(takes):
        start = take['start']
        gap = start - prev
        if gap < -0.001:
            issues.append(f'Overlapping take {i+1}')
        if gap > .8:
            before = shots[cards[takes[i-1]['ids'][-1]-1]['shot']] if i else {}
            reason = before.get('pause_reason', '').strip()
            gaps.append(dict(start=round(prev, 3), seconds=round(gap, 3), reason=reason))
            if not reason:
                (issues if gap > 1.5 else warnings).append(f'Unexplained {gap:.2f}s gap at {prev:.2f}s')
        prev = start + take['duration']
        spans = take.get('spans')
        word_end = start + spans[-1][-1]['end'] if spans else prev
        if word_end > end + 1/fps or prev > end + .001:
            issues.append('Speech extends beyond the movie')
        if i == 0 and word_end > 3:
            issues.append(f'First spoken take ends at {word_end:.2f}s')
        card = cards[take['ids'][-1]-1]
        over = card['last']/fps - word_end
        if over > .65:
            linger.append(dict(card=card['id'], seconds=round(over, 3)))
    tail = end - prev
    if not .55 <= tail <= 1.1:
        issues.append(f'Closing tail {tail:.2f}s outside 0.55–1.10s')
    if linger:
        warnings.append(f'{len(linger)} captions linger after speech')
    spoken = sum(t['duration'] for t in takes)
    return dict(takeSeconds=round(spoken, 3), outsideTakesSec=round(end-spoken, 3),
                lastWordSec=round(word_end, 3), tailSec=round(tail, 3), gaps=gaps,
                captionLinger=linger, issues=issues, warnings=warnings)


def check_speech(data, out):
    report = pacing_report(data, json.loads((out/'speech.json').read_text()))
    report['issues'].extend(story_issues(data))
    (out/'pacing.json').write_text(json.dumps(report, indent=2))
    if report['issues'] and 'story_version' in data:
        raise ValueError('Speech review: ' + ' | '.join(report['issues']))
    if report['issues'] or report['warnings']:
        print('Review pacing:', out/'pacing.json')
    return report
