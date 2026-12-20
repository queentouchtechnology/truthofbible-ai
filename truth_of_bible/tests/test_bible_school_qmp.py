"""Bible School through Quiz Master Plus: rules, and the server calls against a fake Frappe and a fake Quiz Master
Plus (no site needed).

    python -m unittest truth_of_bible.tests.test_bible_school_qmp
"""

import hashlib
import hmac
import json
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

# ---------------------------------------------------------------- a small fake Frappe

_NOW = [datetime(2026, 12, 18, 10, 0, 0)]


class _Throw(Exception):
	def __init__(self, msg, exc=None, title=None):
		super().__init__(msg)
		self.title = title


class _Doc(dict):
	"""A document: fields as attributes; Password fields kept apart (as Frappe's __Auth)."""

	store = {}
	auth = {}
	PASSWORDS = {"access_token", "refresh_token", "client_secret", "webhook_secret"}
	_n = [0]

	def __getattr__(self, k):
		return self.get(k)

	def __setattr__(self, k, v):
		self[k] = v

	def update(self, d=None, **kw):
		for k, v in dict(d or {}, **kw).items():
			self[k] = v

	def get_password(self, field, raise_exception=True):
		return _Doc.auth.get((self["doctype"], self.get("name"), field))

	def save(self, ignore_permissions=False):
		if not self.get("name"):
			_Doc._n[0] += 1
			self["name"] = f"L{_Doc._n[0]}"
		for f in _Doc.PASSWORDS:
			v = self.get(f)
			if v and not set(str(v)) == {"*"}:
				_Doc.auth[(self["doctype"], self["name"], f)] = v
				self[f] = "*" * len(v)
		_Doc.store[(self["doctype"], self["name"])] = self
		return self

	insert = save

	def db_set(self, d, v=None):
		self.update(d if isinstance(d, dict) else {d: v})


def _match(doc, filters):
	return all(doc.get(k) == v for k, v in (filters or {}).items())


def _find(doctype, filters):
	for (dt, _n), d in _Doc.store.items():
		if dt == doctype and (_match(d, filters) if isinstance(filters, dict) else d["name"] == filters):
			return d
	return None


frappe = types.ModuleType("frappe")
frappe.whitelist = lambda *a, **k: (lambda f: f)
frappe._ = lambda s: s
frappe.PermissionError = PermissionError


def _throw(msg, exc=None, title=None):
	raise _Throw(msg, exc, title)


frappe.throw = _throw
frappe.session = types.SimpleNamespace(user="Guest")
frappe.local = types.SimpleNamespace(response=types.SimpleNamespace(http_status_code=200))
frappe.request = None
frappe.headers = {}
frappe.get_request_header = lambda k: frappe.headers.get(k)
frappe.errors = []
frappe.log_error = lambda **k: frappe.errors.append(k)
frappe.db = types.SimpleNamespace(
	get_value=lambda dt, f, field="name": (_find(dt, f) or {}).get(field) if _find(dt, f) else None,
	exists=lambda dt, f: bool(_find(dt, f)),
)
frappe.get_doc = lambda dt, name=None: (_Doc(dt) if isinstance(dt, dict) else _find(dt, name))
frappe.new_doc = lambda dt: _Doc(doctype=dt)
frappe.get_cached_doc = lambda dt: _find(dt, {}) or _Doc(doctype=dt, name=dt)
frappe.get_all = lambda dt, filters=None, fields=None: [{"points": p} for (_u, c, _r), p in zip(awarded, [3] * len(awarded))]
sys.modules["frappe"] = frappe
rl = types.ModuleType("frappe.rate_limiter")
rl.rate_limit = lambda **k: (lambda f: f)
sys.modules["frappe.rate_limiter"] = rl
fu = types.ModuleType("frappe.utils")
fu.get_datetime = lambda v: v if isinstance(v, datetime) else datetime.fromisoformat(str(v))
fu.now_datetime = lambda: _NOW[0]
sys.modules["frappe.utils"] = fu
frappe.utils = fu
fp = types.ModuleType("frappe.utils.password")
fp.delete_all_passwords_for = lambda dt, name: [_Doc.auth.pop(k) for k in list(_Doc.auth) if k[:2] == (dt, name)]
sys.modules["frappe.utils.password"] = fp
awarded = []
eng = types.ModuleType("truth_of_bible.rewards.engine")
eng._award_rule = lambda user, code, ref=None: awarded.append((user, code, ref)) or {"bible_school_quiz": 3}.get(code, 1)
sys.modules["truth_of_bible.rewards.engine"] = eng
xp_granted = []
xp_eng = types.ModuleType("truth_of_bible.xp.engine")
xp_eng.record = lambda user, activity, **kw: xp_granted.append((user, activity, kw.get("once_key"))) or 10
sys.modules["truth_of_bible.xp.engine"] = xp_eng
sys.modules.setdefault("requests", types.ModuleType("requests"))
if not hasattr(sys.modules["requests"], "RequestException"):
	sys.modules["requests"].RequestException = OSError
	sys.modules["requests"].Response = object

