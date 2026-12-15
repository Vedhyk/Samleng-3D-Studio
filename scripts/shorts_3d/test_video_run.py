"""Offline production tracking tests. No model calls or paid renders."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import video_run as runner
from video_usage import MODEL, snapshot, worker_usage


class ProductionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.thread = 'a'*36
        self.log = self.root/'sessions/2026/12/15'/f'rollout-{self.thread}.jsonl'
        self.log.parent.mkdir(parents=True)
        self.reports = self.root/'promo-video/export/production-reports'
        for ctx in (patch.dict(os.environ, CODEX_HOME=tmp.name, CODEX_THREAD_ID=self.thread,
                               SAMLENG_VIDEO_WORKER='', SAMLENG_CODEX_BIN=str(self.root/'fake')),
                    patch.object(runner, 'REPORTS', self.reports), patch.object(runner, 'ROOT', self.root)):
            ctx.start()
            self.addCleanup(ctx.stop)
        self.event('turn_context', dict(model=MODEL, effort='medium'))
        self.total = dict(input_tokens=0, cached_input_tokens=0, output_tokens=0)
        self.request(200, 100, 10)

    def event(self, kind, payload):
        with self.log.open('a') as f:
            print(json.dumps(dict(type=kind, payload=payload)), file=f)

    def request(self, inputs, cached, outputs):
        last = dict(input_tokens=inputs, cached_input_tokens=cached, output_tokens=outputs)
        for k in last:
            self.total[k] += last[k]
        for _ in range(2):
            self.event('event_msg', dict(type='token_count', info=dict(
                total_token_usage=self.total, last_token_usage=last)))

    def call(self, *args, brief='test instructions'):
        out = io.StringIO()
        with patch.object(sys, 'argv', ['video_run', *args]), patch.object(sys, 'stdin', io.StringIO(brief)), \
                contextlib.redirect_stdout(out):
            runner.main()
        return out.getvalue().strip()

    def test_per_request_price_and_baseline(self):
        _, offset = snapshot(self.thread)
        self.request(272000, 2000, 100)
        self.request(272001, 2000, 100)
        result, _ = snapshot(self.thread, offset)
        self.assertEqual(result['requests'], 2)
        self.assertEqual(result['usage']['total_tokens'], 544201)
        self.assertAlmostEqual(result['api_equivalent_usd'],
                               (270000*8+800+4000+270001*16+1600+6000)/1e6)
        self.assertIsNone(worker_usage(None, self.total)['api_equivalent_usd'])

    def test_rounds_final_report_and_no_later_usage(self):
        key = self.call('start', 'water')
        self.request(1000, 500, 40)
        for label in ['r1', 'r1', 'r2']:
            self.call('correction', key, '--round', label)
        video = self.reports.parent/'test.mp4'
        video.write_bytes(b'fixture')
        self.call('finish', key, '--video', str(video))
        path = self.reports/(key+'.json')
        report = json.loads(path.read_text())
        self.assertEqual(report['refinement_rounds'], 2)
        self.assertEqual(report['combined']['usage']['total_tokens'], 1040)
        self.assertAlmostEqual(report['combined']['api_equivalent_usd'], .0058)
        self.request(9000, 0, 90)
        self.call('status', key)
        self.assertEqual(report, json.loads(path.read_text()))
        self.assertNotEqual(self.call('start', 'water'), key)

    def test_stage_switch_and_failure(self):
        exe = self.root/'fake'
        exe.write_text("""#!/bin/sh
cat >/dev/null
echo "$@" >> arguments
echo '{"type":"turn.completed","usage":{"input_tokens":200,"cached_input_tokens":20,"output_tokens":12}}'
""")
        exe.chmod(0o700)
        key = self.call('start', 'test')
        self.request(200, 50, 20)
        for phase in ['direction', 'build', 'topic', 'verify', 'fix', 'troubleshoot']:
            self.call(phase, key, *(['--round', 'r1'] if phase in ['fix','troubleshoot'] else []))
        commands = (self.root/'arguments').read_text().splitlines()
        for cmd, effort in zip(commands, ['xhigh','high','medium','low','high','max'], strict=True):
            self.assertIn(f'model_reasoning_effort="{effort}"', cmd)
        self.assertIn('read-only', commands[0])
        self.assertIn('workspace-write', commands[1])
        exe.write_text('#!/bin/sh\ncat >/dev/null\nexit 2\n')
        with self.assertRaises(RuntimeError):
            self.call('fix', key, '--round', 'r1')
        self.call('abort', key)
        report = json.loads((self.reports/(key+'.json')).read_text())
        self.assertEqual(report['refinement_rounds'], 1)
        self.assertEqual(report['status'], 'aborted')
        self.assertEqual(report['combined']['usage']['total_tokens'], 6*212+220)
        self.assertFalse(report['combined']['usage_complete'])
        self.assertIsNone(report['combined']['api_equivalent_usd'])

    def test_missing_session_and_unknown_rates(self):
        self.event('turn_context', dict(model='unknown', effort='high'))
        self.request(400, 100, 10)
        self.assertIsNone(snapshot(self.thread)[0]['api_equivalent_usd'])
        self.log.unlink()
        key = self.call('start', 'no-session')
        self.call('abort', key)
        report = json.loads((self.reports/(key+'.json')).read_text())
        self.assertIsNone(report['combined']['usage'])
        self.assertFalse(report['combined']['usage_complete'])
