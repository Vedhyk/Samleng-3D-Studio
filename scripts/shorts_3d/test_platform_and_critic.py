"""Unit tests for platform safe zones, static-hold detection, and visual critic gates."""
import csv
import json
import tempfile
import unittest
from pathlib import Path

from episode_audio import micro_fade
from platform_safe_zones import (
    check_caption_dwell,
    check_point_safe,
    detect_static_holds,
    measure_text_em,
    safe_bounds,
    wrap_caption_line,
)
from review.shot_pacing_gate import (
    check_cue_alignment,
    check_shot_variation,
    check_tts_punctuation_leaks,
)
from review.visual_critic import critique_episode
from review_dashboard import build_review_dashboard


class PlatformSafeZonesTests(unittest.TestCase):
    def test_vertical_union_safe_bounds(self):
        x0, y0, x1, y1 = safe_bounds('vertical_union')
        self.assertEqual((x0, y0, x1, y1), (43, 211, 918, 1459))
        self.assertEqual(check_point_safe(540, 800), [])
        self.assertEqual(check_point_safe(980, 900), ['right'])
        self.assertEqual(check_point_safe(540, 1700), ['bottom'])

    def test_detect_static_holds_flags_dead_air(self):
        deltas = [0.5] * 10 + [0.01] * 40 + [0.4] * 10
        holds = detect_static_holds(deltas, fps=30, min_hold_sec=1.2)
        self.assertEqual(len(holds), 1)
        self.assertEqual(holds[0]['startFrame'], 11)
        self.assertGreaterEqual(holds[0]['durationSec'], 1.2)

    def test_check_caption_dwell_flags_flash_cards(self):
        cards = [
            {'id': 1, 'first': 1, 'last': 6, 'text': 'Fast'},
            {'id': 2, 'first': 7, 'last': 30, 'text': 'Readable card'},
        ]
        fast = check_caption_dwell(cards, fps=30)
        self.assertEqual(len(fast), 1)
        self.assertEqual(fast[0]['id'], 1)


class VisualCriticExtendedGatesTests(unittest.TestCase):
    def test_critic_flags_static_hold_and_unsafe_note(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / 'preview.json').write_text(json.dumps({'media': 'm1'}))
            (p / 'review.json').write_text(json.dumps({
                'media': 'm1',
                'observations': {'hook': 'ok1', 'mechanism': 'ok2', 'framing': 'ok3', 'audio': 'ok4'},
            }))
            (p / 'timings.json').write_text(json.dumps({
                'events': {'hook': 15},
                'cards': [{'id': 1, 'first': 1, 'last': 5, 'text': 'Zap'}],
                'production': {'notes': [['hook', 40, 990, 900, 'VALVE', 'FFFFFF']]},
            }))
            with (p / 'frames.csv').open('w', newline='') as f:
                w = csv.writer(f)
                w.writerow(['frame', 'core_change'])
                for i in range(1, 50):
                    w.writerow([i, 0.01 if i > 1 else 0.0])
            report = critique_episode(p, require_review=True)
            cats = {d['category'] for d in report['diagnoses']}
            self.assertEqual(report['verdict'], 'FAIL')
            self.assertIn('static_hold', cats)
            self.assertIn('caption_dwell', cats)
            self.assertIn('safe_zone', cats)


class ReviewDashboardTests(unittest.TestCase):
    def test_build_review_dashboard_embeds_payload_and_safe_zones(self):
        with tempfile.TemporaryDirectory() as tmp:
            kit = Path(tmp)
            (kit / 'audit.json').write_text(json.dumps({'duration': 45.0, 'i': -13.1, 'tp': -1.2, 'peakCPS': 14}))
            (kit / 'timings.json').write_text(json.dumps({
                'events': {'hook': 10},
                'cards': [{'id': 1, 'first': 1, 'last': 25, 'text': 'Hello world'}],
                'production': {'title': 'Test Explainer', 'notes': []},
            }))
            (kit / 'check-1.jpg').write_bytes(b'jpg')
            out = build_review_dashboard(kit, '../test-preview.mp4')
            self.assertTrue(out.is_file())
            html_text = out.read_text(encoding='utf-8')
            self.assertIn('Test Explainer', html_text)
            self.assertIn('../test-preview.mp4', html_text)
            self.assertIn('youtube_shorts', html_text)
            self.assertIn('check-1.jpg', html_text)


class AudioSeamTests(unittest.TestCase):
    def test_micro_fade_zeroes_boundaries_without_clipping_middle(self):
        import numpy as np
        tone = np.ones(1000, dtype=np.float32)
        faded = micro_fade(tone, fade_samples=144)
        self.assertAlmostEqual(float(faded[0]), 0.0, places=5)
        self.assertAlmostEqual(float(faded[-1]), 0.0, places=5)
        self.assertAlmostEqual(float(faded[500]), 1.0, places=5)


class CaptionWrapTests(unittest.TestCase):
    def test_wrap_caption_balances_visual_em_and_ignores_khmer_marks(self):
        # Combining marks in Khmer should not inflate em width as full characters.
        kh = 'សួស្តី'
        self.assertLess(measure_text_em(kh), len(kh) * 0.58)
        wrapped = wrap_caption_line('WWWWWWWWWWWW iiiiii', max_em=10.0)
        self.assertEqual(wrapped, 'WWWWWWWWWWWW\niiiiii')


class ShotPacingGateTests(unittest.TestCase):
    def test_check_shot_variation_catches_slideshow_risks(self):
        shots = [
            {'shotSize': 'wide', 'camera': 'static', 'beat': 'hook'},
            {'shotSize': 'wide', 'camera': 'static', 'beat': 'setup'},
            {'shotSize': 'wide', 'camera': 'static', 'beat': 'setup'},
            {'shotSize': 'medium', 'camera': 'static', 'beat': 'end'},
        ]
        codes = {i['code'] for i in check_shot_variation(shots)}
        self.assertIn('repetitive_shot_size', codes)
        self.assertIn('excessive_static_camera', codes)
        self.assertIn('missing_hero_reveal', codes)

    def test_check_cue_alignment_and_tts_leak(self):
        drifts = check_cue_alignment([0.0, 2.5], [0.2, 5.0], tolerance_sec=1.0)
        self.assertEqual(len(drifts), 1)
        self.assertEqual(drifts[0]['cueIndex'], 1)
        leaks = check_tts_punctuation_leaks('Wait dot then open it', 'Wait... then open it')
        self.assertEqual(leaks[0]['words'], ['dot'])

    def test_critic_flags_blank_frames_and_tts_leak(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            for i in (1, 2):
                Image.new('RGB', (64, 64), (10, 10, 10)).save(p / f'frame_{i:04d}.jpg')
            (p / 'preview.json').write_text(json.dumps({'media': 'm1'}))
            (p / 'review.json').write_text(json.dumps({
                'media': 'm1',
                'observations': {'hook': 'ok1', 'mechanism': 'ok2', 'framing': 'ok3', 'audio': 'ok4'},
            }))
            (p / 'transcript_check.json').write_text(json.dumps({
                'source': 'Wait... look inside',
                'transcript': 'Wait dot look inside',
            }))
            report = critique_episode(p, require_review=True)
            cats = {d['category'] for d in report['diagnoses']}
            self.assertIn('blank_frame', cats)
            self.assertIn('frozen_sequence', cats)
            self.assertIn('tts_punctuation_leak', cats)


if __name__ == '__main__':
    unittest.main()
