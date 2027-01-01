"""Gate, the Bible game (a Godot app of its own). See gate/engine.py for XP, purchases and progress.

Signing in: on Android the game shows Google's own list of accounts and sends the ID token it got to sign_in_app.
Where that is not possible, "Continue with Google" opens the phone's browser:
1. sign_in_start   the game gets a secret `code` for itself, a page to open, and two digits to show.
2. sign_in         that page sends the browser on to Google.
3. sign_in_done    Google sends it back; the page shows the same two digits and asks "Is this your game?". Without that
                   question somebody could send his own link to another person and get into that account.
4. sign_in_yes     now the game may sign in.
5. sign_in_check   the game, which asked every two seconds with its secret, gets the member's own API key, like the app.

Needs google_clientid / google_clientsecret in site_config.json (the web client that social/google_oauth.py uses) and
<address>/api/method/truth_of_bible.api.gate.sign_in_done in that client's "Authorized redirect URIs".
<address> is gate_web_url of site_config.json (https://gate.truthofbible.org), another name of this same site. The Truth of
Bible app opens every link of learn.truthofbible.org itself, so there these pages would never reach the browser.
Without gate_web_url it is the address of the site."""

import hashlib
import secrets
import urllib.parse

import frappe
import requests
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, escape_html, get_url

from truth_of_bible import errors
from truth_of_bible.gate import engine

_TTL = 600
# The limits are per internet address, and a mobile network has many phones behind one: they only stop floods.
_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
_TOKEN_URL = "https://oauth2.googleapis.com/token"
_PROFILE_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


def _user() -> str:
	if frappe.session.user in ("Guest", "Administrator"):
		frappe.throw(_("Please sign in."), frappe.PermissionError)
	return frappe.session.user


# --- the game ------------------------------------------------------------------


@frappe.whitelist(allow_guest=True, methods=["GET"])
def start(version: str = "") -> dict:
	return engine.start(version)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=6000, seconds=3600)
def sync(earned=None, save=None, rev: int = 0) -> dict:
	return engine.sync(_user(), earned, save, cint(rev))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=6000, seconds=3600)
def buy(thing: str, ref: str) -> dict:
	return engine.buy(_user(), str(thing), str(ref))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=6000, seconds=3600)
def give_back(ref: str) -> dict:
	return engine.give_back(_user(), str(ref))


# --- signing in ------------------------------------------------------------------


def _key(kind: str, secret: str) -> str:
	return f"tob_gate_{kind}:{hashlib.sha256(str(secret or '').encode()).hexdigest()}"


def _get(kind: str, secret: str):
	return frappe.cache().get_value(_key(kind, secret), expires=True) if secret else None


def _put(kind: str, secret: str, value) -> None:
	frappe.cache().set_value(_key(kind, secret), value, expires_in_sec=_TTL)


def _drop(kind: str, secret: str) -> None:
	frappe.cache().delete_value(_key(kind, secret))


def _web(page: str) -> str:
	"""The address of a page for the browser. All of them are on one host, see the top of this file."""
	path = f"/api/method/truth_of_bible.api.gate.{page}"
	host = str(frappe.get_site_config().get("gate_web_url") or "").strip().rstrip("/")
	return host + path if host else get_url(path)


def _redirect_uri() -> str:
	return _web("sign_in_done")


def _page(title: str, words: str, good: bool = False, button: tuple | None = None) -> None:
	frappe.respond_as_web_page(title, words, success=good, http_status_code=200,
							   primary_action=button[1] if button else None, primary_label=button[0] if button else None)


def _old_link() -> None:
	_page(_("This link is too old"), _("Go back to Gate and tap Continue with Google again."))


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=300, seconds=600)
def sign_in_start() -> dict:
	conf = frappe.get_site_config()
	if not conf.get("google_clientid") or not conf.get("google_clientsecret"):
		return {"status": "off"}
	code, ticket = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
	digits = f"{secrets.randbelow(90) + 10}"
	_put("code", code, {"user": None, "digits": digits})
	_put("ticket", ticket, {"code": code, "digits": digits})
	return {"status": "open", "code": code, "digits": digits, "seconds": _TTL,
			"url": _web(f"sign_in?t={ticket}")}


