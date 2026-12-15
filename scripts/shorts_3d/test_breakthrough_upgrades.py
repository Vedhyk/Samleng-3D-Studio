"""Unit tests for breakthrough upgrades: word-highlight captions, physics FX, callouts, and failure loops."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from creative_director import validate_creative_brief, validate_failure_loops
from episode_finish import captions
from geometry.callouts import arrow_spec, ruler_spec
from geometry.physics_fx import debris_collapse_spec, particle_burst_spec


class WordHighlightCaptionsTests(unittest.TestCase):
    def test_word_highlight_captions_use_speech_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / 'speech.json').write_text(json.dumps([
                {
                    'start': 0.0,
                    'ids': [1],
                    'spans': [[
                        {'text': 'Steel', 'start': 0.0, 'end': 0.3},
                        {'text': 'trusses', 'start': 0.3, 'end': 0.7},
                        {'text': 'hold.', 'start': 0.7, 'end': 1.0},
                    ]],
                }
            ]))
            data = {
                'cards': [{'id': 1, 'first': 1, 'last': 30, 'text': 'Steel trusses hold.'}],
                'events': {},
                'production': {'slug': 'test', 'caption_mode': 'word_highlight', 'caption_highlight': '00FFFF'},
            }
            captions(data, folder)
            ass_text = (folder / 'captions.ass').read_text()
            self.assertIn(r'{\c&H00FFFF&}Steel {\c&HFFFFFF&}trusses {\c&HFFFFFF&}hold.', ass_text)
            self.assertIn(r'{\c&HFFFFFF&}Steel {\c&H00FFFF&}trusses {\c&HFFFFFF&}hold.', ass_text)
            self.assertIn(r'{\c&HFFFFFF&}Steel {\c&HFFFFFF&}trusses {\c&H00FFFF&}hold.', ass_text)

    def test_finish_3d_short_mjs_highlight_option(self):
        with tempfile.TemporaryDirectory() as tmp:
            ass_path = Path(tmp) / 'out.ass'
            script = (
                "import { writeZackDAssCaptions } from './scripts/shorts_3d/finish_3d_short.mjs';"
                f"writeZackDAssCaptions([{{shotIndex:0,word:'One',startSec:0,endSec:0.3}},{{shotIndex:0,word:'Two',startSec:0.3,endSec:0.6}}], '{ass_path}', {{highlight:true}});"
            )
            subprocess.run(['node', '--input-type=module', '-e', script], check=True)
            text = ass_path.read_text()
            self.assertIn(r'{\c&H00FFFF&}One {\c&HFFFFFF&}Two', text)
            self.assertIn(r'{\c&HFFFFFF&}One {\c&H00FFFF&}Two', text)


class PhysicsAndCalloutsTests(unittest.TestCase):
    def test_particle_and_collapse_specs(self):
        splash = particle_burst_spec('splash', frame_start=10, frame_end=25, scale=1.5)
        self.assertEqual(splash['kind'], 'splash')
        self.assertGreater(splash['count'], 0)
        collapse = debris_collapse_spec(20, 60, mass=25.0)
        self.assertEqual(collapse['end_frame'], 60)

    def test_arrow_and_ruler_specs(self):
        arr = arrow_spec((0, 0, 0), (0, 0, 4.0))
        self.assertEqual(arr['length'], 4.0)
        self.assertGreater(arr['shaft_len'], arr['head_len'])
        ruler = ruler_spec(85.0, step_m=10.0)
        self.assertEqual(ruler['ticks'][0], 0.0)
        self.assertEqual(ruler['ticks'][-1], 80.0)


class FailureLoopContractTests(unittest.TestCase):
    def test_failure_loops_validation(self):
        brief = {
            'curiosity': 'Why does a giant disc skyscraper not roll away?',
            'visual_hook': 'Disc skyscraper rolls into the river with a splash.',
            'hidden_mechanism': 'Steel transfer trusses carry upper floors across the void.',
            'visual_proof': 'Floors collapse without trusses, then hold under trusses.',
            'creative_differentiation': 'Photoreal river reflection plus cutaway trusses.',
            'payoff': 'Lighting illuminates the river forming a lucky 8.',
            'weakest_shot': 'Slanted ceiling head-bonk needs tighter framing.',
            'concepts': ['River disc', 'City core', 'Night LED'],
            'selected_concept': 0,
            'selection_reason': 'Strongest silhouette and river reflection payoff.',
            'failure_loops': [
                {'attempt': 'Round base', 'failure': 'Rolls into river', 'fix': 'Bury flat foundation'},
                {'attempt': 'Center hole', 'failure': 'Upper floors collapse', 'fix': 'Add steel trusses'},
            ],
        }
        self.assertTrue(validate_creative_brief(brief, require_failure_loops=True))
        self.assertTrue(validate_failure_loops(brief))


if __name__ == '__main__':
    unittest.main()
