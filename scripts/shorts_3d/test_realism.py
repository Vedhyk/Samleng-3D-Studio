import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from compare_finishes import inputs
from engine.surfaces import FINISHES
from opening_review import variants
from scene_dependencies import HERE, scene_sources


class RealismTests(unittest.TestCase):
    def test_only_finish_changes(self):
        original, study = [json.loads((HERE/name).read_text())
                           for name in ('volt.openings.json','volt.realism.json')]
        self.assertNotEqual(original['name'], study['name'])
        for option in study['options']:
            self.assertIs(option.pop('realism'), True)
        self.assertEqual(list(variants(original)),list(variants(study)))

    def test_builder_dependencies(self):
        for name in ('volt_openings.py','build_volt_realism.py'):
            files = scene_sources(HERE,[HERE/name])
            for dep in ('engine/surfaces.py','volt_realism.py','lift_power_action.py'):
                self.assertIn(HERE/dep,files)
        self.assertNotIn(HERE/'volt_realism.py',scene_sources(HERE,[HERE/'build_hotel_volt.py']))

    def test_presets(self):
        for spec in FINISHES.values():
            self.assertTrue(0 <= spec.rough[0] < spec.rough[1] <= 1)
            self.assertTrue(all(0 <= v <= 1 for v in (spec.metal,spec.coat,spec.variation)))
            self.assertTrue(0 < spec.relief <= .003)
            self.assertTrue(len(spec.scale)==3 and min(spec.scale)>0)

    def test_changed_clip_requires_reinspection(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            record = dict(line='Test',sha256=hashlib.sha256(b'clip').hexdigest())
            (root/'decision.json').write_text(json.dumps(dict(candidates=dict.fromkeys('ABC',record))))
            for tag in 'ABC':
                (root/f'{tag}.mp4').write_bytes(b'clip')
            self.assertEqual(len(list(inputs(root))),3)
            (root/'C.mp4').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'Changed after review'):
                list(inputs(root))
