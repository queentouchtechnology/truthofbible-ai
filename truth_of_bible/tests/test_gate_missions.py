"""The missions of Gate in TOB XP Mission (no site needed)."""

import json
import pathlib
import re
import unittest

from truth_of_bible.gate import missions as M
from truth_of_bible.gate import rules as R

APP = pathlib.Path(__file__).parents[1]


class Missions(unittest.TestCase):
	def test_the_daily_missions_of_the_app_never_read_a_gate_row(self):
		code = (APP / "xp" / "engine.py").read_text(encoding="utf-8")
		self.assertIn('DAILY = {"activity": ["not like", "gate:%"]}', code)
		for call in re.findall(r'frappe\.(?:get_all|db\.count)\(\s*"TOB XP Mission"[^\n]*', code):
			self.assertIn("DAILY", call)

	def test_verses(self):
		for good in ("Matthew 25:35", "1 John 3:18", "Luke 5:4-6", "Song of Songs 2:4", "psalm 23:1"):
			self.assertTrue(R.good_verse(good), good)
		for bad in ("", None, "Matthew", "Matthew 25", "Matthaeus 25:35", "Luke 5:6-4", "4 John 1:1", "Luke 5:4, 6", "Luke 5:4 - 6:1"):
			self.assertFalse(R.good_verse(bad), bad)

	def test_every_row_fits_the_doctype(self):
		f = json.loads((APP / "truth_of_bible" / "doctype" / "tob_xp_mission" / "tob_xp_mission.json").read_text(encoding="utf-8"))
		kinds = next(x for x in f["fields"] if x["fieldname"] == "kind")["options"].split("\n")
		rows = list(M.rows())
		self.assertEqual(len({r[1] for r in rows}), len(rows))
		self.assertEqual(len(rows), 80 + 92 + 2)
		for kind, name, title, xp, verse in rows:
			self.assertIn(kind, kinds)
			self.assertTrue(title and xp > 0, name)
			self.assertTrue(not verse or R.good_verse(verse), name)
		self.assertTrue(all(r[4] for r in rows if r[0] in ("Gate: City", "Gate: Lesson")))

	def test_what_a_mission_is_worth(self):
		rows = [{"activity": "gate:" + n, "xp": xp, "verse": v, "enabled": e} for n, xp, v, e in (
			("ambulance", 175, "Luke 10:34", 1), ("event_goliath", 400, None, 1), ("patient", 45, "", 1), ("room", 55, "", 1), ("taxi", None, "", 0))]
		sent = R.missions(rows)
		self.assertEqual(sent["missions_closed"], ["taxi"])
		self.assertEqual(sent["mission_verses"], {"ambulance": "Luke 10:34"})
		cfg = {"task_most": 300, "story_xp": 100, **sent}
		worth = lambda key, xp=9999: R.worth(R.clean_earned({"key": key, "xp": xp}), cfg, 0)
		self.assertEqual([worth("task:" + k) for k in ("city_ambulance", "event_goliath", "event_new", "patient_3", "room_sad_alone", "city_new", "verse")],
						 [175, 400, 100, 45, 55, 300, 300])
		self.assertEqual(worth("task:patient", 40), 40)                          # no number behind it: no row


if __name__ == "__main__":
	unittest.main()
