"""Bible School through Quiz Master Plus — Truth of Bible's side of Partner Connect (Quiz Master Plus decision 0005).

The student's classes, quizzes and certificates live in Quiz Master Plus. Truth of Bible keeps two screens (the
Bible School advert and My Bible School). The app does the connect flow with the `qmp_connect` package and sends
the one-time code here; this server swaps it for tokens with the client secret, keeps them encrypted
(TOB QMP Link), refreshes them, and asks Quiz Master Plus for the student's summary. Webhooks from Quiz Master Plus
give Truth of Bible reward points and end a link the student ended there.

App calls (signed in): `config` (also for guests), `connect`, `my_school`, `join_course`, `disconnect`.
Quiz Master Plus calls: `webhook` (guest; the signature is the only key).
"""

import json
from datetime import datetime, timezone

import frappe
import requests
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import get_datetime, now_datetime

from truth_of_bible.bible_school import rules

SETTINGS = "TOB QMP Settings"
LINK = "TOB QMP Link"
EVENT = "TOB QMP Event"
TIMEOUT = 20
_PARTNER = "/api/method/qmp_lms_bridge.partner_connect.api.partner."


class QmpError(Exception):
	def __init__(self, status: int, code: str | None, message: str | None):
		super().__init__(message or code or str(status))
		self.status, self.code, self.message = status, code, message


# ---------------------------------------------------------------- settings and HTTP


def _settings():
	s = frappe.get_cached_doc(SETTINGS)
	return s


def _host() -> str:
	return ((_settings().host or "https://app.quizmasterplus.in").strip()).rstrip("/")


def _ready():
	s = _settings()
	if not (s.enabled and s.client_id):
		frappe.throw(_("Bible School isn't switched on yet."), title="NOT_ENABLED")
	return s


def _user() -> str:
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("Please sign in first."), frappe.PermissionError)
	return user


def _answer(r: requests.Response) -> dict:
	try:
		body = r.json()
	except ValueError:
		body = None
	if 200 <= r.status_code < 300 and isinstance(body, dict):
		return body.get("message") if isinstance(body.get("message"), dict) else body
	code, message = rules.error_code(body)
	if isinstance(body, dict) and body.get("error"):  # the OAuth token endpoint
		code, message = code or str(body.get("error")).upper(), message or body.get("error_description")
	raise QmpError(r.status_code, code, message)


def _post_token(form: dict) -> dict:
	s = _settings()
	form = dict(form, client_id=s.client_id, client_secret=s.get_password("client_secret", raise_exception=False) or "")
	try:
		r = requests.post(f"{_host()}/api/method/frappe.integrations.oauth2.get_token", data=form, timeout=TIMEOUT)
	except requests.RequestException as e:
		raise QmpError(0, None, str(e)) from e
	return _answer(r)


def _partner(method: str, token: str, data: dict | None = None, post: bool = False) -> dict:
	headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
	url = f"{_host()}{_PARTNER}{method}"
	try:
		r = (requests.post(url, data=data or {}, headers=headers, timeout=TIMEOUT) if post
			 else requests.get(url, params=data or {}, headers=headers, timeout=TIMEOUT))
	except requests.RequestException as e:
		raise QmpError(0, None, str(e)) from e
	return _answer(r)


# ---------------------------------------------------------------- links and tokens


def _active(user: str):
	name = frappe.db.get_value(LINK, {"user": user, "status": "Active"})
	return frappe.get_doc(LINK, name) if name else None


def _save_tokens(link, tok: dict):
	link.access_token = tok.get("access_token")
	if tok.get("refresh_token"):
		link.refresh_token = tok.get("refresh_token")
	link.expires_at = rules.expiry(now_datetime(), tok.get("expires_in"))
	if tok.get("scope"):
		link.scopes = tok.get("scope")


def _token(link) -> str:
	"""A live access token for this link, refreshed when it is about to expire."""
	if not rules.needs_refresh(get_datetime(link.expires_at) if link.expires_at else None, now_datetime()):
		return link.get_password("access_token")
	tok = _post_token({"grant_type": "refresh_token", "refresh_token": link.get_password("refresh_token")})
	_save_tokens(link, tok)
	link.save(ignore_permissions=True)
	return tok["access_token"]  # the saved field now reads as asterisks


def _end(link, reason: str):
	link.status = "Ended"
	link.ended_on = now_datetime()
	link.ended_reason = reason
	link.save(ignore_permissions=True)
	from frappe.utils.password import delete_all_passwords_for

	delete_all_passwords_for(LINK, link.name)  # the tokens are gone, not just hidden


# ---------------------------------------------------------------- app calls


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])
def config() -> dict:
	"""What the app needs to start a connect: Quiz Master Plus's address, our client id, return address, scopes."""
	s = _settings()
	enabled = bool(s.enabled and s.client_id)
	return {"enabled": enabled, "host": _host(), "client_id": s.client_id if enabled else None,
			"redirect_uri": s.redirect_uri or rules.DEFAULT_REDIRECT, "scopes": rules.SCOPES}


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=10, seconds=15 * 60)
def connect(code: str, code_verifier: str, redirect_uri: str) -> dict:
	"""The student allowed in Quiz Master Plus: swap the one-time code for tokens and save the link."""
	user = _user()
	s = _ready()
	if not rules.same_redirect(redirect_uri, s.redirect_uri or rules.DEFAULT_REDIRECT):
		frappe.throw(_("This return address isn't Truth of Bible's."), title="BAD_REDIRECT")
	try:
		tok = _post_token({"grant_type": "authorization_code", "code": code, "code_verifier": code_verifier,
						   "redirect_uri": redirect_uri})
		status = _partner("status", tok["access_token"])
	except (QmpError, KeyError) as e:
		frappe.log_error(title="Bible School: connect failed", message=str(e))
		frappe.throw(_("Couldn't finish connecting to Quiz Master Plus. Please try again."), title="CONNECT_FAILED")
	link = _active(user) or frappe.new_doc(LINK)
	link.update({"user": user, "status": "Active", "connected_on": link.connected_on or now_datetime(),
				 "student_id": (status.get("student") or {}).get("id"),
				 "institution": (status.get("institution") or {}).get("name"), "paused": 0,
				 "ended_on": None, "ended_reason": None})
	_save_tokens(link, tok)
	link.save(ignore_permissions=True)
	return my_school()


