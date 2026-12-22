import unittest

from truth_of_bible.explore.rules import pick_for_you

TOOLS = [
	{"key": "plans", "tab": "Daily", "order": 10, "starter": True, "kinds": [], "cats": ["Reading plans"]},
	{"key": "ai", "tab": "Daily", "order": 20, "starter": True, "kinds": ["ai"], "cats": []},
	{"key": "songs", "tab": "Daily", "order": 30, "starter": False, "kinds": ["listen"], "cats": []},
	{"key": "memory", "tab": "Discover", "order": 10, "starter": True, "kinds": ["memory"], "cats": []},
	{"key": "games", "tab": "Discover", "order": 20, "starter": False, "kinds": [], "cats": ["Games"]},
]
CFG = {"count": 4, "try_count": 2, "min_uses": 5, "weight_taps": 3, "weight_activity": 2, "weight_xp": 1}


class PickTest(unittest.TestCase):
	def test_new_member_gets_starters(self):
		self.assertEqual([x["key"] for x in pick_for_you(TOOLS, {"ai": 1}, {}, {}, CFG)], ["plans", "ai", "memory"])

	def test_most_used_first_then_try(self):
		got = pick_for_you(TOOLS, {"songs": 4}, {"ai": 3}, {"Games": 1}, CFG)
		self.assertEqual([x["key"] for x in got], ["songs", "ai", "plans", "memory"])
		self.assertEqual([x["try"] for x in got], [False, False, True, True])

	def test_more_used_than_room(self):
		got = pick_for_you(TOOLS, {"songs": 4, "plans": 3}, {"ai": 3, "memory": 2}, {"Games": 5}, CFG)
		self.assertEqual([x["key"] for x in got], ["songs", "plans", "ai", "games"])
		self.assertFalse(any(x["try"] for x in got))

	def test_no_try(self):
		got = pick_for_you(TOOLS, {"songs": 9}, {}, {}, {**CFG, "try_count": 0})
		self.assertEqual(got[0], {"key": "songs", "try": False})
		self.assertFalse(any(x["try"] for x in got))


if __name__ == "__main__":
	unittest.main()
