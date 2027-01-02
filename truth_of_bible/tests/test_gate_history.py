"""Gate, the Bible game: the report Gate XP History (no site needed)."""

import json
import pathlib
import re
import unittest

from truth_of_bible.gate import history as H

REPORT = pathlib.Path(__file__).parents[1] / "truth_of_bible" / "report" / "gate_xp_history"


def move(name, user, xp=0, spent=0):
	return {"name": name, "user": user, "xp": xp, "spent": spent}


class History(unittest.TestCase):
	def test_left_goes_back_from_today_for_every_user(self):
		# a: earned 100, ride 10, earned 20, bought 50, got 50 back; b: earned 30, ride 5
		moves = [move("a5", "a", spent=-50), move("b2", "b", spent=5), move("a4", "a", spent=50), move("a3", "a", xp=20),
				 move("a2", "a", spent=10), move("b1", "b", xp=30), move("a1", "a", xp=100)]
		self.assertEqual(H.left_after(moves, {"a": 110, "b": 25}),
						 {"a5": 110, "a4": 60, "a3": 110, "a2": 90, "a1": 100, "b2": 25, "b1": 30})

	def test_never_below_zero(self):
		self.assertEqual(H.left_after([move("x", "a", spent=5)], {}), {"x": 0})

	def test_spent_and_returned_are_two_columns(self):
		row = {"name": "x", "user": "a", "creation": "c", "title": "Horse ride", "source": "gate_ride", "spent": 10}
		out = H.line(row, 90)
		self.assertEqual((out["xp_spent"], out["xp_back"], out["xp_left"], out["kind"]), (10, 0, 90, "Ride or gift"))
		out = H.line({**row, "source": "gate_back", "spent": -10}, 100)
		self.assertEqual((out["xp_spent"], out["xp_back"]), (0, 10))

	def test_kinds(self):
		self.assertEqual(H.sources("Bought"), ["gate_buy"])
		self.assertEqual(H.sources(None), list(H.KINDS))
		js = (REPORT / "gate_xp_history.js").read_text(encoding="utf-8")
		offered = json.loads(re.search(r'fieldname: "kind".*options: (\[.*?\])', js)[1])
		self.assertEqual(offered, ["", *H.KINDS.values()])
		engine = (REPORT.parents[2] / "gate" / "engine.py").read_text(encoding="utf-8")
		self.assertEqual(set(re.findall(r'"(gate_(?:ride|buy|back|rent))"', engine)), set(H.KINDS))

	def test_only_admins(self):
		report = json.loads((REPORT / "gate_xp_history.json").read_text(encoding="utf-8"))
		self.assertEqual([r["role"] for r in report["roles"]], ["System Manager"])


if __name__ == "__main__":
	unittest.main()
