"""App Health reports from phones (pure functions; no site or database needed)."""

import unittest
from datetime import datetime, timedelta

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


if __name__ == "__main__":
	unittest.main()
