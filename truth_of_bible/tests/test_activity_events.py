import unittest

from truth_of_bible.activity import rules


class TestActivityEvents(unittest.TestCase):
	def test_empty_table_uses_built_in_list(self):
		self.assertIsNone(rules.recorded_events([]))

	def test_recorded_only_kept_rows(self):
		rows = [{"event": "bible_search", "record": 1}, {"event": "verse_opened", "record": 0},
				{"event": "Bad Name!", "record": 1}, {"event": "screen:Bible Places", "record": 1}]
		self.assertEqual(rules.recorded_events(rows), {"bible_search", "screen:Bible Places"})

	def test_shown_rules(self):
		rows = [
			{"event": "bible_search", "show": 1, "kind": "search", "title": 'Searched "{query}"', "opens": "Bible search", "once_a_day": 1},
			{"event": "verse_opened", "show": 0, "title": "x"},
			{"event": "quiz_completed", "show": 1, "title": ""},
			{"event": "screen:Bible Places", "show": 1, "kind": "bad kind!", "title": "Opened Bible Places"},
		]
		out = rules.shown_rules(rows)
		self.assertEqual([r["event"] for r in out], ["bible_search", "screen:Bible Places"])
		self.assertEqual(out[0], {"event": "bible_search", "kind": "search", "title": 'Searched "{query}"',
								  "opens": "Bible search", "once_a_day": 1})
		self.assertEqual(out[1]["kind"], "activity")


if __name__ == "__main__":
	unittest.main()
