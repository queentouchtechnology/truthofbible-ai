"""One API secret per app sign-in.

Frappe (from v15.133.0 / v16.69.0) stores a User's api_secret only as a hash,
so the one secret a member has can't be given to their second phone. Here each
sign-in gets its own secret, and TOB App Sign-in keeps its hash, on every
Frappe version.

The secret handed out is "<TOB App Sign-in name>:<random>", so a request says

	Authorization: token <api_key>:<sign-in name>:<random>

The second colon is what makes this work: Frappe itself only checks tokens of
exactly two parts (and refuses the request if the secret is wrong, before any
auth hook runs). It skips a three-part one and goes on to `auth_hooks`, where
`authenticate` checks it. Two-part keys are still checked by Frappe.

Keep this a module of its own, importing nothing from app_auth: during a deploy
the old web workers can see the new hook before they are reloaded.
"""

import base64
import hashlib
import hmac
import secrets

import frappe
from frappe.utils import add_to_date, get_datetime, now_datetime

DOCTYPE = "TOB App Sign-in"


def _hash(secret: str) -> str:
	# The secret is 256 random bits, not a password: a plain fast hash can't be searched.
	return hashlib.sha256(secret.encode()).hexdigest()


def create(user: str) -> str:
	"""Records a new sign-in and returns its secret, which can't be read again."""
	secret = secrets.token_hex(32)
	row = frappe.get_doc({"doctype": DOCTYPE, "user": user, "secret_hash": _hash(secret)})
	row.insert(ignore_permissions=True)
	return f"{row.name}:{secret}"


def revoke_all(user: str) -> None:
	frappe.db.delete(DOCTYPE, {"user": user})


def current(user: str) -> tuple[str, str] | None:
	"""(api_key, api_secret) this request signed in with, if it used a sign-in's own secret."""
	signed_in = getattr(frappe.local, "tob_app_sign_in", None)
	return signed_in[1:] if signed_in and signed_in[0] == user else None


def _token() -> list[str] | None:
	"""[api_key, sign-in name, secret] from the request, or None if it isn't one of ours."""
	header = (frappe.get_request_header("Authorization") or "").split(" ")
	if len(header) != 2:
		return None
	kind, token = header[0].lower(), header[1]
	if kind == "basic":
		try:
			token = base64.b64decode(token).decode()
		except ValueError:
			return None
	elif kind != "token":
		return None
	parts = token.split(":")
	return parts if len(parts) == 3 else None


def authenticate() -> None:
	"""auth_hooks: signs the request in as the member whose phone sent it."""
	token = _token()
	if not token:
		return
	api_key, name, secret = token
	user = frappe.db.get_value("User", {"api_key": api_key, "enabled": 1}, "name") if api_key else None
	row = (
		frappe.db.get_value(DOCTYPE, {"name": name, "user": user}, ["secret_hash", "last_used"], as_dict=True)
		if user and name
		else None
	)
	if not row or not hmac.compare_digest(row.secret_hash, _hash(secret)):
		raise frappe.AuthenticationError

	# As Frappe does for its own keys: a login cookie sent along wins, and
	# set_user must not lose the request's parameters.
	if frappe.session.user in ("", "Guest"):
		form_dict = frappe.local.form_dict
		frappe.set_user(user)
		frappe.local.form_dict = form_dict
	frappe.local.tob_app_sign_in = (user, api_key, f"{name}:{secret}")
	_mark_used(name, row.last_used)


def _mark_used(name: str, last_used) -> None:
	now = now_datetime()
	if frappe.flags.read_only or (last_used and get_datetime(last_used) > add_to_date(now, days=-1)):
		return
	frappe.db.set_value(DOCTYPE, name, "last_used", now, update_modified=False)
	# Frappe rolls a GET back at its end. Nothing else has been written yet.
	frappe.db.commit()
