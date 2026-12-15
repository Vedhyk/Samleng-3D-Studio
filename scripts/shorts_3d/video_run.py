"""Coordinate effort-scoped Codex work and keep one local report per production."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid

from video_usage import MODEL, PRICING, combine, snapshot, worker_usage

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT/'promo-video/export/production-reports'
EFFORT = dict(topic='medium', script='high', direction='xhigh', build='high',
              physics='xhigh', camera='high', inspect='xhigh', fix='high',
              minor='medium', verify='low', troubleshoot='max')
WRITES = {'build', 'physics', 'camera', 'fix', 'minor', 'troubleshoot'}


def stage(report, phase, brief, correction):
    effort = EFFORT[phase]
    if phase == 'troubleshoot' and not any(s['phase'] in ('fix', 'physics', 'build', 'camera')
                                           for s in report['stages']):
        raise ValueError('Reserve troubleshooting for an unresolved production issue')
    if phase in ('fix', 'minor', 'troubleshoot') and not correction:
        raise ValueError('Provide --round ID for the correction cycle')
    sandbox = 'workspace-write' if phase in WRITES else 'read-only'
    bundled = Path('/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex')
    cli = os.environ.get('SAMLENG_CODEX_BIN') or (str(bundled) if bundled.is_file() else 'codex')
    command = [cli, 'exec', '--json', '--sandbox', sandbox, '--model', MODEL,
               '-c', f'model_reasoning_effort="{effort}"', '-']
    prompt = (f'Samleng production worker for {phase} only. Read AGENTS.md and the project '
              'samleng-3d-shorts skill. Do not delegate, invoke video_run.py, start other Codex '
              'processes, publish, or run final export. Follow the supplied scope only. '
              'Report concrete results and any blockers concisely.\n' + brief)
    entry = dict(phase=phase, requested_effort=effort, status='running', round=correction)
    report['stages'].append(entry)
    save(report)
    start = time.monotonic()
    thread = raw = None
    try:
        env = dict(os.environ, SAMLENG_VIDEO_WORKER='1')
        env.pop('CODEX_THREAD_ID', None)
        with subprocess.Popen(command, cwd=ROOT, env=env, text=True,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            proc.stdin.write(prompt)
            proc.stdin.close()
            for line in proc.stdout:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                kind = event.get('type')
                if kind == 'thread.started':
                    thread = event['thread_id']
                elif kind == 'turn.completed':
                    raw = event.get('usage')
                elif kind == 'item.completed' and event['item'].get('type') == 'agent_message':
                    print(event['item']['text'], flush=True)
                elif kind in ('error', 'turn.failed'):
                    print(event.get('message') or event.get('error'), file=sys.stderr)
            if proc.wait() or raw is None:
                raise RuntimeError('Stage failed or did not return usage. Check the output before retrying.')
        entry['status'] = 'completed'
    finally:
        entry['seconds'] = round(time.monotonic()-start, 3)
        if entry['status'] == 'running':
            entry['status'] = 'failed'
        entry.update(worker_usage(thread, raw))
        if raw is None:
            entry.update(usage_complete=False, api_equivalent_usd=None)
        mismatch = entry.get('observed_effort') not in (None, effort) or entry.get('model') not in (None, MODEL)
        if mismatch:
            entry['status'] = 'mismatch'
        save(report)
    if mismatch:
        raise RuntimeError('Observed model or effort differed from requested settings')


def save(report):
    report['updated'] = time.time()
    report['elapsed_seconds'] = round(report['updated']-report['started'], 3)
    report['refinement_rounds'] = len({s['round'] for s in report['stages'] if s.get('round')})
    workers = [s for s in report['stages'] if s['phase'] in EFFORT]
    report['workers'] = combine(workers)
    report['combined'] = combine([report['coordinator'], *workers])
    path = REPORTS/(report['id']+'.json')
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(report, indent=2)+'\n')
    temp.replace(path)
    return path


def main():
    if os.getenv('SAMLENG_VIDEO_WORKER'):
        raise SystemExit('Recursive stage execution disabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['start', 'status', 'finish', 'abort', 'correction', *EFFORT])
    parser.add_argument('id', help='video slug for start, then the returned run ID')
    parser.add_argument('--round', help='stable ID for a batch of corrections before reinspection')
    parser.add_argument('--video', type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,120}', args.id) or (
            args.action == 'start' and len(args.id) > 109):
        parser.error('Invalid video slug or run ID')
    REPORTS.mkdir(parents=True, exist_ok=True)
    thread = os.getenv('CODEX_THREAD_ID')
    if args.action == 'start':
        run_id = args.id+'-'+uuid.uuid4().hex[:10]
        _, offset = snapshot(thread)
        report = dict(id=run_id, started=time.time(), status='active', stages=[], pricing=PRICING,
                      coordinator={}, thread=thread, offset=offset)
        save(report)
        print(run_id)
        return
    path = REPORTS/(args.id+'.json')
    with (REPORTS/(args.id+'.lock')).open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        report = json.loads(path.read_text())
        if report['status'] != 'active':
            if args.action != 'status':
                parser.error('Production already closed')
        else:
            if thread != report['thread']:
                parser.error('Use the original production thread')
            if args.action in EFFORT:
                brief = sys.stdin.read().strip()
                if not brief:
                    parser.error('Supply scoped worker instructions on stdin')
                stage(report, args.action, brief, args.round)
            elif args.action == 'correction':
                if not args.round:
                    parser.error('Supply --round ID')
                report['stages'].append(dict(phase='local correction', round=args.round,
                                              status='handled by coordinator'))
            elif args.action == 'finish':
                video = args.video.resolve() if args.video else None
                if not video or not video.is_relative_to(ROOT/'promo-video/export') or not (
                        video.suffix == '.mp4' and video.is_file() and video.stat().st_size
                        and not video.name.endswith('-preview.mp4')):
                    parser.error('Supply verified final --video under promo-video/export')
                report.update(status='finished', video=str(video.relative_to(ROOT)))
            elif args.action == 'abort':
                report['status'] = 'aborted'
            if report['offset'] is not None:
                report['coordinator'], _ = snapshot(thread, report['offset'])
            save(report)
        print(path)
        print(json.dumps({k: report[k] for k in ('status','elapsed_seconds','refinement_rounds','combined')}))


if __name__ == '__main__':
    main()
