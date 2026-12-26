import unittest

import watch as W

OK, BAD = {"X": ""}, {"X": "it can't be reached"}


class WatchTest(unittest.TestCase):
	def rounds(self, answers, state=None, every=60):
		state, out = state if state is not None else {}, []
		for i, a in enumerate(answers):
			out.append(len(W.step(state, a, 1000 + i * every)))
		return out, state

	def test_two_lost_answers_say_nothing(self):
		self.assertEqual(self.rounds([OK, BAD, BAD, OK, BAD, OK])[0], [0] * 6)

	def test_told_once_and_again_when_back(self):
		got, state = self.rounds([BAD] * 10 + [OK, OK])
		self.assertEqual(got, [0, 0, 1] + [0] * 7 + [1, 0])
		self.assertEqual(state["outages"], 1)

	def test_reminds_after_six_hours(self):
		self.assertEqual(sum(self.rounds([BAD] * 12, every=3600)[0]), 2)

	def test_how_long(self):
		state = {}
		for i in range(5):
			W.step(state, BAD, 1000 + i * 60)
		self.assertIn("down for 14 minutes", W.step(state, OK, 1000 + 14 * 60)[0])

	def test_certificate_and_sign_of_life(self):
		state = {}
		self.assertEqual(len(W.once_a_day(state, {"X": 5, "Y": 60, "Z": None}, 10**9)), 2)
		self.assertEqual(W.once_a_day(state, {"X": 60}, 10**9 + 86400), [])
		self.assertEqual(len(W.once_a_day(state, {}, 10**9 + 7 * 86400)), 1)


if __name__ == "__main__":
	unittest.main()
