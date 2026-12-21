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
		self.assertEqual(got["hi"], {"label": "", "greeting": "बड़ा दिन मुबारक", "message": "", "scene_line": "", "page_title": ""})


	def test_moving_scene_words(self):
		got = R.texts({"greeting": "Merry Christmas", "scene_line": "Follow the star", "greeting_ta": "வாழ்த்துக்கள்",
			"page_title_ta": "இரட்சகர்"}, [])
		self.assertEqual((got["en"]["scene_line"], got["en"]["page_title"], got["ta"]["page_title"]),
			("Follow the star", "", "இரட்சகர்"))


class ClipTest(unittest.TestCase):
	SCENE = {"moving_scene": 1, "scene_still": "/files/a.webp", "scene_loop": "/files/a.mp4", "open_video": "/files/b.mp4",
		"open_seconds": 2.6, "close_seconds": 2.6, "scene_height": 106.3, "spare_sky": 12.6}

	def test_sent_only_when_on_and_complete(self):
		self.assertIsNone(R.clip({**self.SCENE, "moving_scene": 0}))
		self.assertIsNone(R.clip({**self.SCENE, "scene_loop": ""}))
		got = R.clip(self.SCENE)
		self.assertEqual((got["open_ms"], got["close_ms"], got["height"], got["spare_sky"]), (2600, 2600, 1.063, 0.126))

	def test_problems(self):
		self.assertIsNone(R.scene_problem({"moving_scene": 0}))
		self.assertIsNone(R.scene_problem(self.SCENE))
		self.assertIn("needs", R.scene_problem({"moving_scene": 1}))
		self.assertIn("MP4", R.scene_problem({**self.SCENE, "scene_loop": "/files/a.mov"}))
		self.assertIn("seconds", R.scene_problem({**self.SCENE, "open_seconds": 0}))


if __name__ == "__main__":
	unittest.main()
