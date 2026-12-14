"""Offline regressions for the product shorts pipeline."""
import copy
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image

import audit_script
import build_sound
import episode_audio
import episode_finish
import product_audit
import shot_render
from speech_spans import align_cards,match_frame

PLAN=json.loads(Path(__file__).with_name('rice_v4.json').read_text())


class ProductTest(unittest.TestCase):
    def test_oil_is_not_boils(self):
        words={'beats':{'boil':[1,495],'twist':[1321,1620]},'total_frames':1620,
               'wordOnsets':[{'word':'boils','frame':329},{'word':'Oil?','frame':1373}]}
        self.assertEqual(match_frame(words,'oil'),1373)
        with self.assertRaises(ValueError):
            match_frame(words,'oil',stage='boil')

    def test_compound_boundaries(self):
        words=[dict(text='100 degrees',start=.1,end=.75),dict(text='Celsius',start=.8,end=1.)]
        self.assertEqual(align_cards(['100 degrees Celsius.'],words)[0][0]['text'],'100 degrees')
        line=dict(start=3,end=5,cards=['100 degrees Celsius.'],stage='water')
        _,slices=build_sound.caption_events(line,None,words)
        self.assertEqual(slices[1][0],114)
        self.assertEqual(len(slices),2)
        with self.assertRaises(ValueError):
            align_cards(['105 degrees Celsius'],words)

    def test_rollover(self):
        self.assertEqual(build_sound.timestamp(1800),'0:01:00.00')
        self.assertEqual(build_sound.srt_stamp(2701),'00:01:30,033')

    def test_slots(self):
        audit_script.validate_edit(PLAN)
        takes=list(episode_audio.takes(PLAN['cards'],PLAN['takes']))
        self.assertEqual(len(takes),15)
        self.assertFalse(any(t['start']<35.667<t['end'] for t in takes))
        self.assertFalse(any(t['start']<49.2<t['end'] for t in takes))
        with tempfile.TemporaryDirectory() as tmp:
            episode_finish.captions(PLAN,Path(tmp))
            self.assertEqual((Path(tmp)/'captions.srt').read_text().count('-->'),len(PLAN['cards']))

    def test_reject_bad_edits(self):
        for key in ('cards','shots','holds','events'):
            data=copy.deepcopy(PLAN)
            if key=='holds':
                data[key].append([1000,1100])
            elif key=='events':
                data[key]['reveal']=0
            else:
                data[key][1]['first']=1
            with self.assertRaises(ValueError):
                audit_script.validate_edit(data)

    def test_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'frame.jpg'
            self.assertFalse(shot_render.valid(p,(5,5)))
            Image.new('RGB',(5,5)).save(p)
            self.assertTrue(shot_render.valid(p,(5,5)))
            self.assertFalse(shot_render.valid(p,(6,6)))
            a=shot_render.fingerprint([p],{'e':1})
            self.assertNotEqual(a,shot_render.fingerprint([p],{'e':2}))
            p.write_bytes(b'bad jpeg')
            self.assertFalse(shot_render.valid(p,(5,5)))
            self.assertNotEqual(a,shot_render.fingerprint([p],{'e':1}))

    def test_mechanical_transients(self):
        fx=episode_audio.effects(PLAN['events'],PLAN['frames']*1600,PLAN['production'])
        for name in ('teaser_release','press_latched','main_release','prediction_release_B'):
            p=(PLAN['events'][name]-1)*1600
            peak=np.argmax(abs(fx[p-1600:p+3200]))-1600
            self.assertTrue(0<=peak<1600, (name,peak))

    def test_script_advisories(self):
        result=audit_script.audit_beats('short',[(0,2,'one','Watch the switch.')])
        self.assertTrue(result['ok'])
        self.assertTrue(result['warnings'])
        with self.assertRaises(ValueError):
            audit_script.audit_beats('gap',[(0,2,'one','One'),(3,4,'two','Two')])

    def test_static_mechanism_with_moving_background_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            for i in range(1, 31):
                img = Image.new('RGB', (234, 416), (20, 20, 20))
                arr = np.array(img)
                # Moving background band inside core[160:335] but outside target ROI
                shift = (i * 7) % 180
                arr[290:330, shift:shift + 40] = (230, 230, 230)
                # Static target object at center ROI (x: 90..140, y: 180..230)
                arr[180:230, 90:140] = (180, 120, 60)
                Image.fromarray(arr).save(tmp_dir / f'f_{i:04d}.png')
            video = tmp_dir / 'static_obj.mp4'
            subprocess.run([
                'ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-i', str(tmp_dir / 'f_%04d.png'),
                '-f', 'lavfi', '-i', 'anoisesrc=d=1:c=white:r=48000:a=0.15',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(video),
            ], check=True)
            data = {
                'frames': 30,
                'cards': [{'first': 1, 'last': 30, 'text': 'Test'}],
                'events': {'release': 15},
                'shots': [{'shot': 's1', 'first': 1, 'last': 30}],
                'production': {'checks': ['release']},
            }
            proof = {'release': {'before': 14, 'after': 18, 'roi': [415, 830, 646, 1061]}}
            with self.assertRaisesRegex(ValueError, 'Static target object'):
                product_audit.decode_check(video, data, tmp_dir / 'frames.csv', motion_proof=proof)

            # Now move the target object inside ROI on frames 16..30
            for i in range(16, 31):
                p = tmp_dir / f'f_{i:04d}.png'
                arr = np.array(Image.open(p))
                arr[180:230, 90:140] = (20, 20, 20)
                arr[205:255, 90:140] = (240, 200, 80)
                Image.fromarray(arr).save(p)
            video_moving = tmp_dir / 'moving_obj.mp4'
            subprocess.run([
                'ffmpeg', '-v', 'error', '-y', '-framerate', '30', '-i', str(tmp_dir / 'f_%04d.png'),
                '-f', 'lavfi', '-i', 'anoisesrc=d=1:c=white:r=48000:a=0.15',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', str(video_moving),
            ], check=True)
            res = product_audit.decode_check(video_moving, data, tmp_dir / 'frames2.csv', motion_proof=proof)
            self.assertGreaterEqual(res['release']['roiDelta'], 1.0)


if __name__=='__main__':
    unittest.main()
