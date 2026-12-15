"""Edit and animation invariants for the Summit Duel revision."""
import json
from pathlib import Path
import unittest

from engine.acting import acting, reaction
from race_clock import clock, BLUE, DELAY
from summit_sound import motion

HERE = Path(__file__).parent


class ActingTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((HERE/'duel.json').read_text())
        self.e = self.plan['events']

    def test_reactions_follow_results(self):
        e = self.e
        for event,after in [('gold','shock'),('blue','friends')]:
            self.assertGreaterEqual(e[after]-e[event],12)
            for frame in range(e[event]-21,e[after]):
                self.assertIsNone(reaction(frame,e))
        for shot,winner in [('shock',1),('friends',0)]:
            f = e[shot]+10
            self.assertGreater(acting(f,e,winner).lift,.95)
            self.assertGreater(acting(f,e,1-winner).surprise,.95)

    def test_pause_and_fist_bump(self):
        e = self.e
        self.assertIn('bump',self.plan['production']['checks'])
        self.assertTrue(any(k[0]=='bump' for k in self.plan['production']['impacts']))
        for i in (0,1):
            level = motion(e,i)[0]
            self.assertFalse(level[e['friends']-1:].any())
            self.assertEqual(acting(e['bump'],e,i).bump,1)
            self.assertEqual(acting(e['end'],e,i).bump,0)
            self.assertEqual(acting(e['end'],e,i).gaze,0)
        self.assertEqual(acting(e['bump']-21,e,0).bump,0)
        self.assertLess(acting(e['bump']-1,e,1).bump,1)
        self.assertAlmostEqual(clock(e['end'],e)[0],BLUE)
        self.assertEqual(clock(e['end'],e)[1],DELAY)

    def test_no_race_under_character_cuts(self):
        e = self.e
        for frame in range(1,e['end']+1):
            if reaction(frame,e) and reaction(frame+1,e):
                self.assertEqual(clock(frame,e),clock(frame+1,e))
            for i in (0,1):
                a = acting(frame,e,i)
                for value in (a.eyes,a.smile,a.lift,a.bump,a.surprise):
                    self.assertTrue(0<=value<=1)

    def test_voice_anchors_and_reset(self):
        e = self.e
        for shot in ('race','again','dive','photo'):
            self.assertIsNone(reaction(e[shot],e))
        self.assertEqual(reaction(e['bet'],e),'bet')
        self.assertEqual(reaction(e['end'],e),'friends')
        base = json.loads((HERE/'summit.json').read_text())['events']
        self.assertEqual(clock(base['end'],base),(.93,0))

    def test_mitten_sound_needs_a_speech_gap(self):
        from check_acting import breath_gap
        voice = [dict(start=2,spans=[[dict(start=0,end=.3),dict(start=.6,end=1.)]])]
        self.assertEqual(breath_gap(voice,2.4),dict(beforeMs=100,afterMs=200))
        for t in (2.15,2.31,2.59,2.8):
            with self.assertRaises(ValueError):
                breath_gap(voice,t)
