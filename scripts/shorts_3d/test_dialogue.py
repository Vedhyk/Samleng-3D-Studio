import json
from pathlib import Path
import unittest
import numpy as np

from dialogue import bind, cues, tighten
from shot_render import picture_plan
from engine.acting import acting


class DialogueTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(Path(__file__).with_name('voices.json').read_text())

    def test_per_take_voice(self):
        cast = self.plan['cast']
        lines = [{},{}]
        bind(lines,self.plan['shots'][:2],cast)
        self.assertEqual([line['voice'] for line in lines],[cast[n]['voice'] for n in ('Mia','Kai')])
        with self.assertRaises(ValueError):
            bind([{}],[{'speaker':'Unknown'}],cast)
        cast['Kai']['voice'] = cast['Mia']['voice']
        with self.assertRaises(ValueError):
            bind(lines,self.plan['shots'][:2],cast)

    def test_silence_only(self):
        words = [dict(start=0,end=.2),dict(start=1.,end=1.2),dict(start=2.,end=2.3)]
        wave = np.zeros(2300)
        wave[100:160],wave[1090:1150],wave[2000:] = .5,.6,.8
        trimmed,updated = tighten(wave,words,1000)
        self.assertEqual(len(trimmed),1200)
        np.testing.assert_array_equal(trimmed[trimmed!=0],wave[wave!=0])
        self.assertAlmostEqual(updated[2]['start'],.9)
        self.assertEqual(words[2]['start'],2.)
        wave[600] = .1
        self.assertEqual(len(tighten(wave,words,1000)[0]),1750)

    def test_closure_rounding_and_rest(self):
        stats = [dict(start=.1,duration=.3,speaker='Kai',
                      spans=[[dict(text='blue',start=0,end=.2)]])]
        sound = np.ones(1600*15)
        sync = cues(sound,stats,self.plan['cast'])
        t = sync['tracks']['Kai']
        self.assertEqual(t[3],[.001,1])
        self.assertEqual(t[4],[1,1])
        self.assertEqual(t[9],[0,0])
        self.assertFalse(any(v[0] for v in sync['tracks']['Mia']))
        self.assertNotEqual(sync['audio'],cues(sound*.5,stats,self.plan['cast'])['audio'])
        with self.assertRaises(ValueError):
            cues(sound,stats*2,self.plan['cast'])

    def test_cover_and_contract(self):
        d = self.plan
        self.assertIn('lip_sync',picture_plan(d))
        for i in (0,1):
            self.assertGreater(acting(d['production']['cover_frame'],d['events'],i).eyes,.7)
        for a,b in zip(*d['lip_sync']['tracks'].values()):
            self.assertFalse(a[0] and b[0])

    def test_audio_conform_rejects_drift_and_fallback(self):
        from copy import deepcopy
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from episode_audio import speech
        import build_sound as bs

        data = deepcopy(self.plan)
        data.pop('lip_sync')
        data['shots'] = data['shots'][:1]
        data['cards'] = data['cards'][:1]
        data['frames'] = data['shots'][0]['last']
        words = [dict(text=s,start=i*.2,end=(i+1)*.2)
                 for i,s in enumerate(('Which','ball','wins'))]
        audio = np.linspace(0, .2, 28800)
        name = data['cast']['Mia']['voice']
        with TemporaryDirectory() as folder, patch.object(bs,'prefetch_neural',return_value=True), \
                patch.object(bs,'say',return_value=(audio,1.,words,name)) as say:
            speech(data,Path(folder),[[1]])
            self.assertEqual(data['cards'][0]['speaker'],'Mia')
            self.assertEqual(say.call_args.args[0]['voice'],name)
            say.return_value = (audio*.99,1.,words,name)
            with self.assertRaisesRegex(ValueError,'Replan speech'):
                speech(data,Path(folder),[[1]])
            say.return_value = (audio,1.,words,'Fallback')
            with self.assertRaisesRegex(ValueError,'fallback'):
                speech(data,Path(folder),[[1]])
