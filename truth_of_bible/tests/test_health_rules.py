"""App Health reports from phones (pure functions; no site or database needed)."""

import unittest
from datetime import date, datetime, timedelta

from truth_of_bible.health import rules as R

NOW, NOW_MS = datetime(2026, 12, 26, 10, 0), 1_800_000_000_000


def raw(**k):
	return {"id": "a" * 20, "install": "b" * 20, "kind": "use", "platform": "android", "at_ms": NOW_MS - 60000, "app_version": "1.4.3", **k}


def clean(**k):
	return R.clean(raw(**k), NOW, NOW_MS)


class CleanTest(unittest.TestCase):
	def test_good_report(self):
		got = clean(device={"model": "SM-A176B", "ram_mb": 5600, "imei": "350657790790789"}, start={"ok": True, "ms": 2100})
		self.assertEqual(got["at"], NOW - timedelta(minutes=1))
		self.assertEqual((got["device"]["model"], got["device"]["ram_mb"], got["start"]["ms"]), ("SM-A176B", 5600, 2100))
		self.assertNotIn("imei", got["device"])

	def test_bad_reports(self):
		for bad in (None, [], raw(id="x"), raw(install=""), raw(kind="other"), raw(platform="tv")):
			self.assertIsNone(R.clean(bad, NOW, NOW_MS))

	def test_wrong_shapes_do_not_raise(self):
		got = clean(device=[], start="x", screens={"a": 1}, features=[1, {"key": "BAD KEY"}], errors=[{"text": ""}, "x"], server_ms="abc", at_ms="x")
		self.assertEqual((got["screens"], got["features"], got["errors"], got["server_ms"], got["at"]), ([], {}, [], None, NOW))
		self.assertIsNone(got["start"]["ok"])

	def test_future_clock(self):
		self.assertEqual(clean(at_ms=NOW_MS + 10**9)["at"], NOW)

	def test_private_words_are_taken_out(self):
		text = R.scrub("Failed for jano@example.com at https://learn.truthofbible.org/api/x?user=jano&otp=1 token abc:def call +91 93613 67399")
		for private in ("jano", "otp", "abc:def", "93613"):
			self.assertNotIn(private, text)
		self.assertIn("https://learn.truthofbible.org/api/x", text)

	def test_message_only_from_the_member(self):
		self.assertEqual(clean(message="hello")["message"], "")
		self.assertEqual(clean(kind="member", message=" Listen stops ")["message"], "Listen stops")


class StatusTest(unittest.TestCase):
	def test_features_add_up_and_last_use_decides(self):
		f = lambda ok, failed: {"listen": {"name": "Listen", "ok": ok, "failed": failed, "why": "No voice" if failed else ""}}
		one = R.merge_features({}, f(0, 2), "2026-12-24 10:00:00")
		self.assertEqual(R.feature_state(one["listen"]), "Failing")
		self.assertEqual(R.phone_status(None, one), R.FEATURE)
		two = R.merge_features(one, f(3, 0), "2026-12-25 10:00:00")
		self.assertEqual((two["listen"]["ok"], two["listen"]["failed"]), (3, 2))
		self.assertEqual(R.phone_status(None, two), R.WORKING)
		self.assertEqual(R.phone_status(False, two), R.CANT_OPEN)


class ProblemTest(unittest.TestCase):
	def test_same_problem_same_key(self):
		self.assertEqual(R.fingerprint("type 'Null' at line 52"), R.fingerprint("type 'int' at line 68"))
		self.assertNotEqual(R.fingerprint("a"), R.fingerprint("b"))

	def test_failed_start_is_one_problem(self):
		r = clean(kind="start", start={"ok": False, "stopped_at": "saved_data", "tries": 2}, errors=[{"text": "type 'Null'"}, {"text": "other"}])
		got = R.problems(r)
		self.assertEqual(len(got), 1)
		self.assertEqual((got[0]["kind"], got[0]["title"]), (R.CANT_OPEN, "App doesn't open: Opening saved data"))

	def test_fixed_opens_again(self):
		self.assertTrue(R.opens_again("1.4.9", "1.4.10"))
		self.assertFalse(R.opens_again("1.4.3", "1.4.2"))
		self.assertFalse(R.opens_again("", "1.4.2"))


class AdminTest(unittest.TestCase):
	def test_usual_and_slowest(self):
		self.assertEqual(R.middle([5, 1, 3]), 3)
		self.assertEqual(R.middle(range(1, 11), 0.9), 10)
		self.assertIsNone(R.middle([None]))

	def test_steps_of_a_stopped_start(self):
		steps = {s["name"]: s for s in R.start_steps([{"key": "certificates", "ms": 90}], "saved_data", False)}
		self.assertEqual(steps["Certificates"], {"name": "Certificates", "state": "done", "ms": 90})
		self.assertEqual(steps["Opening saved data"]["state"], "stopped")
		self.assertEqual(steps["First screen"]["state"], "waiting")
		self.assertTrue(all(s["state"] == "done" for s in R.start_steps([], "", True)))

	def test_why_slow(self):
		self.assertEqual(R.slow_reason(2000, 900, 100, 300), "Phone is short of memory")
		self.assertEqual(R.slow_reason(6000, 300, 100, 300), "Phone is short of memory")
		self.assertEqual(R.slow_reason(6000, 3000, 2500, 300), "Slow internet")
		self.assertEqual(R.slow_reason(6000, 3000, 2500, 2000), "Server replied late")
		self.assertEqual(R.slow_reason(None, None, None, None), "App work")

	def test_quiet_hours(self):
		self.assertTrue(R.in_quiet(23, 22, 6))
		self.assertTrue(R.in_quiet(5, 22, 6))
		self.assertFalse(R.in_quiet(6, 22, 6))
		self.assertTrue(R.in_quiet(13, 12, 14))
		self.assertFalse(R.in_quiet(3, 0, 0))

	def test_worse_needs_enough_phones(self):
		self.assertTrue(R.is_worse(5, 50, 1, 50, 2))
		self.assertFalse(R.is_worse(2, 9, 0, 50, 2))
		self.assertFalse(R.is_worse(5, 50, 4, 50, 2))



