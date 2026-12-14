"""Retention learning and episode score memory for Samleng 3D Studio V5."""
import json
from pathlib import Path

DEFAULT_MEMORY_DIR = Path(__file__).resolve().parents[1] / 'quality_memory'


def _read_list(path):
    return json.loads(path.read_text()) if path.is_file() else []


def _write_list(path, items):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, indent=2) + '\n')


def record_episode_score(slug, subject, audit_info, critic_report, memory_dir=DEFAULT_MEMORY_DIR):
    """Record objective QA and critic verdict for an episode into quality_memory."""
    scores_path = Path(memory_dir) / 'episode_scores' / 'scores.json'
    items = [x for x in _read_list(scores_path) if x.get('slug') != slug]
    entry = {
        'slug': slug,
        'subject': subject,
        'verdict': critic_report.get('verdict', 'FAIL'),
        'diagnosis_count': int(critic_report.get('diagnosis_count', 0)),
        'loudness_lufs': audit_info.get('i'),
        'true_peak_dbtp': audit_info.get('tp'),
        'peak_cps': audit_info.get('peakCPS'),
    }
    items.append(entry)
    _write_list(scores_path, items)
    return entry


def record_retention_metrics(
    slug,
    retention_3s,
    avg_view_pct,
    completion_pct,
    weak_moment_sec=None,
    note='',
    memory_dir=DEFAULT_MEMORY_DIR,
):
    """Record real viewer retention metrics and classify actionable bottleneck."""
    for name, val in (('retention_3s', retention_3s), ('avg_view_pct', avg_view_pct), ('completion_pct', completion_pct)):
        if not (0.0 <= float(val) <= 100.0):
            raise ValueError(f'{name} must be between 0 and 100')
    if retention_3s < 65.0:
        tier = 'needs_hook_fix'
    elif completion_pct < 45.0:
        tier = 'needs_pacing_fix'
    else:
        tier = 'strong'
    log_path = Path(memory_dir) / 'retention_results' / 'retention_log.json'
    items = [x for x in _read_list(log_path) if x.get('slug') != slug]
    entry = {
        'slug': slug,
        'retention_3s': round(float(retention_3s), 2),
        'avg_view_pct': round(float(avg_view_pct), 2),
        'completion_pct': round(float(completion_pct), 2),
        'weak_moment_sec': weak_moment_sec,
        'tier': tier,
        'note': note.strip(),
    }
    items.append(entry)
    _write_list(log_path, items)
    return entry


def suggest_improvements(memory_dir=DEFAULT_MEMORY_DIR):
    """Return prioritized improvement actions from recorded retention and known failures."""
    mem = Path(memory_dir)
    retention = _read_list(mem / 'retention_results' / 'retention_log.json')
    failures = _read_list(mem / 'known_failures.json')
    actions = []
    for r in retention:
        if r.get('tier') == 'needs_hook_fix':
            actions.append(f"{r['slug']}: strengthen first-1s muted visual hook (3s={r['retention_3s']}%)")
        elif r.get('tier') == 'needs_pacing_fix':
            actions.append(f"{r['slug']}: tighten mid-video pacing around {r.get('weak_moment_sec')}s")
    return {
        'known_failure_guards': len(failures),
        'retention_records': len(retention),
        'actions': actions,
    }