def _token_profile(token: str) -> dict | None:
	"""Who an ID token from Google's list of accounts belongs to. None when Google did not make it for our web client."""
	from google.auth.exceptions import GoogleAuthError
	from google.auth.transport.requests import Request
	from google.oauth2 import id_token

	try:
		return id_token.verify_oauth2_token(token, Request(), frappe.get_site_config().get("google_clientid"))
	except (ValueError, GoogleAuthError):
		errors.log_error(title="Gate: Google ID token refused", message=frappe.get_traceback())
		return None


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=300, seconds=600)
def sign_in_app(token: str = "") -> dict:
	"""ready: the member's own API key. refused: this account can't be used. browser: try it with the browser."""
	if not frappe.get_site_config().get("google_clientid"):      # without it every token of Google would be good
		return {"status": "off"}
	profile = _token_profile(str(token)) if token else None
	if not profile:
		return {"status": "browser"}
	from truth_of_bible.api.app_auth import signed_in_payload
	from truth_of_bible.api.auth import member_from_google

	if profile.get("email_verified") is not True:
		return {"status": "refused"}
	user, problem = member_from_google(profile)
	if problem or user == "Administrator" or not frappe.db.get_value("User", user, "enabled"):
		return {"status": "refused"}
	p = signed_in_payload(user)
	return {"status": "ready", "user": p["user_id"], "name": p["full_name"], "auth": p["auth"]}


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=600, seconds=600)
def sign_in(t: str = ""):
	if not _get("ticket", t):
		return _old_link()
	frappe.local.response["type"] = "redirect"
	frappe.local.response["location"] = _AUTH_URL + "?" + urllib.parse.urlencode({
		"client_id": frappe.get_site_config().get("google_clientid"), "redirect_uri": _redirect_uri(),
		"response_type": "code", "scope": "openid email profile", "prompt": "select_account", "state": t})


def _google_profile(code: str) -> dict:
	conf = frappe.get_site_config()
	r = requests.post(_TOKEN_URL, timeout=15, data={
		"code": code, "client_id": conf.get("google_clientid"), "client_secret": conf.get("google_clientsecret"),
		"redirect_uri": _redirect_uri(), "grant_type": "authorization_code"})
	r.raise_for_status()
	p = requests.get(_PROFILE_URL, headers={"Authorization": f"Bearer {r.json()['access_token']}"}, timeout=15)
	p.raise_for_status()
	return p.json()


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=600, seconds=600)
def sign_in_done(code: str = "", state: str = "", error: str = "", **_more):
	ticket = _get("ticket", state)
	if not ticket:
		return _old_link()
	_drop("ticket", state)
	if error or not code:
		return _page(_("Not signed in"), _("Go back to Gate. You can try again at any time."))
	try:
		profile = _google_profile(code)
		from truth_of_bible.api.auth import member_from_google

		user, problem = member_from_google(profile)
		frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		errors.log_error(title="Gate: Google sign-in failed", message=frappe.get_traceback())
		return _page(_("Not signed in"), _("Google sign-in didn't work. Go back to Gate and try again."))
	if problem:
		return _page(_("Not signed in"), _(problem))
	if user == "Administrator" or not frappe.db.get_value("User", user, "enabled"):
		return _page(_("Not signed in"), _("This account can't be used in Gate."))
	yes = secrets.token_urlsafe(24)
	_put("yes", yes, {"code": ticket["code"], "digits": ticket["digits"], "user": user})
	_page(_("Is this your game?"),
		  _("Gate on your phone must show the number {0}. If it shows another number, or if somebody sent you this link, close this page.").format(
			  f"<br><b style='font-size:44px'>{ticket['digits']}</b><br>") + f"<br><br>{escape_html(user)}",
		  True, (_("Yes, sign in to Gate"), _web(f"sign_in_yes?y={yes}")))


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=600, seconds=600)
def sign_in_yes(y: str = ""):
	ok = _get("yes", y)
	if not ok or not _get("code", ok["code"]):
		return _old_link()
	_drop("yes", y)
	_put("code", ok["code"], {"user": ok["user"], "digits": ok["digits"]})
	_page(_("You are signed in"), _("Go back to Gate now. You can close this page."), True)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=12000, seconds=600)
def sign_in_check(code: str = "") -> dict:
	found = _get("code", code)
	if not found:
		return {"status": "old"}
	if not found["user"]:
		return {"status": "waiting"}
	_drop("code", code)
	from truth_of_bible.api.app_auth import signed_in_payload

	p = signed_in_payload(found["user"])
	return {"status": "ready", "user": p["user_id"], "name": p["full_name"], "auth": p["auth"]}
