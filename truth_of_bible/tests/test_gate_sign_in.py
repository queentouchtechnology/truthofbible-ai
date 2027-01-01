"""Gate, the Bible game: "Continue with Google" inside the game, and in the browser with every page on the address of the
game (no site needed)."""

import importlib
import sys
import types
import unittest
import urllib.parse
from unittest import mock

LEARN, GATE = "https://learn.example.org", "https://gate.example.org"


class SignInPages(unittest.TestCase):
	def setUp(self):
		self.conf = {"google_clientid": "cid", "google_clientsecret": "sec", "gate_web_url": GATE + "/"}
		self.cache, self.pages = {}, []
		same = lambda *a, **k: (lambda f: f)
		f = types.ModuleType("frappe")
		f._, f.whitelist, f.PermissionError = (lambda t: t), same, PermissionError
		f.get_site_config = lambda: self.conf
		f.cache = lambda: types.SimpleNamespace(
			get_value=lambda k, expires=False: self.cache.get(k),
			set_value=lambda k, v, expires_in_sec=0: self.cache.__setitem__(k, v),
			delete_value=lambda k: self.cache.pop(k, None))
		f.local = types.SimpleNamespace(response={})
		f.db = types.SimpleNamespace(commit=lambda: None, rollback=lambda: None, get_value=lambda *a: 1)
		f.get_traceback = lambda: ""
		f.respond_as_web_page = lambda title, words, **k: self.pages.append((title, k.get("primary_action")))
		limiter, utils = types.ModuleType("frappe.rate_limiter"), types.ModuleType("frappe.utils")
		limiter.rate_limit = same
		utils.cint, utils.escape_html, utils.get_url = int, str, (lambda path: LEARN + path)
		self.requests = types.ModuleType("requests")
		answer = mock.Mock(json=lambda: {"access_token": "a"})
		self.requests.post, self.requests.get = mock.Mock(return_value=answer), mock.Mock(return_value=answer)
		errors, engine = types.ModuleType("truth_of_bible.errors"), types.ModuleType("truth_of_bible.gate.engine")
		errors.log_error = mock.Mock()
		auth, app_auth = types.ModuleType("truth_of_bible.api.auth"), types.ModuleType("truth_of_bible.api.app_auth")
		auth.member_from_google = lambda profile: ("a@example.org", None)
		app_auth.signed_in_payload = lambda user: {"user_id": user, "full_name": "A", "auth": "key"}
		fakes = {"frappe": f, "frappe.rate_limiter": limiter, "frappe.utils": utils, "requests": self.requests,
				 "truth_of_bible.errors": errors, "truth_of_bible.gate.engine": engine,
				 "truth_of_bible.api.auth": auth, "truth_of_bible.api.app_auth": app_auth}
		import truth_of_bible
		import truth_of_bible.gate

		for patch in (mock.patch.dict(sys.modules, fakes),
					  mock.patch.object(truth_of_bible, "errors", errors, create=True),
					  mock.patch.object(truth_of_bible.gate, "engine", engine, create=True)):
			patch.start()
			self.addCleanup(patch.stop)
		sys.modules.pop("truth_of_bible.api.gate", None)
		self.frappe, self.gate = f, importlib.import_module("truth_of_bible.api.gate")

	def walk(self, host):
		"""The whole way through, as the game and the browser go it."""
		query = lambda url: {k: v[0] for k, v in urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).items()}
		at = host + "/api/method/truth_of_bible.api.gate."
		begun = self.gate.sign_in_start()
		self.assertTrue(begun["url"].startswith(at + "sign_in?t="), begun["url"])
		self.gate.sign_in(**query(begun["url"]))
		google = query(self.frappe.local.response["location"])
		self.assertEqual(google["redirect_uri"], at + "sign_in_done")
		self.gate.sign_in_done(code="c", state=google["state"])
		self.assertEqual(self.requests.post.call_args.kwargs["data"]["redirect_uri"], google["redirect_uri"])
		title, yes = self.pages[-1]
		self.assertEqual(title, "Is this your game?")
		self.assertTrue(yes.startswith(at + "sign_in_yes?y="), yes)
		self.assertEqual(self.gate.sign_in_check(begun["code"]), {"status": "waiting"})
		self.gate.sign_in_yes(**query(yes))
		self.assertEqual(self.gate.sign_in_check(begun["code"])["status"], "ready")

	def test_all_pages_are_on_the_address_of_the_game(self):
		self.walk(GATE)

	def test_without_the_setting_they_are_on_the_site(self):
		del self.conf["gate_web_url"]
		self.walk(LEARN)

	def app(self, profile=None, wrong=None):
		"""sign_in_app, with what Google's library says about the token."""
		names = ("google", "google.auth", "google.auth.exceptions", "google.auth.transport",
				 "google.auth.transport.requests", "google.oauth2")
		fakes = {n: types.ModuleType(n) for n in names}
		fakes["google.auth.exceptions"].GoogleAuthError = type("GoogleAuthError", (Exception,), {})
		fakes["google.auth.transport.requests"].Request = mock.Mock
		self.verify = mock.Mock(return_value=profile, side_effect=wrong)
		fakes["google.oauth2"].id_token = types.SimpleNamespace(verify_oauth2_token=self.verify)
		with mock.patch.dict(sys.modules, fakes):
			return self.gate.sign_in_app("token")

	def test_the_list_of_accounts_signs_in(self):
		a = self.app({"email": "a@example.org", "email_verified": True})
		self.assertEqual(a, {"status": "ready", "user": "a@example.org", "name": "A", "auth": "key"})
		self.assertEqual(self.verify.call_args.args[2], "cid")        # only tokens made for our own client

	def test_a_wrong_token_gets_no_key(self):
		self.assertEqual(self.app(wrong=ValueError("Token has wrong audience")), {"status": "browser"})
		self.assertEqual(self.gate.sign_in_app(""), {"status": "browser"})

	def test_accounts_that_cannot_be_used(self):
		self.assertEqual(self.app({"email": "a@example.org", "email_verified": False}), {"status": "refused"})
		self.assertEqual(self.app({"email": "a@example.org"}), {"status": "refused"})
		self.frappe.db.get_value = lambda *a: 0
		self.assertEqual(self.app({"email": "a@example.org", "email_verified": True}), {"status": "refused"})

	def test_without_a_client_id_it_is_off(self):
		del self.conf["google_clientid"]
		self.assertEqual(self.app({"email": "a@example.org", "email_verified": True}), {"status": "off"})
		self.verify.assert_not_called()


if __name__ == "__main__":
	unittest.main()
