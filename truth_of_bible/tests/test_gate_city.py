"""Gate, the Bible game: the city plan and its tables (no site needed)."""

import json
import pathlib
import re
import unittest

from truth_of_bible.gate import city
from truth_of_bible.gate import rules as R
from truth_of_bible.gate.defaults import NAMES, PRICES
from truth_of_bible.gate.missions import MISSIONS

DOCTYPES = pathlib.Path(__file__).parents[1] / "truth_of_bible" / "doctype"


def doctype(name: str) -> dict:
	return json.loads((DOCTYPES / name / f"{name}.json").read_text(encoding="utf-8"))


def fields(name: str) -> dict:
	return {f["fieldname"]: f for f in doctype(name)["fields"]}


class City(unittest.TestCase):
	def test_first_lines_are_good_and_fit_the_lists(self):
		for kind, name, _colour, stops in city.LINES:
			self.assertEqual(city.line_stops(kind, stops), (list(stops), []), name)
			self.assertTrue(1 < len(stops) <= city.MOST_STOPS, name)

	def test_gaps_are_closed_and_wrong_stops_named(self):
		self.assertEqual(city.line_stops("Bus", ["School", "", None, "Beach", "Beach"]), (["School", "Beach"], []))
		self.assertEqual(city.line_stops("Bus", ["School", "Jaffa Gate"]), (["School"], ["Jaffa Gate"]))
		self.assertEqual(city.line_stops("Tram", ["Beach", "Market"]), (["Market"], ["Beach"]))

	def test_rides_are_no_things_of_the_shop(self):
		self.assertEqual(set(city.RIDES) & set(R.read_prices(PRICES)[0]), set())

	def test_limits(self):
		self.assertEqual([city.within(v, 2, 12) for v in (None, 0, 5, 99)], [2, 2, 5, 12])


class Tables(unittest.TestCase):
	def test_every_value_has_a_field_with_a_default(self):
		f = fields("tob_gate_settings")
		self.assertEqual(list(f), doctype("tob_gate_settings")["field_order"])
		for k in (*city.RIDES, *city.NUMBERS, *city.LIFE):
			self.assertTrue(f[k].get("default"), k)

	def test_every_table_is_there(self):
		for f in fields("tob_gate_settings").values():
			if f["fieldtype"] == "Table":
				self.assertEqual(doctype(f["options"].lower().replace(" ", "_"))["istable"], 1)

	def test_the_lists_offer_what_the_rules_know(self):
		line = fields("tob_gate_line")
		for i in range(1, city.MOST_STOPS + 1):
			self.assertEqual(set(line[f"stop_{i}"]["options"].split("\n")) - {""}, set(city.BUS_STOPS) | set(city.TRAM_STOPS))
		self.assertEqual(tuple(fields("tob_gate_words")["moment"]["options"].split("\n")), city.MOMENTS)
		place = fields("tob_gate_place")
		for kind, where in city.PLACES:
			self.assertIn(kind, place["kind"]["options"].split("\n"))
			self.assertIn(where, place["place"]["options"].split("\n"))
		self.assertEqual({m for m, _w in city.WORDS}, set(city.MOMENTS))

	def test_the_script_knows_the_same_tram_stops(self):
		js = (DOCTYPES / "tob_gate_settings" / "tob_gate_settings.js").read_text(encoding="utf-8")
		self.assertEqual(json.loads(re.search(r"GATE_TRAM_STOPS = (\[.*?\])", js)[1]), list(city.TRAM_STOPS))

	def test_every_price_has_a_part(self):
		self.assertEqual(set(R.parts(PRICES)), set(NAMES))
		self.assertEqual(R.parts(PRICES)["villa"], "Home")


class Missions(unittest.TestCase):
	def test_names_are_there_once(self):
		self.assertEqual(len({m[1] for m in MISSIONS}), len(MISSIONS))

	def test_the_table_says_what_a_mission_is_worth(self):
		cfg = {"task_most": 300, "missions": {"ambulance": 175}}
		worth = lambda key, xp: R.worth(R.clean_earned({"key": key, "xp": xp}), cfg, 0)
		self.assertEqual(worth("task:city_ambulance", 9999), 175)
		self.assertEqual(worth("task:city_new_one", 9999), 300)


if __name__ == "__main__":
	unittest.main()