@frappe.whitelist(methods=["GET", "POST"])
def my_school() -> dict:
	"""My Bible School: `{connected: false}`, or `{connected, paused, status, summary, offline}`.
	When Quiz Master Plus can't be reached, the last summary is shown with `offline: true`."""
	user = _user()
	link = _active(user)
	if not link:
		return {"connected": False}
	try:
		token = _token(link)
		status = _partner("status", token)
		summary = _partner("summary", token) if "learning.read" in (link.scopes or "") else None
	except QmpError as e:
		what = rules.outcome(e.status, e.code)
		if what == "ended":
			_end(link, e.code or "token")
			return {"connected": False, "ended": True}
		if what == "paused":
			if not link.paused:
				link.db_set("paused", 1)
			return {"connected": True, "paused": True, "summary": _cached(link)}
		return {"connected": True, "offline": True, "summary": _cached(link)}
	link.db_set({"paused": 0, "last_summary": json.dumps(summary) if summary else link.last_summary,
				 "last_synced": now_datetime(), "institution": (status.get("institution") or {}).get("name")})
	return {"connected": True, "paused": False, "status": status, "summary": summary, "points": _points(user)}


def _points(user: str) -> int:
	"""Reward points Truth of Bible gave for Bible School work (rewards/engine.py bible_school_* rules)."""
	rows = frappe.get_all("TOB Reward Ledger", filters={"user": user, "reason": ["like", "bible_school_%"]},
						  fields=["points"])
	return sum(int(r.get("points") or 0) for r in rows)


def _cached(link):
	try:
		return json.loads(link.last_summary) if link.last_summary else None
	except ValueError:
		return None


@frappe.whitelist(methods=["POST"])
def join_course(course: str) -> dict:
	"""Join one of the Bible School's open courses (needs the `enrol` permission the student gave)."""
	link = _active(_user())
	if not link:
		frappe.throw(_("Connect Quiz Master Plus first."), title="NOT_CONNECTED")
	try:
		return _partner("join_course", _token(link), {"course": course}, post=True)
	except QmpError as e:
		frappe.throw(e.message or _("Couldn't join that course."), title=e.code or "JOIN_FAILED")


@frappe.whitelist(methods=["POST"])
def disconnect() -> dict:
	"""End the connection from Truth of Bible: Quiz Master Plus stops sharing at once (the student is told)."""
	link = _active(_user())
	if not link:
		return {"connected": False}
	try:
		_partner("disconnect", _token(link), post=True)
	except QmpError as e:
		if rules.outcome(e.status, e.code) != "ended":
			frappe.log_error(title="Bible School: disconnect not confirmed", message=str(e))
	_end(link, "disconnected in Truth of Bible")
	return {"connected": False}


# ---------------------------------------------------------------- webhooks


@frappe.whitelist(allow_guest=True, methods=["POST"])
def webhook():
	"""Quiz Master Plus events, signed with the webhook secret. Each delivery id is handled once."""
	body = frappe.request.get_data(as_text=True) if frappe.request else ""
	secret = _settings().get_password("webhook_secret", raise_exception=False) or ""
	if not rules.verify_signature(secret, frappe.get_request_header("X-QMP-Signature"), body,
								  datetime.now(timezone.utc)):
		frappe.local.response.http_status_code = 401
		return {"ok": False}
	try:
		payload = json.loads(body)
	except ValueError:
		frappe.local.response.http_status_code = 400
		return {"ok": False}
	return handle_event(payload)


def handle_event(payload: dict) -> dict:
	event_id = str(payload.get("id") or "")
	event = str(payload.get("event") or "")
	student = str((payload.get("student") or {}).get("id") or "")
	if not event_id or frappe.db.exists(EVENT, {"event_id": event_id}):
		return {"ok": True, "duplicate": bool(event_id)}
	link_name = frappe.db.get_value(LINK, {"student_id": student, "status": "Active"}) if student else None
	user = frappe.db.get_value(LINK, link_name, "user") if link_name else None
	points = 0
	if user and event == "link.revoked":
		_end(frappe.get_doc(LINK, link_name), "ended in Quiz Master Plus")
	elif user:
		reward = rules.reward_for(event, payload.get("data") or {})
		if reward:
			from truth_of_bible.rewards import engine

			points = engine._award_rule(user, reward[0], ref=reward[1])
			from truth_of_bible.xp import engine as xp_engine

			xp_engine.record(user, reward[0], reference=reward[1],
							 once_key=reward[1] if reward[0] == "bible_school_certificate" else None)
	frappe.get_doc({"doctype": EVENT, "event_id": event_id, "event": event, "user": user, "student_id": student,
					"points": points, "data": json.dumps(payload.get("data") or {})}).insert(ignore_permissions=True)
	return {"ok": True, "points": points}
