"""Scene-specific production gates and compatibility with other episode builders."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from blender_checks import dependencies, encoded, visibility

HERE = Path(__file__).parent


class BlenderChecks(unittest.TestCase):
    def test_other_scene_skips_summit_checks(self):
        data = {'production':{'builder':'some_other_scene.py'}}
        with patch('blender_checks.subprocess.run') as run:
            visibility(Path('test.json'), data, True)
            run.assert_not_called()
        self.assertEqual(encoded(None,None,data,None,None,None),{})

    def test_visibility_and_hash_inputs(self):
        for name in ('race','summit','duel','voices'):
            plan = HERE/f'{name}.json'
            data = json.loads(plan.read_text())
            modules = dependencies(data['production'])
            self.assertEqual('check_stereo' in modules,name!='race')
            self.assertEqual('check_acting' in modules,name in ('duel','voices'))
            self.assertEqual('check_mouth_pixels' in modules,name=='voices')
            with patch('blender_checks.subprocess.run') as run:
                visibility(plan,data,True)
                args = run.call_args.args[0]
                self.assertIn('--check',args)
                self.assertIn('--preview',args)
                self.assertIn(str(plan),args)
                self.assertTrue(run.call_args.kwargs['check'])

    def test_acting_uses_current_audit(self):
        data = {'production':{'builder':'build_duel.py'}}
        with TemporaryDirectory() as tmp, patch('check_acting.verify') as verify:
            folder = Path(tmp)
            (folder/'speech.json').write_text('[]')
            audit = {'events':{}}
            motion = {'bump':{}}
            verify.side_effect = ValueError('missed contact')
            with self.assertRaisesRegex(ValueError,'missed contact'):
                encoded(None,None,data,motion,audit,folder)
            verify.assert_called_once_with(data,[],motion,audit)

    def test_dialogue_blocks_frozen_mouth(self):
        data = {'production':{'builder':'build_voices.py'}}
        with TemporaryDirectory() as tmp, patch('check_acting.verify'), \
                patch('check_dialogue.check'), patch('check_mouth_pixels.check') as pixels:
            folder = Path(tmp)
            (folder/'speech.json').write_text('[]')
            pixels.side_effect = ValueError('frozen mouth')
            with self.assertRaisesRegex(ValueError,'frozen mouth'):
                encoded('plan','candidate',data,{}, {},folder)
            pixels.assert_called_once_with('plan','candidate')
