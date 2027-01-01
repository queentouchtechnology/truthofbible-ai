"""Gate, the Bible game: every page of "Continue with Google" is on the address of the game (no site needed)."""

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


if __name__ == "__main__":
	unittest.main()
