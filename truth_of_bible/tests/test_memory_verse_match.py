import unittest

from truth_of_bible.memory_verses import match

VERSE = "Trust in the LORD with all your heart, and lean not on your own understanding."


class TestCompare(unittest.TestCase):
	def test_exact_recitation_scores_full(self):
		r = match.compare(VERSE, "trust in the lord with all your heart and lean not on your own understanding")
		self.assertEqual(r["score"], 100)
		self.assertEqual(r["total"], 15)
		self.assertTrue(all(r["said"]))

	def test_punctuation_and_capitals_never_count(self):
		r = match.compare(VERSE, "Trust in the Lord, with ALL your heart; and lean not on your own understanding!")
		self.assertEqual(r["score"], 100)

	def test_missed_words_are_marked(self):
		r = match.compare(VERSE, "trust in the lord with all your heart and not on your own")
		self.assertEqual(r["matched"], 13)
		self.assertEqual(r["score"], 87)
		self.assertFalse(r["said"][9])   # lean
		self.assertFalse(r["said"][14])  # understanding
		self.assertEqual(r["words"][14], "understanding.")

	def test_extra_words_and_reference_are_ignored(self):
		r = match.compare(VERSE, "proverbs three five um trust in the lord with all your heart and lean not on your own understanding amen")
		self.assertEqual(r["score"], 100)

	def test_words_out_of_order_do_not_all_count(self):
		r = match.compare("one two three four five six", "six five four three two one")
		self.assertLess(r["score"], 40)

	def test_small_recognition_slips_are_forgiven(self):
		r = match.compare("Nebuchadnezzar the king of Babylon", "nebuchadnezer the king of babilon")
		self.assertEqual(r["score"], 100)

	def test_different_short_words_are_not_forgiven(self):
		self.assertFalse(match.same_word("a", "i"))
		self.assertFalse(match.same_word("in", "on"))
		self.assertTrue(match.same_word("him", "his"))

	def test_empty_heard_scores_zero(self):
		r = match.compare(VERSE, "")
		self.assertEqual(r["score"], 0)
		self.assertEqual(len(r["said"]), 15)

	def test_other_scripts(self):
		tamil = "கர்த்தர் என் மேய்ப்பராயிருக்கிறார்; நான் தாழ்ச்சியடையேன்."
		self.assertEqual(match.compare(tamil, "கர்த்தர் என் மேய்ப்பராயிருக்கிறார் நான் தாழ்ச்சியடையேன்")["score"], 100)
		hindi = "यहोवा मेरा चरवाहा है, मुझे कुछ घटी न होगी।"
		self.assertEqual(match.compare(hindi, "यहोवा मेरा चरवाहा है मुझे कुछ घटी न होगी")["score"], 100)

	def test_empty_verse(self):
		self.assertEqual(match.compare("", "anything")["total"], 0)


class TestReviewGap(unittest.TestCase):
	def test_steps_and_repeat(self):
		self.assertEqual(match.review_gap("2,7,30", 0), 2)
		self.assertEqual(match.review_gap("2,7,30", 1), 7)
		self.assertEqual(match.review_gap("2,7,30", 2), 30)
		self.assertEqual(match.review_gap("2,7,30", 9), 30)

	def test_bad_settings_fall_back(self):
		self.assertEqual(match.review_gap("", 0), 2)
		self.assertEqual(match.review_gap("x, -1", 1), 7)


if __name__ == "__main__":
	unittest.main()
