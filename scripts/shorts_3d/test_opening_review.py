import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image

from engine.motion import blend, settle, travel
from opening_review import motion, variants
from scene_dependencies import HERE, scene_sources


class CinematicTests(unittest.TestCase):
    def test_trapezoidal_travel(self):
        positions = [travel(i, 0, 90, 15) for i in range(-1, 92)]
        self.assertEqual(positions[0], 0)
        self.assertEqual(positions[-1], 1)
        self.assertEqual(positions, sorted(positions))
        for a,b in zip(positions, reversed(positions)):
            self.assertAlmostEqual(a+b, 1)
        with self.assertRaises(ValueError):
            travel(1, 0, 10, 6)

    def test_seeking_and_settling(self):
        self.assertEqual(blend((0,1), (2,3), .5), (1,2))
        self.assertAlmostEqual(settle(0), 0)
        self.assertAlmostEqual(settle(3), 1)
        with self.assertRaises(ValueError):
            settle(1, damping=2)

    def test_distinct_openings_and_cache_dependencies(self):
        cfg = json.loads((HERE/'volt.openings.json').read_text())
        options = list(variants(cfg))
        self.assertEqual([t for t,_,_ in options], list('ABC'))
        self.assertEqual(len(set(h['line'] for _,h,_ in options)), 3)
        self.assertNotEqual(options[0][2]['events'], options[1][2]['events'])
        files = scene_sources(HERE, [HERE/cfg['builder']])
        for name in ('engine/camera.py','engine/motion.py','engine/finish.py',
                     'cinematography/camera_profiles.py','cinematography/lighting_profiles.py'):
            self.assertIn(HERE/name, files)
        cfg['options'][1]['choice'] = 0
        with self.assertRaises(ValueError):
            list(variants(cfg))

    def test_static_and_moving_frames(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            for i,value in enumerate((40,40,110),1):
                Image.new('L',(108,192),value).save(path/f'frame_{i:04d}.jpg')
            self.assertEqual(motion(path,2)['movingFrames'], 0)
            self.assertEqual(motion(path,3)['movingFrames'], 1)

    def test_decoded_hold_and_blank(self):
        from opening_critic import continuity
        import numpy as np
        pixels = np.zeros((30,320,180,3), dtype=np.uint8)
        with self.assertRaisesRegex(ValueError,'Blank'):
            continuity(pixels)
        pixels[:,:,90:] = 255
        self.assertTrue(continuity(pixels)['inspectHold'])
        pixels[::2] = 255-pixels[::2]
        self.assertEqual(continuity(pixels)['firstSecondMoving'],29)
