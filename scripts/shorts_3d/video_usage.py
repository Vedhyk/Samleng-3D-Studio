"""Read only the selected Codex thread's usage metadata. Never copy prompts to reports."""
import json
import os
import re
from pathlib import Path

MODEL = 'gpt-6.3-astra'
PRICING = {
    'source': 'https://developers.openai.com/api/docs/models/gpt-6.3-astra',
    'checked': '2026-12-15', 'tier': 'Standard API equivalent, USD per million',
    'model': MODEL, 'above_input_tokens': 272000,
    'columns': ['uncached_input', 'cached_input', 'output'],
    'standard': [8, .4, 40], 'long': [16, .8, 60],
}
KEYS = ('input_tokens', 'cached_input_tokens', 'output_tokens', 'reasoning_output_tokens',
        'cache_write_input_tokens')


def counts(raw):
    if not isinstance(raw, dict) or not all(k in raw for k in KEYS[:3]):
        return None
    result = {k: raw.get(k, 0) for k in KEYS}
    if any(type(n) is not int or n < 0 for n in result.values()):
        return None
    if result['cached_input_tokens'] > result['input_tokens']:
        return None
    result['total_tokens'] = result['input_tokens'] + result['output_tokens']
    return result


def price(usage, model):
    if model != MODEL or usage['cache_write_input_tokens']:
        return None
    i, c, o = (usage[k] for k in KEYS[:3])
    rates = PRICING['long' if i > PRICING['above_input_tokens'] else 'standard']
    return ((i-c)*rates[0] + c*rates[1] + o*rates[2]) / 1e6


def combine(rows):
    rows = list(rows)
    totals = {k: sum((r.get('usage') or {}).get(k, 0) for r in rows)
              for k in (*KEYS, 'total_tokens')}
    complete = bool(rows) and all(r.get('usage') and r.get('usage_complete', True) for r in rows)
    prices = [r.get('api_equivalent_usd') for r in rows]
    return dict(usage=totals if any(r.get('usage') for r in rows) else None,
                usage_complete=complete,
                api_equivalent_usd=round(sum(prices), 8) if complete and None not in prices else None)


def session_file(thread):
    if not thread or not re.fullmatch(r'[a-f0-9-]{36}', thread):
        return None
    home = Path(os.environ.get('CODEX_HOME', Path.home()/'.codex'))
    return next((home/'sessions').glob(f'*/*/*/*-{thread}.jsonl'), None)


def snapshot(thread, offset=0):
    """Take an exclusive byte boundary. Ignore replayed cumulative counters."""
    path = session_file(thread)
    if not path:
        return {}, None
    rows, previous, model, effort = [], None, None, None
    valid = True
    with path.open('rb') as stream:
        end = 0
        for line in iter(stream.readline, b''):
            if not line.endswith(b'\n'):
                break
            end = stream.tell()
            try:
                event = json.loads(line)
            except ValueError:
                if end > offset:
                    valid = False
                continue
            p = event.get('payload') or {}
            if event.get('type') == 'turn_context':
                model, effort = p.get('model'), p.get('effort')
            if p.get('type') != 'token_count' or not p.get('info'):
                continue
            info = p['info']
            cumulative = counts(info.get('total_token_usage'))
            if cumulative and previous == cumulative:
                continue
            usage = counts(info.get('last_token_usage'))
            if end > offset:
                if not usage or not cumulative or any(
                    cumulative[k] - (previous or {}).get(k, 0) != usage[k] for k in KEYS[:3]
                ):
                    valid = False
                if usage:
                    rows.append(dict(usage=usage, api_equivalent_usd=price(usage, model)))
            previous = cumulative
    result = combine(rows)
    if not valid or offset > end:
        result.update(usage_complete=False, api_equivalent_usd=None)
    result.update(model=model, observed_effort=effort, requests=len(rows))
    return result, end


def worker_usage(thread, raw):
    observed, _ = snapshot(thread)
    reported = counts(raw)
    if reported and any(reported[k] != (observed.get('usage') or {}).get(k) for k in KEYS[:3]):
        # CLI totals cover the turn. Long-context rates must be applied per request.
        observed.update(usage=reported, usage_complete=True, api_equivalent_usd=None,
                        source='CLI turn total only')
    return observed
