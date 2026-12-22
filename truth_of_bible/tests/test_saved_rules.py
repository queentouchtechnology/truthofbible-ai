"""Rules for saved things changed on two phones (pure functions; no site or database needed)."""

import unittest

from truth_of_bible.saved import rules as R


def item(kind="highlight", payload=None, deleted=False, ms=100):
	return {"kind": kind, "payload": payload or {}, "deleted": deleted, "changed_ms": ms}


def stored(payload=None, deleted=False, ms=50, rev=5):
	return {"payload": payload or {}, "deleted": deleted, "changed_ms": ms, "rev": rev}


class DecideTest(unittest.TestCase):
	def test_new_thing_is_stored(self):
		self.assertEqual(R.decide(None, item(payload={"color": 1}), 0)["payload"], {"color": 1})
		self.assertIsNone(R.decide(None, item(deleted=True), 0))

	def test_newest_highlight_wins(self):
		self.assertEqual(R.decide(stored({"color": 1}, ms=50), item(payload={"color": 2}, ms=60), 0)["payload"], {"color": 2})
		self.assertIsNone(R.decide(stored({"color": 1}, ms=70), item(payload={"color": 2}, ms=60), 0))

	def test_removed_then_saved_again(self):
		self.assertFalse(R.decide(stored(deleted=True, ms=50), item(payload={"color": 2}, ms=60), 9)["deleted"])
		self.assertTrue(R.decide(stored({"color": 1}, ms=50), item(deleted=True, ms=60), 9)["deleted"])

	def test_unseen_note_keeps_both(self):
		got = R.decide(stored({"note": "phone A"}, ms=50, rev=5), item("note", {"note": "phone B"}, ms=60), 4)
		self.assertEqual(got["payload"]["note"], "phone A\n\nphone B")
		got = R.decide(stored({"note": "phone A"}, ms=70, rev=5), item("note", {"note": "phone B"}, ms=60), 4)
		self.assertEqual(got["payload"]["note"], "phone B\n\nphone A")

	def test_seen_note_is_replaced(self):
		got = R.decide(stored({"note": "old"}, ms=50, rev=5), item("note", {"note": "new"}, ms=60), 5)
		self.assertEqual(got["payload"]["note"], "new")

	def test_sending_twice_changes_nothing(self):
		self.assertIsNone(R.decide(stored({"note": "a\n\nb"}, ms=60, rev=6), item("note", {"note": "b"}, ms=60), 4))

	def test_deleting_an_older_note_keeps_the_newer_text(self):
		self.assertIsNone(R.decide(stored({"note": "newer"}, rev=6), item("note", deleted=True, ms=999), 5))


class CleanTest(unittest.TestCase):
	def test_clean(self):
		self.assertIsNone(R.clean({"kind": "other", "key": "1"}, 10))
		self.assertIsNone(R.clean({"kind": "note", "key": "", "payload": {}}, 10))
		self.assertIsNone(R.clean("x", 10))
		self.assertEqual(R.clean({"kind": "note", "key": "1:1:1", "payload": {"note": "a"}, "changed_ms": 99}, 10)["changed_ms"], 10)


class PrayerTest(unittest.TestCase):
	def test_two_phones_join(self):
		a = {"days": ["2026-12-01"], "times": 3, "notes": [{"at": "1", "text": "x"}], "mine": [{"id": "p1", "count": 2}], "changed": 5}
		b = {"days": ["2026-12-02"], "times": 1, "notes": [{"at": "2", "text": "y"}], "mine": [{"id": "p1", "count": 4}, {"id": "p2"}], "changed": 6}
		got = R.decide(stored(a, ms=50), item("prayer", b, ms=60), 9)["payload"]
		self.assertEqual(got["days"], ["2026-12-01", "2026-12-02"])
		self.assertEqual(got["times"], 3)
		self.assertEqual(len(got["notes"]), 2)
		self.assertEqual({m["id"]: m.get("count") for m in got["mine"]}, {"p1": 4, "p2": None})

	def test_removed_prayer_stays_out(self):
		a = {"mine": [{"id": "p1"}, {"id": "p2"}]}
		b = {"mine": [{"id": "p2"}], "gone": ["p1"]}
		got = R.merge_prayer(a, b)
		self.assertEqual([m["id"] for m in got["mine"]], ["p2"])


if __name__ == "__main__":
	unittest.main()
