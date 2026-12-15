"""Regression tests for scene fingerprints and reversible preview retirement."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from preview_cache import inventory, retire, restore
from run_product import inputs
from scene_dependencies import HERE, scene_sources
from shot_render import fingerprint


class SceneDependencies(unittest.TestCase):
    def test_nested_imports_and_cache_key(self):
        with tempfile.TemporaryDirectory() as work:
            base = Path(work).resolve()
            pkg = base/'engine'
            pkg.mkdir()
            entry = base/'build.py'
            entry.write_text('from engine.mesh import Box\n')
            (pkg/'__init__.py').write_text('')
            (pkg/'mesh.py').write_text('from . import palette\nclass Box: pass\n')
            palette = pkg/'palette.py'
            palette.write_text('import engine.mesh\nred=1')
            files = scene_sources(base, [entry])
            self.assertEqual(len(files), 4)
            before = fingerprint(files, {})
            palette.write_text('red=2')
            self.assertNotEqual(before, fingerprint(files, {}))
            with self.assertRaises(ValueError):
                scene_sources(pkg, [entry])

    def test_legacy_entry_points(self):
        from importlib import import_module
        for name in ('bunker_55s', 'bunker_v2', 'igloo_v3', 'solar_v3', 'rice_cooker_v3'):
            entry = import_module('run_' + name)
            self.assertIs(entry.main, import_module('legacy.run_' + name).main)
            self.assertTrue(entry.SCENE.is_file())

    def test_shared_mesh_is_in_slot_cache_key(self):
        _, _, deps = inputs(HERE/'slot_machine.json')
        self.assertIn(HERE/'engine/mesh.py', deps)
        self.assertIn(HERE/'engine/materials.py', deps)
        self.assertNotIn(HERE/'lake_art.py', deps)


class CacheMaintenance(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.folder = self.root/'example_preview'
        self.latest = self.folder/('a'*20)
        self.old = self.folder/('b'*20)
        for dest in (self.latest, self.old):
            dest.mkdir(parents=True)
            (dest/'picture.json').write_text('{}')
            (dest/'frame_0001.jpg').write_bytes(b'frame')
        data = dict(signature=self.latest.name, path=str(self.latest), expected=1)
        (self.folder/'frames.json').write_text(json.dumps(data))
        for key in ('preview', 'review'):
            (self.folder/f'{key}.json').write_text(json.dumps(dict(
                media='hash', version='v1', observations={'hook':'at frame 1'})))

    def age(self):
        for path in [*self.old.iterdir(), self.old]:
            os.utime(path, (1, 1))

    def test_dry_run_age_and_restore(self):
        self.assertFalse(retire(self.root)['moved'])
        self.age()
        self.assertEqual([r['status'] for r in inventory(self.root)], ['protected','eligible'])
        batch = retire(self.root)['batch']
        self.assertTrue((self.latest/'frame_0001.jpg').exists())
        self.assertTrue((self.old/'picture.json').exists())
        self.assertFalse((self.old/'frame_0001.jpg').exists())
        restore(self.root, batch)
        self.assertEqual((self.old/'frame_0001.jpg').read_bytes(), b'frame')

    def test_unreviewed_or_incomplete_cache_protected(self):
        self.age()
        (self.latest/'frame_0001.jpg').unlink()
        self.assertFalse(retire(self.root)['moved'])
        (self.latest/'frame_0001.jpg').write_bytes(b'frame')
        (self.folder/'review.json').write_text('{}')
        self.assertFalse(retire(self.root)['moved'])

    def test_no_overwrite_or_symlink_following(self):
        (self.old/'linked').symlink_to(self.latest)
        self.age()
        self.assertFalse(retire(self.root)['moved'])
        (self.old/'linked').unlink()
        self.age()
        batch = retire(self.root)['batch']
        (self.old/'frame_0001.jpg').write_bytes(b'new')
        with self.assertRaises(ValueError):
            restore(self.root, batch)
        self.assertEqual((self.old/'frame_0001.jpg').read_bytes(), b'new')
