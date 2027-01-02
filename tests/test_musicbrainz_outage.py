import unittest
from unittest.mock import patch
from datetime import timedelta
from pipeline import music, common

class MusicBrainzOutageTests(unittest.TestCase):
    def test_repeated_unavailability_stops_calls_but_preserves_cached_dates(self):
        cache = {"artist song 4": {"at": common.iso(common.now_utc() - timedelta(days=130)), "d": "2018-01-01"}}
        budget = [400]
        with patch.object(music.time, "sleep") as sleep, patch.object(music.common, "get", side_effect=common.FetchError("HTTP 503 from MusicBrainz")) as get:
            dates = [music._mb_first_release("Artist", f"Song {i}", cache, budget) for i in range(5)]
        self.assertEqual(get.call_count, 3)
        self.assertEqual(sleep.call_count, 3)
        self.assertEqual(dates, [None, None, None, None, "2018-01-01"])
        self.assertEqual(len(cache), 1)

    def test_success_resets_consecutive_failure_counter(self):
        budget = [400]
        error = common.FetchError("HTTP 503 from MusicBrainz")
        with patch.object(music.time, "sleep"), patch.object(music.common, "get", side_effect=[error, error, {"recordings": []}, error, error, {"recordings": []}]) as get:
            for i in range(6):
                music._mb_first_release("Artist", f"Song {i}", {}, budget)
        self.assertEqual(get.call_count, 6)
        self.assertGreater(budget[0], 0)

    def test_nontransient_errors_do_not_open_circuit(self):
        budget = [400]
        with patch.object(music.time, "sleep"), patch.object(music.common, "get", side_effect=common.FetchError("HTTP 400 from MusicBrainz")) as get:
            for i in range(4):
                music._mb_first_release("Artist", f"Song {i}", {}, budget)
        self.assertEqual(get.call_count, 4)

if __name__ == "__main__":
    unittest.main()
