import unittest
from datetime import date, datetime, timedelta
from urllib.parse import parse_qs

from truth_of_bible.share import rules as R


class TestWords(unittest.TestCase):
	def test_fill_puts_values_in_and_drops_empty_lines(self):
		t = "{title} — {reference}\n{personal}\nRead it free: {link}"
		out = R.fill(t, {"title": "Fear not", "reference": "Isaiah 41:10", "personal": "", "link": "https://x.org/app"})
		self.assertEqual(out, "Fear not — Isaiah 41:10\nRead it free: https://x.org/app")

	def test_fill_without_reference_leaves_no_dash(self):
		out = R.fill("{title} — {reference}", {"title": "A prayer", "reference": ""})
		self.assertEqual(out, "A prayer")

	def test_fill_keeps_the_link_under_a_limit(self):
		link = "https://truthofbible.org/app"
		out = R.fill("{title}\n{link}", {"title": "word " * 100, "link": link}, limit=120)
		self.assertLessEqual(len(out), 120)
		self.assertTrue(out.endswith(link))

	def test_pick_caption_falls_back_to_english_then_default(self):
		rows = [{"language": "en", "share_type": "", "template": "EN {title}"},
				{"language": "ta", "share_type": "verse", "template": "TA verse"}]
		self.assertEqual(R.pick_caption(rows, "ta", "verse"), "TA verse")
		self.assertEqual(R.pick_caption(rows, "ta", "promise"), "EN {title}")
		self.assertEqual(R.pick_caption([], "fr", "verse"), R.DEFAULT_CAPTION)

	def test_labelled_uses_the_language_line(self):
		self.assertEqual(R.labelled("Promise", "ta | வாக்குத்தத்தம்\nes | Promesa", "es"), "Promesa")
		self.assertEqual(R.labelled("Promise", "", "es"), "Promise")


class TestPlanning(unittest.TestCase):
	def test_every_n_days_up_to_the_horizon(self):
		d = R.next_dates(date(2026, 12, 21), 2, date(2026, 12, 27))
		self.assertEqual(d, [date(2026, 12, 21), date(2026, 12, 23), date(2026, 12, 25), date(2026, 12, 27)])

	def test_number_of_posts_and_last_day_stop_planning(self):
		self.assertEqual(len(R.next_dates(date(2026, 12, 21), 1, date(2026, 12, 31), until="count", left=3)), 3)
		d = R.next_dates(date(2026, 12, 21), 1, date(2026, 12, 31), until="date", until_date=date(2026, 12, 22))
		self.assertEqual(d, [date(2026, 12, 21), date(2026, 12, 22)])

	def test_types_take_turns(self):
		self.assertEqual([R.type_for(n, ["verse", "promise"]) for n in range(3)], ["verse", "promise", "verse"])

	def test_ask_is_the_evening_before(self):
		self.assertEqual(R.ask_moment(date(2026, 12, 21), timedelta(hours=19)), datetime(2026, 12, 20, 19, 0))
		self.assertEqual(R.local_moment(date(2026, 12, 21), "07:30:00"), datetime(2026, 12, 21, 7, 30))

	def test_frequency_choices(self):
		self.assertEqual(R.int_choices("1, 2,7"), [1, 2, 7])
		self.assertEqual(R.int_choices("", (1, 2, 7)), [1, 2, 7])


class TestResults(unittest.TestCase):
	def test_streak_counts_days_in_a_row(self):
		t = date(2026, 12, 20)
		self.assertEqual(R.streak({t, t - timedelta(days=1), t - timedelta(days=2)}, t), 3)
		self.assertEqual(R.streak({t - timedelta(days=1)}, t), 1)  # today's share not made yet
		self.assertEqual(R.streak({t - timedelta(days=3)}, t), 0)

	def test_outcome(self):
		self.assertIsNone(R.outcome([{"success": True}], 2))
		self.assertEqual(R.outcome([{"success": True}, {"success": False}], 2), "Partly posted")
		self.assertEqual(R.outcome([{"success": False}], 1), "Failed")

	def test_sign_in_errors(self):
		self.assertTrue(R.needs_sign_in({"message": "Access token has expired"}))
		self.assertFalse(R.needs_sign_in("Caption too long"))

	def test_server_font_only_for_latin(self):
		self.assertTrue(R.latin_only("“Fear thou not; for I am with thee” — Isaiah 41:10"))
		self.assertFalse(R.latin_only("பயப்படாதே"))


