"""Lightweight architectural & style guardrails for Samleng 3D Studio.

Adapted from Pascal Editor's `scripts/biome/*.grit` CI rules to enforce
the 300-line module budget and zero-emoji policy on new source files.
"""
import re
from pathlib import Path

_EMOJI_RE = re.compile(
    '[\U0001F300-\U0001FAFF\u2600-\u27BF]'
)


def check_file_line_budget(paths, max_lines=300):
    """Return violations for any file exceeding `max_lines`."""
    violations = []
    for raw in paths:
        p = Path(raw)
        if not p.is_file():
            continue
        count = len(p.read_text(encoding='utf-8', errors='replace').splitlines())
        if count > int(max_lines):
            violations.append({
                'file': str(p),
                'rule': 'max_lines',
                'lines': count,
                'limit': int(max_lines),
            })
    return violations


def check_no_emoji(paths):
    """Return violations for any file containing emoji codepoints."""
    violations = []
    for raw in paths:
        p = Path(raw)
        if not p.is_file():
            continue
        for idx, line in enumerate(p.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
            if _EMOJI_RE.search(line):
                violations.append({
                    'file': str(p),
                    'rule': 'no_emoji',
                    'line': idx,
                })
                break
    return violations