from truth_of_bible.bible_school import api, rules  # noqa: E402

# ---------------------------------------------------------------- a fake Quiz Master Plus


class _R:
	def __init__(self, status, body):
		self.status_code, self._body = status, body

	def json(self):
		return self._body


def _err(status, title, message):
	return _R(status, {"_server_messages": json.dumps([json.dumps({"message": message, "title": title})])})


class _Qmp:
	def __init__(self):
		self.calls = []
		self.answers = {}

	def post(self, url, data=None, headers=None, timeout=None):
		self.calls.append(("POST", url.rsplit(".", 1)[-1] if "partner" in url else "token", data, headers))
		key = "token:" + data.get("grant_type") if url.endswith("get_token") else url.rsplit(".", 1)[-1]
		return self.answers[key]

	def get(self, url, params=None, headers=None, timeout=None):
		self.calls.append(("GET", url.rsplit(".", 1)[-1], params, headers))
		return self.answers[url.rsplit(".", 1)[-1]]


STATUS = {"connected": True, "student": {"id": "stu-1", "partner_user_id": None}, "scopes": rules.SCOPES,
		  "institution": {"name": "TOB Bible School", "class_word": "Batch"}}
SUMMARY = {"member": True, "institution": {"name": "TOB Bible School"}, "progress": 40, "classes": []}


class RulesTest(unittest.TestCase):
	def test_signature(self):
		now = datetime(2026, 12, 18, 10, tzinfo=timezone.utc)
		t = int(now.timestamp())
		body = '{"id":"D1"}'
		v1 = hmac.new(b"whsec", f"{t}.{body}".encode(), hashlib.sha256).hexdigest()
		self.assertTrue(rules.verify_signature("whsec", f"t={t},v1={v1}", body, now))
		self.assertFalse(rules.verify_signature("whsec", f"t={t},v1={v1}", body + " ", now))
		self.assertFalse(rules.verify_signature("other", f"t={t},v1={v1}", body, now))
		self.assertFalse(rules.verify_signature("whsec", f"t={t},v1={v1}", body, now + timedelta(minutes=6)))
		self.assertFalse(rules.verify_signature("", f"t={t},v1={v1}", body, now))
		self.assertFalse(rules.verify_signature("whsec", None, body, now))

	def test_refresh_outcomes_and_rewards(self):
		now = datetime(2026, 12, 18, 10)
		self.assertTrue(rules.needs_refresh(None, now))
		self.assertTrue(rules.needs_refresh(now + timedelta(minutes=1), now))
		self.assertFalse(rules.needs_refresh(now + timedelta(minutes=30), now))
		self.assertEqual(rules.expiry(now, "3600"), now + timedelta(hours=1))
		self.assertEqual(rules.expiry(now, None), now + timedelta(hours=1))
		self.assertEqual([rules.outcome(401, None), rules.outcome(403, "NOT_A_STUDENT"),
						  rules.outcome(403, "PARTNER_SUSPENDED"), rules.outcome(0, None)],
						 ["ended", "ended", "paused", "retry"])
		self.assertEqual(rules.reward_for("quiz.submitted", {}), ("bible_school_quiz", None))
		self.assertEqual(rules.reward_for("certificate.issued", {"certificate": "C1"}),
						 ("bible_school_certificate", "C1"))
		self.assertIsNone(rules.reward_for("certificate.issued", {}))
		self.assertIsNone(rules.reward_for("link.revoked", {}))
		self.assertEqual(rules.error_code(json.loads(json.dumps(_err(403, "NOT_CONNECTED", "<b>No.</b>")._body))),
						 ("NOT_CONNECTED", "No."))
		self.assertTrue(rules.same_redirect("truthofbible://qmp-connect/", "truthofbible://qmp-connect"))