class TestFillDash(unittest.TestCase):
	def test_empty_title_drops_leading_dash(self):
		self.assertEqual(R.fill("{title} — {reference}\n{link}", {"title": "", "reference": "Psalms 121:8", "link": "L"}),
						 "Psalms 121:8\nL")


class TestConnectLink(unittest.TestCase):
	URL = "https://www.instagram.com/oauth/authorize?a=1&state=x%20y#z"

	def test_start_page_carries_the_whole_address(self):
		link = R.connect_link(self.URL, "https://queentouchtech.in/connected/")
		page, _, rest = link.partition("#")
		self.assertEqual(page, "https://queentouchtech.in/connected/")
		self.assertEqual(parse_qs(rest), {"for": ["tob"], "go": [self.URL]})

	def test_without_a_page_goes_straight_to_the_sign_in(self):
		for page in (None, "", "  ", "http://x.org/", "x"):
			self.assertEqual(R.connect_link(self.URL, page), self.URL)


class TestAppPassword(unittest.TestCase):
	def test_handle(self):
		for v in ("grace", "@Grace.bsky.social ", "https://bsky.app/profile/grace.bsky.social?x=1", "\u202agrace.bsky.social\u202c"):
			self.assertEqual(R.clean_handle(v), "grace.bsky.social")
		self.assertEqual(R.clean_handle("my-church.org"), "my-church.org")
		for v in ("", None, "a b@c", "grace@mail.com", "-x.org", "x..org"):
			self.assertEqual(R.clean_handle(v), "", v)

	def test_only_app_passwords_pass(self):
		self.assertEqual(R.clean_app_password(" abcd-ef12-ijkl-mnop\n"), "abcd-ef12-ijkl-mnop")
		for v in ("", None, "MyMainPassword1!", "abcd-efgh-ijkl", "abcd-efgh-ijkl-mnop-qrst"):
			self.assertEqual(R.clean_app_password(v), "", v)

	def test_problem(self):
		self.assertEqual(R.sign_in_problem("Invalid identifier or password"), "rejected")
		self.assertEqual(R.sign_in_problem("External Id already exists for account spc_1|No valid accounts found"), "taken")
		self.assertEqual(R.sign_in_problem(""), "service")

	def test_offered_only_to_apps_with_the_screen(self):
		p = [{"key": "x", "connection_type": "oauth2"}, {"key": "bluesky", "connection_type": R.APP_PASSWORD}]
		self.assertEqual([x["key"] for x in R.offered_platforms(p)], ["x"])
		self.assertEqual([x["key"] for x in R.offered_platforms(p, "app_password")], ["x", "bluesky"])


class TestShareQuizzes(unittest.TestCase):
	def test_guess_language(self):
		self.assertEqual(R.guess_language("ஆதியாகமம் 1-5"), "ta")
		self.assertEqual(R.guess_language("Psalm 1-20 Tamil Quiz"), "ta")
		self.assertEqual(R.guess_language("Miracles of jesus"), "en")
		self.assertEqual(R.guess_language(""), "en")

	def test_quizzes_for_language_then_english(self):
		rows = [{"name": "a", "tob_language": "en"}, {"name": "b", "tob_language": "ta"},
				{"name": "c", "tob_language": "ta", "tob_share_off": 1}, {"name": "d", "tob_language": None}]
		self.assertEqual([r["name"] for r in R.quizzes_for(rows, "ta")], ["b"])
		self.assertEqual([r["name"] for r in R.quizzes_for(rows, "en")], ["a", "d"])
		self.assertEqual([r["name"] for r in R.quizzes_for(rows, "hi")], ["a", "d"])

	def test_content_types(self):
		self.assertEqual(R.content_types("Prayer, Salvation Prayer"), ["Prayer", "Salvation Prayer"])
		self.assertEqual(R.content_types("Promise"), ["Promise"])
		self.assertEqual(R.content_types(""), [""])
