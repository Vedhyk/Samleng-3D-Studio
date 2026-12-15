"""Independent time, energy, convergence and edit checks for the ball race."""
import json
from math import hypot, sqrt
from pathlib import Path
import unittest

from engine.rolling import RollingPath
from race_clock import TRACKS, BLUE, GOLD, MARGIN, DELAY, clock, path


class RollingTests(unittest.TestCase):
    def test_straight_ramp_from_rest(self):
        length = hypot(4,2.6)
        accel = 5*9.81*2.6/(7*length)
        self.assertAlmostEqual(BLUE,sqrt(2*length/accel),places=10)
        self.assertAlmostEqual(TRACKS[0].sample(BLUE/2)[2],length/4,places=10)

    def test_convergence_and_energy(self):
        for lane,track in enumerate(TRACKS):
            refined = RollingPath(path(i/8192,lane) for i in range(8193))
            self.assertLess(abs(track.finish-refined.finish),.00001)
            for j in reversed(range(101)):
                _,z,_,v = track.sample(track.finish*j/100)
                self.assertAlmostEqual(.7*v*v,9.81*(3.25-z),places=8)
        self.assertGreater(TRACKS[1].lengths[-1],TRACKS[0].lengths[-1])
        self.assertLess(GOLD,BLUE)
        self.assertAlmostEqual(TRACKS[0].speeds[-1],TRACKS[1].speeds[-1])
        self.assertEqual(round(MARGIN*1000),14)

    def test_cues_follow_physics(self):
        plan = json.loads(Path(__file__).with_name('race.json').read_text())
        e = plan['events']
        for event,expected,lane in [('gold',GOLD,1),('blue',BLUE,0)]:
            t,lag = clock(e[event],e)
            self.assertAlmostEqual(t-lane*lag,expected)
            other = 1-lane
            self.assertLess(t-other*lag,TRACKS[other].finish)
            before,_ = clock(e[event]-1,e)
            self.assertLess(before-lane*lag,expected)
        self.assertEqual(clock(e['again'],e),(0,DELAY))
        self.assertEqual(clock(e['why'],e),(.5,0))
        self.assertLess(clock(e['line']-1,e)[0],GOLD)

    def test_invalid_tracks(self):
        for pts in ([],[(0,0)],[(0,0),(1,1)],[(0,0),(1,0)],[(0,0),(0,0)]):
            with self.assertRaises(ValueError):
                RollingPath(pts)

    def test_answer_must_follow_visible_finish(self):
        from story_pacing import story_issues
        plan = json.loads(Path(__file__).with_name('race.json').read_text())
        self.assertEqual(story_issues(plan),[])
        race = next(s for s in plan['shots'] if s['shot']=='race')
        answer = [c for c in plan['cards'] if c['shot']=='race'][1]
        answer['first'] = plan['events']['gold']
        self.assertIn('must follow gold',story_issues(plan)[0])
        race['reveal_after']['card'] = 3
        self.assertIn('Invalid reveal_after',story_issues(plan)[0])
