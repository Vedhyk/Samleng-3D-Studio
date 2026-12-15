"""Unit tests for Google Trends research helper and V5 viral script audit."""
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from audit_script import audit_v5_plan
from trend_research import (
    fetch_google_trends_rss,
    fetch_youtube_autocomplete,
    score_topic_candidates,
    validate_research_evidence,
)


class _FakeResp:
    def __init__(self, payload: bytes):
        self._payload = payload

    def read(self):
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class ViralResearchTests(unittest.TestCase):
    def test_fetch_google_trends_rss_parses_items(self):
        xml_bytes = (
            b'<?xml version="1.0" encoding="UTF-8"?>'
            b'<rss xmlns:ht="https://trends.google.com/trending/rss"><channel>'
            b'<item><title>airport collision</title><ht:approx_traffic>2000+</ht:approx_traffic>'
            b'<pubDate>Mon, 14 Dec 2026 23:10:00 -0800</pubDate>'
            b'<ht:news_item><ht:news_item_title>Runway safety</ht:news_item_title>'
            b'<ht:news_item_url>https://example.com/news</ht:news_item_url></ht:news_item>'
            b'</item></channel></rss>'
        )
        with patch('urllib.request.urlopen', return_value=_FakeResp(xml_bytes)):
            items = fetch_google_trends_rss(geo='US', limit=5)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]['title'], 'airport collision')
        self.assertEqual(items[0]['approx_traffic'], '2000+')
        self.assertEqual(items[0]['news'][0]['url'], 'https://example.com/news')

    def test_fetch_youtube_autocomplete_parses_suggestions(self):
        payload = json.dumps(['how espresso', ['how espresso works', 'how espresso machine works']]).encode('utf-8')
        with patch('urllib.request.urlopen', return_value=_FakeResp(payload)):
            items = fetch_youtube_autocomplete('how espresso')
        self.assertEqual(items, ['how espresso works', 'how espresso machine works'])

    def test_score_topic_candidates_ranks_trend_and_gap_highest(self):
        ranked = score_topic_candidates([
            {'subject': 'A', 'visual_3d_score': 3, 'demand_score': 2},
            {'subject': 'B', 'visual_3d_score': 5, 'demand_score': 5, 'trend_signal': '1000+', 'competitor_gap': 'no 3D', 'silent_hook': 'valve pops'},
            {'subject': 'C', 'visual_3d_score': 4, 'demand_score': 3, 'trend_signal': '500+'},
        ])
        self.assertEqual(ranked[0]['subject'], 'B')
        self.assertGreater(ranked[0]['score'], ranked[1]['score'])

    def test_audit_v5_plan_passes_good_script_and_catches_leaks(self):
        base = {
            'fps': 30,
            'frames': 480,
            'shots': [{'shot': 's1', 'first': 1, 'last': 480}],
            'events': {'open': 10},
            'cards': [
                {'id': 1, 'shot': 's1', 'first': 1, 'last': 120, 'cps': 15, 'text': 'Why does a 9 bar pump stall without this valve?'},
                {'id': 2, 'shot': 's1', 'first': 130, 'last': 300, 'cps': 15, 'text': 'But heat alone fails. Instead, 15 grams of coffee builds pressure until the spring snaps open.'},
                {'id': 3, 'shot': 's1', 'first': 310, 'last': 470, 'cps': 15, 'text': 'The trick is a 3 way solenoid that vents 95 degree water in 0.2 seconds.'},
            ],
            'creative_brief': {
                'trend_signal': {'query': 'how espresso machine works', 'source': 'youtube_suggest'},
                'sources': ['https://patents.google.com/patent/US5111026A/en'],
            },
        }
        good = audit_v5_plan(base)
        self.assertTrue(good['ok'], good['issues'])
        self.assertEqual(good['warnings'], [])

        bad = json.loads(json.dumps(base))
        bad['cards'][0]['text'] = 'Today we look at coffee—it is great.'
        res = audit_v5_plan(bad)
        self.assertFalse(res['ok'])
        self.assertTrue(any('em-dash' in i for i in res['issues']))
        self.assertTrue(any('greeting' in i or 'hedge' in i for i in res['issues']))

        self.assertFalse(validate_research_evidence({})['ok'])


if __name__ == '__main__':
    unittest.main()
