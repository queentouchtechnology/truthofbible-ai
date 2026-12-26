"""XP: the day's missions and streak bonuses (no site needed)."""

import unittest

from truth_of_bible.xp import rules as R

ALL = [{"name": n, "activity": a} for n, a in (("a", "read_chapter"), ("b", "category:Games"), ("c", "category:Games"),
	("d", "quiz_completed"), ("e", "category:Reading plans"), ("f", "devotional"))]


class Missions(unittest.TestCase):
	def pick(self, day, can=lambda a: True, n=3):
		return R.pick_missions(ALL, f"someone:{day}", n, can)

	def test_same_all_day_and_always_enough(self):
		for day in range(200):
			got = self.pick(day)
			self.assertEqual(got, self.pick(day))
			self.assertEqual(len(got), 3)
			self.assertEqual(len({m["activity"] for m in got}), 3)

	def test_never_one_they_cannot_do(self):
		for day in range(200):
			got = self.pick(day, lambda a: a != "category:Reading plans")
			self.assertEqual(len(got), 3)
			self.assertNotIn("e", [m["name"] for m in got])

	def test_fewer_than_asked(self):
		self.assertEqual(len(self.pick(1, n=9)), 5)
		self.assertEqual(R.pick_missions([], "x", 3, lambda a: True), [])


class Streaks(unittest.TestCase):
	def test_reached_bonuses(self):
		bonuses = [(3, 2), (7, 5), (14, 10), (30, 0)]
		self.assertEqual(R.streak_bonuses(2, bonuses), [])
		self.assertEqual(R.streak_bonuses(8, bonuses), [(3, 2), (7, 5)])
		self.assertEqual(R.streak_bonuses(40, bonuses), [(3, 2), (7, 5), (14, 10)])


if __name__ == "__main__":
	unittest.main()