class ServerCallsTest(unittest.TestCase):
	def setUp(self):
		_Doc.store.clear()
		_Doc.auth.clear()
		awarded.clear()
		frappe.errors.clear()
		_NOW[0] = datetime(2026, 12, 18, 10, 0, 0)
		s = _Doc(doctype="TOB QMP Settings", name="TOB QMP Settings", enabled=1, host="https://qmp.test/",
				 client_id="cid", client_secret="sec", webhook_secret="whsec", redirect_uri="truthofbible://qmp-connect")
		s.save()
		self.qmp = _Qmp()
		self.qmp.answers.update({
			"token:authorization_code": _R(200, {"access_token": "A1", "refresh_token": "R1", "expires_in": 3600,
												 "scope": rules.SCOPES, "token_type": "Bearer"}),
			"token:refresh_token": _R(200, {"access_token": "A2", "refresh_token": "R2", "expires_in": 3600}),
			"status": _R(200, {"message": STATUS}),
			"summary": _R(200, {"message": SUMMARY}),
			"disconnect": _R(200, {"message": {"status": "Revoked"}}),
			"join_course": _R(200, {"message": {"status": "joined", "course": "C1", "title": "Genesis"}}),
		})
		self.patch = mock.patch.object(api, "requests", self.qmp)
		self.patch.start()
		self.patch_exc = mock.patch.object(api.requests, "RequestException", OSError, create=True)
		self.patch_exc.start()
		frappe.session.user = "priya@example.org"

	def tearDown(self):
		self.patch_exc.stop()
		self.patch.stop()

	def _connect(self):
		return api.connect(code="C1", code_verifier="V1", redirect_uri="truthofbible://qmp-connect")

	def test_config_is_for_guests_and_hides_the_client_when_off(self):
		frappe.session.user = "Guest"
		c = api.config()
		self.assertEqual((c["enabled"], c["host"], c["client_id"]), (True, "https://qmp.test", "cid"))
		_find("TOB QMP Settings", {}).enabled = 0
		self.assertEqual((api.config()["enabled"], api.config()["client_id"]), (False, None))

	def test_connect_swaps_the_code_with_the_secret_and_keeps_tokens_encrypted(self):
		out = self._connect()
		token_call = self.qmp.calls[0]
		self.assertEqual(token_call[2]["grant_type"], "authorization_code")
		self.assertEqual((token_call[2]["client_secret"], token_call[2]["code_verifier"]), ("sec", "V1"))
		self.assertEqual(self.qmp.calls[1][3]["Authorization"], "Bearer A1")
		link = _find("TOB QMP Link", {"user": "priya@example.org"})
		self.assertEqual((link.status, link.student_id, link.institution), ("Active", "stu-1", "TOB Bible School"))
		self.assertEqual(link.access_token, "**")
		self.assertEqual(link.get_password("refresh_token"), "R1")
		self.assertEqual((out["connected"], out["summary"]["progress"]), (True, 40))

	def test_connect_refuses_another_return_address_and_guests(self):
		with self.assertRaises(_Throw) as e:
			api.connect(code="C1", code_verifier="V1", redirect_uri="evil://x")
		self.assertEqual(e.exception.title, "BAD_REDIRECT")
		frappe.session.user = "Guest"
		with self.assertRaises(_Throw):
			self._connect()
		self.assertEqual(self.qmp.calls, [])

	def test_my_school_refreshes_an_old_token(self):
		self._connect()
		_NOW[0] += timedelta(minutes=59)
		self.qmp.calls.clear()
		out = api.my_school()
		self.assertEqual(self.qmp.calls[0][2]["grant_type"], "refresh_token")
		self.assertEqual(self.qmp.calls[0][2]["refresh_token"], "R1")
		self.assertEqual(self.qmp.calls[1][3]["Authorization"], "Bearer A2")
		self.assertTrue(out["connected"])
		self.assertEqual(_find("TOB QMP Link", {}).get_password("refresh_token"), "R2")

	def test_ended_paused_and_offline(self):
		self._connect()
		self.qmp.answers["status"] = _R(503, None)
		out = api.my_school()
		self.assertEqual((out["connected"], out["offline"], out["summary"]["progress"]), (True, True, 40))
		self.qmp.answers["status"] = _err(403, "PARTNER_SUSPENDED", "This partner is suspended.")
		self.assertTrue(api.my_school()["paused"])
		self.qmp.answers["status"] = _err(403, "NOT_A_STUDENT", "Not a student account any more.")
		self.assertEqual(api.my_school(), {"connected": False, "ended": True})
		link = _find("TOB QMP Link", {})
		self.assertEqual((link.status, link.ended_reason), ("Ended", "NOT_A_STUDENT"))
		self.assertIsNone(link.get_password("access_token"))
		self.assertEqual(api.my_school(), {"connected": False})

	def test_join_and_disconnect(self):
		self._connect()
		self.assertEqual(api.join_course("C1")["status"], "joined")
		self.assertEqual(self.qmp.calls[-1][2], {"course": "C1"})
		self.assertEqual(api.disconnect(), {"connected": False})
		self.assertEqual(self.qmp.calls[-1][1], "disconnect")
		self.assertEqual(_find("TOB QMP Link", {}).status, "Ended")

	def test_webhooks_give_points_once_and_end_revoked_links(self):
		self._connect()
		event = {"id": "D1", "event": "quiz.submitted", "student": {"id": "stu-1"}, "data": {"quiz": "Q1"}}
		self.assertEqual(api.handle_event(event), {"ok": True, "points": 3})
		self.assertEqual(api.handle_event(event), {"ok": True, "duplicate": True})
		self.assertEqual(awarded, [("priya@example.org", "bible_school_quiz", None)])
		api.handle_event({"id": "D2", "event": "certificate.issued", "student": {"id": "stu-1"},
						  "data": {"certificate": "CERT-1"}})
		self.assertEqual(awarded[-1], ("priya@example.org", "bible_school_certificate", "CERT-1"))
		self.assertEqual(api.handle_event({"id": "D3", "event": "quiz.submitted", "student": {"id": "nobody"}}),
						 {"ok": True, "points": 0})
		api.handle_event({"id": "D4", "event": "link.revoked", "student": {"id": "stu-1"}})
		self.assertEqual(_find("TOB QMP Link", {}).status, "Ended")

	def test_a_webhook_needs_the_signature(self):
		body = json.dumps({"id": "D9", "event": "quiz.submitted", "student": {"id": "stu-1"}})
		frappe.request = types.SimpleNamespace(get_data=lambda as_text=False: body)
		try:
			frappe.headers = {"X-QMP-Signature": "t=1,v1=00"}
			self.assertEqual(api.webhook(), {"ok": False})
			self.assertEqual(frappe.local.response.http_status_code, 401)
			t = int(datetime.now(timezone.utc).timestamp())
			v1 = hmac.new(b"whsec", f"{t}.{body}".encode(), hashlib.sha256).hexdigest()
			frappe.headers = {"X-QMP-Signature": f"t={t},v1={v1}"}
			self.assertTrue(api.webhook()["ok"])
		finally:
			frappe.request, frappe.headers = None, {}


if __name__ == "__main__":
	unittest.main()
