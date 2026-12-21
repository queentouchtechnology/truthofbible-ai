import unittest
from datetime import date

from truth_of_bible.social import insights_rules as R

NAMES = {
	("Event", "verse_opened"): {"shown": "Verse opened", "icon": "book", "hidden": 0},
	("Event", "screen_view"): {"shown": "", "icon": "", "hidden": 1},
	("Page", "/app-features"): {"shown": "App features", "icon": "phone", "hidden": 0},
}
TODAY = date(2026, 12, 21)


class TestPeriod(unittest.TestCase):
	def test_days_and_the_period_before(self):
		self.assertEqual(R.period(TODAY, 7), (date(2026, 12, 15), TODAY, date(2026, 12, 8), date(2026, 12, 14)))

	def test_own_dates_in_any_order_never_past_today(self):
		got = R.period(TODAY, 28, "2026-12-30", "2026-12-20")
		self.assertEqual(got, (date(2026, 12, 20), TODAY, date(2026, 12, 18), date(2026, 12, 19)))

	def test_never_more_than_a_year(self):
		a, b, *_ = R.period(TODAY, None, "2020-01-01", "2026-12-21")
		self.assertEqual((b - a).days + 1, R.MAX_DAYS)

	def test_dates_all_after_today_become_today(self):
		self.assertEqual(R.period(TODAY, None, "2027-01-01", "2027-01-05")[:2], (TODAY, TODAY))

	def test_a_bad_date_is_a_value_error(self):
		with self.assertRaises(ValueError):
			R.period(TODAY, None, "soon", "later")


class TestNumbers(unittest.TestCase):
	def test_measures(self):
		got = R.measures("web", [100, 40, 90, 15000, 0.4, 100, 300])
		self.assertEqual(got, {"people": 100, "real": 40, "fresh": 90, "views": 300, "time": 2.5, "stay": 40})

	def test_measures_of_nothing(self):
		self.assertEqual(R.measures("app", [])["people"], 0)

	def test_quiet_days_are_zero(self):
		got = R.daily([(["20261220"], [5.0])], date(2026, 12, 19), TODAY)
		self.assertEqual([d["value"] for d in got], [0, 5, 0])

	def test_heat_is_monday_first_and_averaged(self):
		# Google says 0 for Sunday. There are two of each day in this period.
		got = R.heat([(["0", "9"], [10.0]), (["1", "0"], [4.0])], date(2026, 12, 7), date(2026, 12, 20))
		self.assertEqual(got[6][4], 5.0)
		self.assertEqual(got[0][0], 2.0)

	def test_parts_fold_the_small_ones(self):
		got = R.parts([([str(i)], [float(v)]) for i, v in enumerate([50, 20, 10, 10, 10])])
		self.assertEqual([p["label"] for p in got], ["0", "1", "2", "Other"])
		self.assertEqual(sum(p["value"] for p in got), 100)

	def test_change(self):
		self.assertEqual(R.change(118, 100), 18)
		self.assertIsNone(R.change(5, 0))


class TestNames(unittest.TestCase):
	def test_events(self):
		self.assertEqual(R.event_name("verse_opened", NAMES), ("Verse opened", "book", False))
		self.assertTrue(R.event_name("screen_view", NAMES)[2])
		self.assertEqual(R.event_name("bible_place_viewed", {})[0], "Bible place viewed")

	def test_pages(self):
		bibles = {"kanirv": "Kannada", "tamil": "Tamil"}
		for path, want in (
			("/bible/kanirv/acts/7/", "Acts 7 · Kannada Bible"),
			("/bible/tamil/", "Tamil Bible"),
			("/", "Home page"),
			("/bible/kanirv/song-of-solomon/1/", "Song of Solomon 1 · Kannada Bible"),
			("/bible/tamil/1-samuel/2/", "1 Samuel 2 · Tamil Bible"),
			("/app-features/?x=1", "App features"),
			("/joy-of-the-lord/", "Joy of the lord"),
		):
			self.assertEqual(R.page_name(path, NAMES, bibles)[0], want)

	def test_cells_cannot_be_formulas(self):
		self.assertEqual(R.safe_cell("=HYPERLINK(1)"), "'=HYPERLINK(1)")
		self.assertEqual(R.safe_cell("/bible/"), "/bible/")
		self.assertEqual(R.safe_cell(-4), -4)


class TestAsk(unittest.TestCase):
	def test_country_filter_keeps_the_platform(self):
		b = R.body("web", (date(2026, 12, 1), date(2026, 12, 2)), where=("countryId", "KE"))
		self.assertEqual(len(b["dimensionFilter"]["andGroup"]["expressions"]), 2)
