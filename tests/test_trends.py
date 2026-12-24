import json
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

    def test_without_ai_the_headlines_are_shown_as_published(self):
        rows = [{"headline": f'"x{i}" is being searched 2000+ times: Story {i}', "link": f"https://a.b/{i}", "date_posted": "d"} for i in range(6)]
        rows += [{"headline": "Casino promo code (9 points, 1 comments on Hacker News)", "link": "https://a.b/c"}, {"headline": "Новости (9 points, 1 comments on Hacker News)", "link": "https://a.b/r"},
                 {"headline": "Tool (90 points, 1 comments on Hacker News)", "link": "https://a.b/t"}]
        got = trends.plain(json.dumps([{"stories": rows}]))["interestingTweetsOrStories"]
        self.assertEqual([x["story_or_tweet_link"][-1] for x in got], ["0", "t", "1", "2", "3"])
        self.assertEqual(got[0]["description"], rows[0]["headline"])

    def test_items_keep_their_link_and_source(self):
        got = {"at": "2026-12-24T00:00:00+00:00", "scraped": 9, "sources": [], "items": [{"text": f"t{i}", "link": f"https://a.b/{i}", "source": trends.SOURCES[i % 7]} for i in range(20)]}
        with mock.patch.object(trends.trendrelay, "run", return_value=got):
            d = trends.build(AIStub())
        self.assertEqual(len(d["items"]), trends.N)
        self.assertEqual(d["items"][0], {"text": "t0", "link": "https://a.b/0", "source": "Google searches"})
        self.assertLessEqual(max(sum(x["source"] == n for x in d["items"]) for n in trends.NAMES.values()), 4)
