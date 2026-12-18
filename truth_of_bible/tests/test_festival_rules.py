"""Rules for what a festival shows, and when (no site or database needed)."""

import unittest
from datetime import date, datetime

from truth_of_bible.festivals import rules as R

START, END, DAY = datetime(2026, 12, 24), datetime(2026, 12, 30, 23, 59, 59), date(2026, 12, 25)


class ShownTest(unittest.TestCase):
	def test_strip_grows_on_the_day(self):
		got = R.shown(START, END, R.STRIP_AND_DAY, DAY)
		self.assertEqual((got["start"], got["end"], got["card"]), (START, END, "strip"))
		self.assertEqual(got["day"], (datetime(2026, 12, 25), datetime(2026, 12, 26)))

	def test_a_season_without_a_day_stays_a_strip(self):
		self.assertEqual((R.shown(START, END, None, None)["card"], R.shown(START, END, None, None)["day"]), ("strip", None))

	def test_only_on_the_day(self):
		got = R.shown(START, END, R.DAY_ONLY, DAY)
		self.assertEqual((got["start"], got["end"], got["card"]), (datetime(2026, 12, 25), datetime(2026, 12, 26), "large"))

	def test_every_day_styles(self):
		self.assertEqual(R.shown(START, END, R.LARGE, DAY)["card"], "large")
		self.assertIsNone(R.shown(START, END, R.STRIP, DAY)["day"])


class ProblemTest(unittest.TestCase):
	def test_problems(self):
		self.assertIsNone(R.problem(START, END, R.STRIP_AND_DAY, DAY))
		self.assertIn("after Start", R.problem(END, START, R.STRIP, None))
		self.assertIn("Choose", R.problem(START, END, R.DAY_ONLY, None))
		self.assertIn("between", R.problem(START, END, R.STRIP_AND_DAY, date(2027, 1, 9)))
		# An evening start on the day itself is fine (New Year from 6 pm).
		self.assertIsNone(R.problem(datetime(2026, 12, 31, 18), END.replace(year=2027, month=1), R.DAY_ONLY, date(2026, 12, 31)))


class TextsTest(unittest.TestCase):
	def test_languages(self):
		got = R.texts({"greeting": "Merry Christmas", "greeting_ta": "வாழ்த்துக்கள்"},
			[{"language": "hi", "greeting": "बड़ा दिन मुबारक"}, {"language": "fr", "greeting": ""}])
		self.assertEqual(list(got), ["en", "ta", "hi"])
		self.assertEqual(got["hi"], {"label": "", "greeting": "बड़ा दिन मुबारक", "message": ""})


if __name__ == "__main__":
	unittest.main()
