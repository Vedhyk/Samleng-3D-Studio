"""Unit tests for Samleng 3D Studio V5 P1 modules."""
import json
import tempfile
import unittest
from pathlib import Path

from cinematography import CAMERA_PRESETS, LIGHTING_PROFILES, get_camera_preset, get_lighting_profile
from creative_director import REQUIRED_QUESTIONS, validate_creative_brief
from geometry import detail_spec
from materials import PBR_PRESETS, get_material_preset
from review import critique_episode


class V5P1Tests(unittest.TestCase):
    def _valid_brief(self):
        brief = {q: f'Detailed answer for {q} in coffee machine episode.' for q in REQUIRED_QUESTIONS}
        brief['concepts'] = [
            {'title': 'Internal boiler pressure build-up'},
            {'title': 'Water path from reservoir to cup'},
            {'title': 'Grind size extraction resistance'},
        ]
        brief['selected_concept'] = 1
        brief['selection_reason'] = 'Best visual cutaway flow and clear before/after contrast.'
        return brief

    def test_creative_director_contract(self):
        brief = self._valid_brief()
        self.assertTrue(validate_creative_brief(brief))
        bad_concepts = self._valid_brief()
        bad_concepts['concepts'] = bad_concepts['concepts'][:2]
        with self.assertRaises(ValueError):
            validate_creative_brief(bad_concepts)
        bad_q = self._valid_brief()
        bad_q['visual_hook'] = 'ok'
        with self.assertRaises(ValueError):
            validate_creative_brief(bad_q)

    def test_camera_and_lighting_profiles(self):
        expected_cams = {'hero', 'macro', 'tracking', 'cutaway', 'locked', 'comparison', 'orbit', 'match_cut'}
        self.assertEqual(set(CAMERA_PRESETS), expected_cams)
        self.assertEqual(get_camera_preset('locked')['motion'], 'static')
        expected_lights = {
            'kitchen_daylight', 'product_studio', 'industrial_workshop',
            'scientific_laboratory', 'outdoor_environment', 'interior_cutaway', 'low_light_reveal',
        }
        self.assertEqual(set(LIGHTING_PROFILES), expected_lights)
        self.assertGreater(get_lighting_profile('kitchen_daylight')['key_energy'], 0)

    def test_geometry_and_materials_library(self):
        self.assertTrue(detail_spec('hero')['include_fasteners'])
        self.assertFalse(detail_spec('background')['include_fasteners'])
        self.assertIn('coffee_liquid', PBR_PRESETS)
        self.assertAlmostEqual(get_material_preset('clear_water')['ior'], 1.333)

    def test_independent_visual_critic_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / 'preview.json').write_text(json.dumps({'version': 'v1', 'media': 'm1'}))
            fail_report = critique_episode(d, require_review=True)
            self.assertEqual(fail_report['verdict'], 'FAIL')
            self.assertTrue((d / 'critic_report.json').is_file())

            (d / 'review.json').write_text(json.dumps({
                'media': 'm1',
                'observations': {
                    'hook': 'F1 visible boiler',
                    'mechanism': 'F45 valve opens 30px',
                    'framing': 'F1-F90 centered',
                    'audio': 'F45 click -13.2 LUFS',
                },
            }))
            (d / 'motion_proof.json').write_text(json.dumps({
                'release': {'frame': 45, 'object': 'Valve', 'displacementPx': 30.0}
            }))
            (d / 'audit.json').write_text(json.dumps({
                'i': -13.2, 'tp': -1.5, 'events': {'release': {'roiDelta': 0.2}}
            }))
            roi_fail = critique_episode(d, require_review=True)
            self.assertEqual(roi_fail['verdict'], 'FAIL')
            self.assertEqual(roi_fail['diagnoses'][0]['category'], 'motion_qa')

            (d / 'audit.json').write_text(json.dumps({
                'i': -13.2, 'tp': -1.5, 'events': {'release': {'roiDelta': 12.5}}
            }))
            pass_report = critique_episode(d, require_review=True)
            self.assertEqual(pass_report['verdict'], 'PASS')
            self.assertEqual(pass_report['diagnosis_count'], 0)


if __name__ == '__main__':
    unittest.main()
