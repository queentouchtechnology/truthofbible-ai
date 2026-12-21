import unittest

from truth_of_bible.memory_verses import match

VERSE = "Trust in the LORD with all your heart, and lean not on your own understanding."

TAMIL = "அவள் ஒரு குமாரனைப் பெறுவாள். அவருக்கு இயேசு என்று பேரிடுவாயாக; ஏனெனில் அவர் தமது ஜனங்களின் பாவங்களை நீக்கி அவர்களை இரட்சிப்பார் என்றான்."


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

	def test_long_words_split_or_joined(self):
		said_all = "அவள் ஒரு குமாரனை பெறுவாள் அவருக்கு இயேசு என்று பேர் இடுவாயாக ஏன் எனில் அவர் தமது சனங்களின் பாவங்களை நீக்கி அவர்களை ரட்சிப்பார் என்றான்"
		fast = "அவளொரு குமாரனைப்பெறுவாள் அவருக்கு இயேசுஎன்று பேரிடுவாயாக ஏனெனில் அவர்தமது ஜனங்களின் பாவங்களைநீக்கி அவர்களை இரட்சிப்பார் என்றான்"
		self.assertGreaterEqual(match.compare(TAMIL, said_all)["score"], 90)
		self.assertGreaterEqual(match.compare(TAMIL, fast)["score"], 90)
		hindi = "क्योंकि परमेश्वर ने जगत से ऐसा प्रेम रखा कि उसने अपना एकलौता पुत्र दे दिया"
		self.assertEqual(match.compare(hindi, "क्यों कि परमेश्वर ने जगत से ऐसा प्रेम रखा कि उस ने अपना इकलौता पुत्र देदिया")["score"], 100)

	def test_a_word_left_out_beside_a_long_one_is_missed(self):
		r = match.compare("He gave the understanding", "he gave understanding")
		self.assertEqual(r["said"], [True, True, False, True])
		r = match.compare("shall not perish", "shallperish")
		self.assertFalse(r["said"][1])

	def test_another_verse_and_half_a_verse_do_not_pass(self):
		other = "தேவன் தம்முடைய ஒரேபேறான குமாரனை விசுவாசிக்கிறவன் எவனோ அவன் கெட்டுப்போகாமல் நித்தியஜீவனை அடையும்படிக்கு அவரைத் தந்தருளி இவ்வளவாய் உலகத்தில் அன்புகூர்ந்தார்"
		self.assertLess(match.compare(TAMIL, other)["score"], 25)
		self.assertLess(match.compare(TAMIL, "அவள் ஒரு குமாரனைப் பெறுவாள் அவருக்கு இயேசு என்று பேரிடுவாயாக")["score"], 50)

	def test_repeats_and_restarts_never_count_against(self):
		r = match.compare(VERSE, "trust in the trust in the lord with all with all your heart and lean not on your lean not on your own understanding")
		self.assertEqual(r["score"], 100)

	def test_missed_words_said_again(self):
		r = match.compare(VERSE, "trust in the lord with all your heart and not on your own")
		r = match.with_again(r, {9: "lean", 14: "under standing", 99: "x", 0: "wrong"})
		self.assertEqual(r["score"], 100)
		r = match.compare(VERSE, "trust in the lord with all your heart and not on your own")
		self.assertEqual(match.with_again(r, {9: "jump", 14: "banana"})["matched"], 13)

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
