import re
import unittest
from unittest import mock

from pipeline import __main__ as run, trends


class AIStub:
    available = True

    def json_call(self, key, system, user, schema, max_tokens=0):
        return {"interestingTweetsOrStories": []}


class Trends(unittest.TestCase):
    def test_indian_outlets_are_blocked(self):
        for host in ("www.ndtv.com", "timesofindia.indiatimes.com", "sports.ndtv.com", "example.co.in", "www.bcci.tv", "www.sportskeeda.com"):
            self.assertTrue(re.search(trends.BLOCK, host), host)
        for host in ("www.bbc.com", "www.who.int", "techcrunch.com", "www.inc.com", "linkedin.com", "github.com", "www.digitaltrends.com"):
            self.assertFalse(re.search(trends.BLOCK, host), host)

    def test_failure_never_stops_the_news(self):
        with mock.patch.object(trends, "build", side_effect=RuntimeError("x")), mock.patch.object(run.common, "load_json", return_value={"trends": {"items": [1]}}):
            self.assertEqual(run._with_trends({"regions": 1}, None), {"regions": 1, "trends": {"items": [1]}})

    def test_items_keep_their_link_and_source(self):
        got = {"at": "2026-12-24T00:00:00+00:00", "scraped": 9, "sources": [], "items": [{"text": f"t{i}", "link": f"https://a.b/{i}", "source": trends.SOURCES[i % 7]} for i in range(20)]}
        with mock.patch.object(trends.trendrelay, "run", return_value=got):
            d = trends.build(AIStub())
        self.assertEqual(len(d["items"]), trends.N)
        self.assertEqual(d["items"][0], {"text": "t0", "link": "https://a.b/0", "source": "Google searches"})
        self.assertLessEqual(max(sum(x["source"] == n for x in d["items"]) for n in trends.NAMES.values()), 4)
