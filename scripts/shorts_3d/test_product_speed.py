"""Cache boundaries and exact decoded frame selection."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import shot_render
from product_speed import draft_frames, encoded_sheets
from run_product import inputs, version


class ProductSpeedTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.data,self.builder,self.deps=inputs(shot_render.HERE/'gear_demo.json')
        self.plan=self.base/'plan.json'
        self.data['production']['render_contract']='events-v1'
        self.data.update(frames=4,holds=[[2,3]])
        self.camera=self.base/'camera.py'
        self.camera.write_text('angle = 3')
        self.deps.append(self.camera)

    def render(self,selected=None,preview=True):
        self.plan.write_text(json.dumps(self.data))
        def worker(cmd,**kwargs):
            plan,out,selection=map(Path,cmd[cmd.index('--')+1:][:3])
            self.assertEqual(json.loads(plan.read_text()),shot_render.picture_plan(self.data))
            for f in json.loads(selection.read_text()):
                size=(540,960) if preview else (1080,1920)
                Image.new('RGB',size,(f,0,0)).save(out/f'frame_{f:04d}.jpg')
        with patch('shot_render.subprocess.check_output',return_value='Blender test'), \
             patch('shot_render.subprocess.run',side_effect=worker):
            folder=shot_render.render(self.plan,self.builder,self.base,preview,self.deps,selected=selected)
        stats=folder/'draft.json' if selected else self.base/'frames.json'
        return folder,json.loads(stats.read_text())['rendered']

    def test_draft_seeds_preview_without_approving_it(self):
        folder,count=self.render([1,3])
        self.assertEqual(count,2)
        self.assertFalse((self.base/'frames.json').exists())
        self.assertFalse((self.base/'preview.json').exists())
        self.assertEqual(self.render(),(folder,1))
        self.assertEqual((folder/'frame_0003.jpg').read_bytes(),(folder/'frame_0002.jpg').read_bytes())
        (folder/'frame_0004.jpg').write_bytes(b'bad')
        self.assertEqual(self.render(),(folder,1))
        self.assertNotEqual(self.render(preview=False)[0],folder)

    def test_audio_and_caption_edits_require_review_only(self):
        sound=self.base/'sound.py'
        sound.write_text('level = 1')
        self.data['production']['audio_deps']=[str(sound)]
        folder,_=self.render()
        def stamp():
            return version(self.plan,self.builder,self.deps)
        before=stamp()
        sound.write_text('level = 2')
        self.assertNotEqual(before,stamp())
        self.assertEqual(self.render(),(folder,0))
        before=stamp()
        self.data['cards'][0]['text']='New caption'
        self.data['production']['impacts'][0][2]=-29
        self.assertEqual(self.render(),(folder,0))
        self.assertNotEqual(before,stamp())

    def test_camera_and_event_invalidate(self):
        a,_=self.render()
        self.camera.write_text('angle = 4')
        b,count=self.render()
        self.assertNotEqual(a,b)
        self.assertEqual(count,3)
        self.data['events']['engage']+=1
        self.assertNotEqual(self.render()[0],b)

    def test_default_keeps_whole_manifest(self):
        del self.data['production']['render_contract']
        a,_=self.render()
        self.data['cards'][0]['text']='Change'
        self.assertNotEqual(self.render()[0],a)

    def test_draft_coverage(self):
        data,_,_=inputs(shot_render.HERE/'gear_demo.json')
        selected=draft_frames(data)
        self.assertTrue({1,30,91,169,270,data['production']['cover_frame']} <= set(selected))

    def test_one_based_frames_across_pages(self):
        video=self.base/'test.mkv'
        values=[30,70,110,150,190,230]
        subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pixel_format','rgb24',
                        '-video_size','54x96','-framerate','30','-i','-','-c:v','ffv1',str(video)],
                       input=b''.join(bytes([v])*54*96*3 for v in values),check=True)
        encoded_sheets(video,self.base,[[1,3],[4,6]])
        for i,expected in enumerate([(30,110),(150,230)],1):
            with Image.open(self.base/f'check-{i}.jpg') as sheet:
                for x,value in zip((100,376),expected):
                    self.assertAlmostEqual(sheet.getpixel((x,200))[0],value,delta=2)
        with self.assertRaisesRegex(ValueError,'Missing review frame'):
            encoded_sheets(video,self.base,[[7]])