class ReminderTest(unittest.TestCase):
	def next(self, day, sent=(), push=True, email=True):
		start = date(2026, 12, 1)
		rows = [{"day": start + timedelta(days=d), "automatic": auto, "way": way, "turn": turn} for d, auto, way, turn in sent]
		return R.next_reminder(rows, start + timedelta(days=day), push, email, 4, 14, 3)

	def test_every_day_for_two_months(self):
		sent, got = [], []
		for day in range(60):
			step = self.next(day, sent)
			if step:
				got.append((day, *step))
				sent.append((day, True, *step))
		self.assertEqual(got, [(0, "push", 1), (4, "email", 1), (14, "push", 2), (18, "email", 2), (28, "push", 3), (32, "email", 3)])

	def test_one_way_only(self):
		self.assertEqual(self.next(0, push=False), ("email", 1))
		self.assertIsNone(self.next(13, [(0, True, "email", 1)], push=False))
		self.assertEqual(self.next(14, [(0, True, "email", 1)], push=False), ("email", 2))
		self.assertEqual(self.next(14, [(0, True, "push", 1)], email=False), ("push", 2))
		self.assertIsNone(self.next(0, push=False, email=False))

	def test_waits_after_one_sent_by_hand(self):
		self.assertIsNone(self.next(3, [(0, False, "both", 0)]))
		self.assertEqual(self.next(4, [(0, False, "both", 0)]), ("push", 1))
		self.assertIsNone(self.next(5, [(0, True, "push", 1), (3, False, "email", 0)]))

	def test_a_day_the_server_was_off_only_delays(self):
		self.assertEqual(self.next(20, [(0, True, "push", 1)]), ("email", 1))
		self.assertIsNone(self.next(22, [(0, True, "push", 1), (20, True, "email", 1)]))



class ServiceTest(unittest.TestCase):
	def run_all(self, checks):
		was, out = {}, []
		for ok, ms in checks:
			was = R.service_step(was, ok, ms, 3)
			out.append(was["status"])
		return out, was

	def test_one_lost_answer_is_nothing(self):
		self.assertEqual(self.run_all([(True, 300), (False, None), (True, 300)])[0], ["Working"] * 3)

	def test_stops_and_comes_back(self):
		self.assertEqual(self.run_all([(True, 300), (False, None), (False, None), (False, None), (True, 300)])[0],
			["Working", "Working", "Stopped", "Stopped", "Working"])

	def test_slow_twice(self):
		got, was = self.run_all([(True, 900), (True, 4000), (True, 4000), (True, 900)])
		self.assertEqual(got, ["Working", "Working", "Slow", "Working"])
		self.assertEqual(was["usual_ms"], 900, "slow answers don't become the usual")
		self.assertEqual(self.run_all([(True, 50), (True, 900), (True, 900)])[0][-1], "Working", "under 2 seconds is never slow")


class PlayTest(unittest.TestCase):
	def row(self, day, value, code=None):
		return {"startTime": {"year": 2026, "month": 12, "day": day}, "metrics": [{"metric": "m", "decimalValue": {"value": value}}],
			"dimensions": [{"dimension": "versionCode", "int64Value": code}] if code else []}

	def test_newest_day_as_percent(self):
		self.assertEqual(R.play_newest([self.row(3, "0.004"), self.row(5, "0.0109"), self.row(4, "0.5")], "m"), {"": 1.09})
		self.assertEqual(R.play_newest([self.row(3, "0.004", "39"), self.row(3, "0.001", "37")], "m", "versionCode"), {"39": 0.4, "37": 0.1})
		self.assertEqual(R.play_newest([{"metrics": [{"metric": "m"}]}], "m"), {}, "hidden by Google")

	def test_issue(self):
		i = R.play_issue({"type": "APPLICATION_NOT_RESPONDING", "cause": "Input dispatching timed out", "distinctUsers": "7", "errorReportCount": "9",
			"lastAppVersion": {"versionCode": "39"}, "issueUri": "https://evil.example/x"}, {"39": "1.4.2"})
		self.assertEqual((i["freeze"], i["version"], i["members"], i["link"]), (True, "1.4.2", 7, ""))

	def test_missing_step(self):
		self.assertEqual(R.play_step(403, "SERVICE_DISABLED"), "enable")
		self.assertEqual(R.play_step(403, "The caller does not have permission"), "invite")
		self.assertEqual(R.play_step(500, ""), "other")


if __name__ == "__main__":
	unittest.main()
