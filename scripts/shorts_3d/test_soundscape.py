"""Regression checks for spatial sound, the edit clock and legacy mono exports."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

import numpy as np
import build_sound as bs
from engine.soundscape import RATE, STEP, band, chime, duck, echoes, pan
from summit_sound import motion, rolling

HERE = Path(__file__).parent


class SoundscapeTests(unittest.TestCase):
    def test_pan_preserves_power(self):
        signal = np.linspace(.1,.9,33)
        stereo = pan(signal,np.linspace(-1,1,len(signal)))
        np.testing.assert_allclose((stereo**2).sum(axis=1),signal**2)
        self.assertTrue(np.all(stereo.mean(axis=1)>0))
        self.assertAlmostEqual(stereo[0,1],0)
        self.assertAlmostEqual(stereo[-1,0],0)

    def test_echo_crosses_once(self):
        stereo = np.zeros((RATE,2))
        stereo[0,0] = 1
        out = echoes(stereo,[(.1,.2)])
        self.assertEqual(out[4800,1],.2)
        self.assertEqual(np.count_nonzero(out),2)
        self.assertEqual(np.count_nonzero(stereo),1)

    def test_deterministic_layers(self):
        wind = lambda: band(np.random.default_rng(7),RATE,85,410)
        np.testing.assert_array_equal(wind(),wind())
        with self.assertRaises(ValueError):
            band(np.random.default_rng(7),RATE,410,85)
        self.assertEqual(chime(880,-29)[0],0)

    def test_ducking_precedes_and_recovers(self):
        vo = np.zeros(RATE*2+13)
        vo[RATE//2:RATE] = .2
        gain = duck(vo)
        self.assertEqual(len(gain),len(vo))
        self.assertLess(gain[RATE//2-480],.8)
        self.assertGreater(gain[-1],.98)

    def test_writer_layout(self):
        with TemporaryDirectory() as root:
            path = Path(root)/'audio.wav'
            for channels in (1,2):
                signal = np.zeros(STEP) if channels==1 else np.zeros((STEP,2))
                bs.save(path,signal)
                with wave.open(str(path)) as stream:
                    self.assertEqual(stream.getnframes(),STEP)
                    self.assertEqual(stream.getnchannels(),channels)
                    self.assertEqual(stream.getframerate(),RATE)
            with self.assertRaises(ValueError):
                bs.save(path,np.zeros((2,STEP)))

    def test_stagger_and_freeze(self):
        e = json.loads((HERE/'summit.json').read_text())['events']
        blue = motion(e,0)[0]
        gold = motion(e,1)[0]
        self.assertGreater(blue[e['again']],0)
        self.assertEqual(gold[e['again']],0)
        for level in (blue,gold):
            for start,end in [('line','race'),('gold','dive'),('why','equal'),('blue','close')]:
                self.assertFalse(level[e[start]-1:e[end]-1].any())
        audio = rolling(e,1,np.random.default_rng(1))
        self.assertEqual(audio.shape,(e['end']*STEP,2))
        self.assertFalse(audio[(e['result']-1)*STEP:(e['close']-1)*STEP].any())

    def test_revision_preserves_race(self):
        old,new = [json.loads((HERE/f'{name}.json').read_text()) for name in ('race','summit')]
        for field in ('frames','events','shots','cards','planned_voice'):
            self.assertEqual(old[field],new[field])
        self.assertLess(new['production']['cover_frame'],new['events']['race'])

    def test_decode_analysis_rejects_collapsed_or_inverted_pairs(self):
        from check_stereo import analyze
        signal = np.random.default_rng(2).standard_normal(RATE)*.05
        for sign in (1,-1):
            with self.assertRaises(ValueError):
                analyze(np.column_stack((signal,signal*sign)))
        pair = pan(signal,.12)
        self.assertLess(abs(analyze(pair)['monoChangeDb']),.1)
        with self.assertRaisesRegex(ValueError,'lamp cue'):
            analyze(pair,[(7,880)])
