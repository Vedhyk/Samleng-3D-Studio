"""Unit tests for Godot/Pascal-inspired easing, reveal bus, and spatial QA modules."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from geometry.easing import ease, reveal_drop_z
from geometry.glb_export import param_specs, resolve_params
from review.arch_guard import check_file_line_budget, check_no_emoji
from review.render_profiler import RenderProfiler
from review.reveal_bus import RevealBus
from review.spatial_checks import check_aabb_overlaps, check_buried_objects, check_geometry_budget
from review.visual_critic import critique_episode
import episode_audio


class BreakthroughIntegrationTests(unittest.TestCase):
    def test_easing_endpoints_and_curves(self):
        transitions = (
            'linear', 'sine', 'quad', 'cubic', 'quart', 'quint',
            'expo', 'circ', 'back', 'elastic', 'bounce', 'spring',
        )
        for trans in transitions:
            for mode in ('in', 'out', 'in_out'):
                self.assertEqual(ease(0.0, trans, mode), 0.0, f'{trans}/{mode} at t=0')
                self.assertEqual(ease(1.0, trans, mode), 1.0, f'{trans}/{mode} at t=1')
                mid = ease(0.5, trans, mode)
                self.assertTrue(-0.6 <= mid <= 1.6, f'{trans}/{mode} mid={mid}')

    def test_reveal_drop_z_lead_and_settle(self):
        # At t=0.12 with lead=0.2, part lifts slightly above z_start before dropping.
        lifted = reveal_drop_z(0.12, z_start=2.0, z_land=0.0, lead=0.2)
        self.assertGreater(lifted, 2.0)
        self.assertEqual(reveal_drop_z(1.0, z_start=2.0, z_land=0.0, lead=0.2), 0.0)

    def test_reveal_bus_synchronizes_sfx_and_listeners(self):
        seen = []
        bus = RevealBus(fps=30)
        bus.subscribe(seen.append)
        bus.emit('start', frame=1, phase='base')
        bus.emit('land', frame=31, node_id='gear_a', sfx='click', gain=0.9)
        bus.emit('land', frame=16, node_id='bolt_1', sfx='metal', gain=0.7)
        bus.emit('complete', frame=61)

        self.assertEqual(len(seen), 4)
        impacts = bus.to_impacts()
        self.assertEqual(impacts, [(0.5, 'metal', 0.7), (1.0, 'click', 0.9)])

        with tempfile.TemporaryDirectory() as tmp:
            out = bus.save(Path(tmp) / 'reveal.json')
            loaded = json.loads(out.read_text())
            self.assertEqual(loaded['count'], 4)
            self.assertEqual(loaded['fps'], 30)

    def test_spatial_checks_and_critic_integration(self):
        bboxes = [
            {'name': 'ground_plane', 'min_x': -5, 'max_x': 5, 'min_y': -5, 'max_y': 5, 'min_z': -0.5, 'max_z': 0.0, 'is_ground': True},
            {'name': 'lost_bolt', 'min_x': 0, 'max_x': 0.1, 'min_y': 0, 'max_y': 0.1, 'min_z': -0.8, 'max_z': -0.35},
            {'name': 'housing_a', 'min_x': 0.0, 'max_x': 1.0, 'min_y': 0.0, 'max_y': 1.0, 'min_z': 0.0, 'max_z': 1.0},
            {'name': 'housing_b', 'min_x': 0.5, 'max_x': 1.5, 'min_y': 0.0, 'max_y': 1.0, 'min_z': 0.0, 'max_z': 1.0},
        ]
        buried = check_buried_objects(bboxes)
        self.assertEqual(len(buried), 1)
        self.assertEqual(buried[0]['object'], 'lost_bolt')

        overlaps = check_aabb_overlaps(bboxes)
        self.assertEqual(len(overlaps), 1)
        self.assertEqual(overlaps[0]['objects'], ['housing_a', 'housing_b'])

        budget = check_geometry_budget(total_triangles=450_000, object_count=10)
        self.assertEqual(len(budget), 1)
        self.assertEqual(budget[0]['category'], 'triangle_budget')

        with tempfile.TemporaryDirectory() as tmp:
            pdir = Path(tmp)
            (pdir / 'preview.json').write_text(json.dumps({'media': 'abc', 'files': []}))
            (pdir / 'spatial_audit.json').write_text(json.dumps({
                'bboxes': bboxes,
                'total_triangles': 450_000,
                'object_count': 4,
            }))
            report = critique_episode(pdir, require_review=False)
            cats = {d['category'] for d in report['diagnoses']}
            self.assertIn('buried_object', cats)
            self.assertIn('triangle_budget', cats)

    def test_glb_param_specs_and_resolve(self):
        specs = param_specs({
            'radius': {'default': 0.5, 'min': 0.1, 'max': 1.0},
            'cutaway': True,
            'finish': {'default': 'brushed', 'options': ['brushed', 'matte']},
        })
        resolved = resolve_params(specs, {'radius': 2.5, 'cutaway': 'wrong', 'finish': 'glossy'})
        self.assertEqual(resolved['radius'], 1.0)
        self.assertEqual(resolved['cutaway'], True)
        self.assertEqual(resolved['finish'], 'brushed')

    def test_episode_audio_effects_mixes_reveal_bus_impacts(self):
        bus = RevealBus(fps=30)
        bus.emit('land', frame=16, node_id='piston', sfx='click', gain=-6.0)
        with tempfile.TemporaryDirectory() as tmp:
            reveal_path = Path(tmp) / 'reveal.json'
            bus.save(reveal_path)
            profile = {'impacts': []}
            fx_plain = episode_audio.effects({}, 48000, profile)
            fx_with_reveal = episode_audio.effects({}, 48000, profile, reveal_path=reveal_path)
            self.assertGreater(float(abs(fx_with_reveal - fx_plain).max()), 0.01)

    def test_render_profiler_and_arch_guard(self):
        prof = RenderProfiler()
        with prof.stage('geometry'):
            _ = sum(range(100))
        hotspots = prof.record_mesh_stats([
            {'name': 'bolt_1', 'triangles': 400, 'modifiers': []},
            {'name': 'housing', 'triangles': 42000, 'modifiers': ['Bevel', 'Boolean']},
        ])
        self.assertEqual(hotspots[0]['name'], 'housing')
        rep = prof.report()
        self.assertEqual(rep['slowest_stage']['stage'], 'geometry')

        new_files = [
            ROOT / 'geometry' / 'easing.py',
            ROOT / 'geometry' / 'glb_export.py',
            ROOT / 'review' / 'reveal_bus.py',
            ROOT / 'review' / 'spatial_checks.py',
            ROOT / 'review' / 'render_profiler.py',
            ROOT / 'review' / 'arch_guard.py',
            Path(__file__),
        ]
        self.assertEqual(check_file_line_budget(new_files, max_lines=300), [])
        self.assertEqual(check_no_emoji(new_files), [])


if __name__ == '__main__':
    unittest.main()
