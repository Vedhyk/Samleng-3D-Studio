"""Unit tests for Samleng 3D Studio V5 P2 benchmark and retention learning."""
import json
import tempfile
import unittest
from pathlib import Path

from benchmark import SUBJECT_BENCHMARKS, run_benchmark
from creative_director import REQUIRED_QUESTIONS
from review import record_episode_score, record_retention_metrics, suggest_improvements
from run_product import inputs
from shot_render import HERE


class V5P2Tests(unittest.TestCase):
    def test_five_subject_benchmark_ready(self):
        self.assertEqual(
            set(SUBJECT_BENCHMARKS),
            {'rice_cooker', 'gearbox', 'coffee_machine', 'refrigerator', 'washing_machine'},
        )
        summary = run_benchmark()
        self.assertEqual(summary['subject_count'], 5)
        self.assertTrue(summary['all_ready'])

    def test_retention_learning_and_episode_scores(self):
        with tempfile.TemporaryDirectory() as tmp:
            mem = Path(tmp)
            score = record_episode_score(
                'coffee-v1',
                'coffee_machine',
                {'i': -13.2, 'tp': -1.4, 'peakCPS': 14.0},
                {'verdict': 'PASS', 'diagnosis_count': 0},
                memory_dir=mem,
            )
            self.assertEqual(score['verdict'], 'PASS')
            hook_weak = record_retention_metrics(
                'coffee-v1', 58.0, 72.0, 52.0, weak_moment_sec=2.0, note='Slow opening', memory_dir=mem
            )
            self.assertEqual(hook_weak['tier'], 'needs_hook_fix')
            with self.assertRaises(ValueError):
                record_retention_metrics('bad', 110.0, 50.0, 50.0, memory_dir=mem)
            tips = suggest_improvements(memory_dir=mem)
            self.assertEqual(tips['retention_records'], 1)
            self.assertIn('coffee-v1', tips['actions'][0])

    def test_v5_plan_auto_validates_brief_and_motion(self):
        base = json.loads((HERE / 'gear_demo.json').read_text())
        brief = {q: f'Detailed answer for {q} in gear test.' for q in REQUIRED_QUESTIONS}
        brief['concepts'] = [{'title': 'Option one gear'}, {'title': 'Option two gear'}, {'title': 'Option three gear'}]
        brief['selected_concept'] = 0
        brief['selection_reason'] = 'Best mechanical clarity.'
        base['creative_brief'] = brief
        with tempfile.TemporaryDirectory(dir=HERE.parents[1] / 'tmp') as tmp:
            plan = Path(tmp) / 'v5_plan.json'
            plan.write_text(json.dumps(base))
            with self.assertRaisesRegex(ValueError, 'motion probe config'):
                inputs(plan)
            plan.with_suffix('.motion.json').write_text('{}')
            data, _, _ = inputs(plan)
            self.assertIn('creative_brief', data)


if __name__ == '__main__':
    unittest.main()
