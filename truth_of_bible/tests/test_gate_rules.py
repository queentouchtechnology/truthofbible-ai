"""Gate, the Bible game: prices, XP and versions (no site needed)."""

import unittest

from truth_of_bible.gate import rules as R
from truth_of_bible.gate.defaults import NAMES, PRICES

CFG = {"story_xp": 100, "review_xp": 10, "fun_xp": 5, "task_most": 300, "play_day": 150}


class Prices(unittest.TestCase):
	def test_first_prices_can_be_read_and_have_names(self):
		prices, daily, wrong = R.read_prices(PRICES)
		self.assertEqual(wrong, [])
		self.assertEqual(set(prices), set(NAMES))
		self.assertEqual((prices["house"], prices["jet"], daily["p_hotel"]), (150, 6000, 150))

	def test_wrong_lines_are_named(self):
		prices, _daily, wrong = R.read_prices("# Home\n\nhouse = 10\nvilla 600\njet = -5\nbus = 1,500,3")
		self.assertEqual(prices, {"house": 10})
		self.assertEqual(wrong, ["villa 600", "jet = -5", "bus = 1,500,3"])


class Earned(unittest.TestCase):
	def worth(self, key, xp, play=0):
		return R.worth(R.clean_earned({"key": key, "xp": xp}), CFG, play)

	def test_the_phone_cannot_say_what_a_story_is_worth(self):
		self.assertEqual(self.worth("task:event_goliath", 999999), 100)
		self.assertEqual(self.worth("review:goliath:1", 500), 10)
		self.assertEqual(self.worth("fun:sea:fishing", 500), 5)

	def test_missions_and_games_have_a_most(self):
		self.assertEqual(self.worth("task:city_ambulance", 150), 150)
		self.assertEqual(self.worth("task:city_ambulance", 5000), 300)
		self.assertEqual(self.worth("play:a1", 20), 20)
		self.assertEqual(self.worth("play:a1", 20, play=140), 10)
		self.assertEqual(self.worth("play:a1", 20, play=150), 0)
		self.assertEqual(self.worth("before:old", 99999), R.BEFORE_MOST)

	def test_bad_rows(self):
		for raw in (None, 5, {}, {"key": "gift:me", "xp": 5}, {"key": "task:", "xp": 5}, {"key": "task:a\nb"}, {"key": "task:a", "xp": "x"}, {"key": "task:a", "xp": float("inf")}):
			self.assertIsNone(R.clean_earned(raw))
		self.assertEqual(R.clean_earned({"key": "task:a", "xp": -50})["xp"], 0)


class Versions(unittest.TestCase):
	def test_states(self):
		self.assertEqual(R.update_state("0.9.0", "1.2.0", "1.0.0"), "must")
		self.assertEqual(R.update_state("1.0", "1.2.0", "1.0.0"), "can")
		self.assertEqual(R.update_state("1.10.0", "1.9.0", "1.2"), "")
		self.assertEqual(R.update_state("1.0.0", "", ""), "")
		self.assertEqual(R.update_state("", "9", "9"), "")


if __name__ == "__main__":
	unittest.main()
