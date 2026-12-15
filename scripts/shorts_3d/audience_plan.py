"""Editorial hypotheses shared with the web studio. No simulated viewer metrics."""
import json
import re
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[2]/'core/video/audiences.json'


def profiles():
    return {p['id']: p for p in json.loads(CATALOG.read_text())}


def validate_audience(brief):
    choices = profiles()
    if not isinstance(brief, dict) or brief.get('persona') not in choices:
        raise ValueError('Choose a viewer from core/video/audiences.json')
    for field in ('question', 'assumption', 'proof', 'payoff', 'reason'):
        if not isinstance(brief.get(field), str) or not brief[field].strip():
            raise ValueError(f'Missing audience.{field}')
    hooks = brief.get('hooks')
    if not isinstance(hooks, list) or len(hooks) != 5:
        raise ValueError('Compare five openings')
    idx = brief.get('selected')
    if type(idx) is not int or not 0 <= idx < 5:
        raise ValueError('Select an opening from 0 to 4')
    triggers = {t for p in choices.values() for t in p['triggers']}
    for hook in hooks:
        if not isinstance(hook, dict) or hook.get('trigger') not in triggers:
            raise ValueError('Choose a known curiosity trigger')
    for field in ('line', 'picture'):
        values = {re.sub(r'[^\w\u1780-\u17ff]', '', h[field].casefold())
                  for h in hooks if isinstance(h.get(field), str)}
        if len(values - {''}) != 5:
            raise ValueError(f'Expected five distinct opening {field} options')
    return hooks[idx]


def apply_opening(source):
    """Apply before TTS. Optional manual breaks must preserve every word."""
    if 'audience' not in source:
        return
    brief = source['audience']
    hook = validate_audience(brief)
    first = source['segments'][0]
    if first.get('beat') != 'hook':
        raise ValueError('First segment must be a hook')
    lines = hook.get('cards', [hook['line']])
    if not isinstance(lines, list) or not all(isinstance(s, str) and s.strip() for s in lines):
        raise ValueError('Invalid hook cards')
    if ' '.join(lines).split() != hook['line'].split():
        raise ValueError('Opening cards changed the spoken line')
    first.update(cards=[dict(text=s) for s in lines], picture=hook['picture'])
    source['creative_brief'].update(visual_hook=hook['picture'], curiosity=brief['question'],
                                    payoff=brief['payoff'], visual_proof=brief['proof'])
    source['production'].update(question=brief['question'], payoff=brief['payoff'])


def validate_opening(plan):
    if 'audience' not in plan:
        return
    hook = validate_audience(plan['audience'])
    first = plan['shots'][0]
    spoken = ' '.join(c['text'] for c in plan['cards'] if c['shot'] == first['shot'])
    if first['beat'] != 'hook' or spoken.split() != hook['line'].split() or first['picture'] != hook['picture']:
        raise ValueError('Opening changed. Recompile the selected hook before rendering.')


def review_notes(brief):
    validate_audience(brief)
    persona = profiles()[brief['persona']]
    lines = ['# Opening review', '', 'Editorial hypothesis for ' + persona['label'], '',
             brief['question'], '', 'Expected belief — ' + brief['assumption'],
             'Visible proof — ' + brief['proof'], 'Payoff — ' + brief['payoff'],
             '', '## Opening candidates', '']
    for i, hook in enumerate(brief['hooks']):
        label = 'Selected' if i == brief['selected'] else 'Alternative'
        lines += [f"{i+1}. {label} · {hook['trigger']} · {hook['line']}", '   ' + hook['picture']]
    lines += ['', brief['reason'], '', 'Watch muted. Is the question clear in the first two seconds?',
              'Record the frame where the viewer sees the answer. Compare against actual retention after publication.']
    return '\n'.join(lines)+'\n'
