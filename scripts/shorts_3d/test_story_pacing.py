import copy
import unittest

from audio_first_plan import compile_story
from story_pacing import BEATS, pacing_report, story_issues


class StoryTests(unittest.TestCase):
    def setUp(self):
        self.source = {
            'segments': [dict(shot=b, beat=b, picture='Camera follows the crate', cue=b,
                              audio='Narration', cards=[dict(text='First phrase'), dict(text='second phrase')])
                         for b in BEATS],
            'events': {b: b+'@0.5' for b in BEATS},
            'production': dict(cover_frame='hook@0', checks=['proof'],
                               notes=[['proof', 'proof@1', 500, 300, 'OPEN', 'FFFFFF']])
        }
        self.data = compile_story(self.source, [(2.5, [0, 1.1])] * len(BEATS))
        self.takes = [dict(start=(s['first']-1+(4 if i == 0 else 0))/30,
                           duration=2.5, ids=self.data['takes'][i])
                      for i, s in enumerate(self.data['shots'])]

    def test_preserve_grouped_speech_and_cues(self):
        d = self.data
        self.assertEqual(story_issues(d), [])
        self.assertEqual(d['cards'][0]['last']+1, d['cards'][1]['first'])
        self.assertEqual(d['cards'][1]['first'], 38)
        self.assertEqual(d['production']['notes'][0][1], d['shots'][3]['last'])
        self.assertEqual(d['production']['cover_frame'], 1)
        self.assertEqual(d['takes'][0], [1, 2])
        self.assertEqual(self.source['events']['hook'], 'hook@0.5')
        report = pacing_report(d, self.takes)
        self.assertEqual(report['issues'], [])
        self.assertEqual(report['tailSec'], .8)
        self.assertFalse(report['gaps'])

    def test_missing_or_out_of_shot_proof_and_outro(self):
        for role in ('proof', 'outro', 'payoff'):
            d = copy.deepcopy(self.data)
            d['events'][role] = 1
            self.assertTrue(story_issues(d))
        self.data['shots'].pop()
        self.assertTrue(story_issues(self.data))

    def test_pause_must_be_explained(self):
        self.takes[1]['duration'] = .5
        report = pacing_report(self.data, self.takes)
        self.assertIn('Unexplained', report['issues'][0])
        self.assertTrue(report['captionLinger'])
        self.data['shots'][1]['pause_reason'] = 'Wait for balance to settle'
        self.assertFalse(pacing_report(self.data, self.takes)['issues'])

    def test_overrun_and_lost_cards(self):
        self.takes[-1]['duration'] += 1
        self.assertIn('Speech extends beyond the movie', pacing_report(self.data, self.takes)['issues'])
        with self.assertRaisesRegex(ValueError, 'coverage'):
            pacing_report(self.data, self.takes[:-1])

    def test_outro_cut_alone_is_not_motion(self):
        from product_audit import check_outro_motion
        with self.assertRaisesRegex(ValueError, 'Static outro'):
            check_outro_motion([0, 80] + [0]*90, 2)
        check_outro_motion([0, 80] + [.4]*30 + [0]*60, 2)
