import json
import unittest
from pathlib import Path

from audience_plan import apply_opening, validate_opening, review_notes

class AudienceTests(unittest.TestCase):
    def setUp(self):
        self.brief = json.loads(Path(__file__).with_name('volt.audience.json').read_text())
        self.src = dict(audience=self.brief, creative_brief={}, production={}, segments=[dict(beat='hook')])

    def test_elevator_opening_before_recording(self):
        apply_opening(self.src)
        first = self.src['segments'][0]
        self.assertEqual(first['cards'][0]['text'], 'You go up. What goes down?')
        self.assertIn('counterweight', first['picture'])
        self.assertIn('Editorial hypothesis', review_notes(self.brief))
        plan = dict(audience=self.brief, shots=[dict(first, shot='up')],
                    cards=[dict(first['cards'][0], shot='up')])
        validate_opening(plan)
        self.brief['selected'] = 1
        with self.assertRaisesRegex(ValueError, 'Opening changed'):
            validate_opening(plan)

    def test_reject_dropped_words_and_duplicate_hooks(self):
        self.brief['hooks'][0]['cards'] = ['You go up.']
        with self.assertRaisesRegex(ValueError, 'spoken line'):
            apply_opening(self.src)
        self.brief['hooks'][1] = self.brief['hooks'][0]
        with self.assertRaisesRegex(ValueError, 'distinct'):
            apply_opening(self.src)

    def test_legacy_plan_unchanged(self):
        plan = {'segments': []}
        apply_opening(plan)
        self.assertEqual(plan, {'segments': []})
