"""Activity rows sent by phones (pure functions; no site or database needed)."""

import unittest

from truth_of_bible.activity import rules as R

NOW = 1_800_000_000_000


class CleanTest(unittest.TestCase):
	def test_a_reading_row(self):
		got = R.clean({"key": "a1", "kind": "Bible", "title": "Read Acts 23", "book": 44, "chapter": 23, "verse": 1, "changed_ms": NOW - 5}, NOW)
		self.assertEqual((got["kind"], got["book"], got["chapter"], got["verse"]), ("Bible", 44, 23, 1))
		self.assertEqual(got["at_ms"], NOW - 5)

	def test_bad_rows(self):
		self.assertIsNone(R.clean(None, NOW))
		self.assertIsNone(R.clean({"kind": "Bible"}, NOW))  # no key
		self.assertIsNone(R.clean({"key": "x" * 81, "kind": "Bible"}, NOW))
		self.assertIsNone(R.clean({"key": "a", "kind": "<script>"}, NOW))

	def test_future_clock_is_cut(self):
		self.assertEqual(R.clean({"key": "a", "kind": "Quiz", "changed_ms": NOW + 10_000}, NOW)["changed_ms"], NOW)

	def test_removed_row_needs_only_key(self):
		self.assertEqual(R.clean({"key": "a", "deleted": True, "changed_ms": 5}, NOW), {"key": "a", "deleted": True, "changed_ms": 5})

	def test_long_text_trimmed_and_big_extra_dropped(self):
		got = R.clean({"key": "a", "kind": "ai", "title": "t" * 500, "extra": {"x": "y" * 5000}}, NOW)
		self.assertEqual(len(got["title"]), R.MAX_TITLE)
		self.assertEqual(got["extra"], "")

	def test_bad_numbers_become_empty(self):
		got = R.clean({"key": "a", "kind": "Bible", "book": "abc", "chapter": -3, "verse": 0}, NOW)
		self.assertEqual((got["book"], got["chapter"], got["verse"]), (None, None, None))


class KeepTest(unittest.TestCase):
	def item(self, ms, deleted=False):
		return {"changed_ms": ms, "deleted": deleted}

	def test_new_and_newer(self):
		self.assertTrue(R.keep(None, False, self.item(5)))
		self.assertFalse(R.keep(None, False, self.item(5, True)))
		self.assertTrue(R.keep(5, False, self.item(6)))
		self.assertFalse(R.keep(7, False, self.item(6)))

	def test_removed_stays_removed(self):
		self.assertFalse(R.keep(5, True, self.item(9, True)))
		self.assertTrue(R.keep(5, False, self.item(9, True)))


if __name__ == "__main__":
	unittest.main()
