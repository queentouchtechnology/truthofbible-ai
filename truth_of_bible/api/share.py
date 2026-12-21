"""Share tab and Post for Me for the app (session-cookie auth; every call acts for frappe.session.user only).
See share/engine.py and share/autopost.py. Admins change everything in Frappe: TOB Share Settings, TOB Social
Content, TOB Verse of the Day, TOB XP Rule; they can read or pause anyone's TOB Auto Post Plan."""

import json

import frappe
from frappe.rate_limiter import rate_limit

from truth_of_bible.communication.auth import require_admin
from truth_of_bible.share import autopost as A
from truth_of_bible.share import engine as E


def _user() -> str:
	if frappe.session.user == "Guest":
		frappe.throw(frappe._("Please sign in to use Post for me."), frappe.PermissionError)
	return frappe.session.user


def _data(value):
	if isinstance(value, str):
		try:
			return json.loads(value or "{}")
		except ValueError:
			frappe.throw(frappe._("Something was wrong with that. Please try again."))
	return value or {}


# --- Share tab (guests too) ---------------------------------------------------


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_home(language: str = "en"):
	return E.home(frappe.session.user, language)


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_items(share_type: str, language: str = "en"):
	return {"items": E.items(share_type, language)}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_caption(share_type: str, language: str = "en", title: str = "", reference: str = "", caption: str = ""):
	"""The words for a picture the person made (their own language)."""
	return {"caption": E.caption_for({"type": share_type, "title": title, "reference": reference, "caption": caption}, language)}


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=60, seconds=60)
def record_share(share_type: str = "", item: str = "", reference: str = "", target: str = ""):
	"""The phone handed a share to an app (not on cancel)."""
	return E.record_share(frappe.session.user, share_type, item, reference, target)


# --- Post for Me -------------------------------------------------------------


@frappe.whitelist(methods=["GET"])
def pfm_overview(language: str = "en", can: str = ""):
	"""`can` = what this app version has a screen for (app_password); see rules.offered_platforms."""
	return A.overview(_user(), language, can)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=60)
def pfm_connect(platform: str, reconnect: int = 0):
	return A.connect(_user(), platform, reconnect)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=8, seconds=300)
def pfm_connect_password(platform: str, handle: str = "", app_password: str = "", reconnect: int = 0, language: str = "en",
						 can: str = "app_password"):
	return A.connect_password(_user(), platform, handle, app_password, reconnect, language, can)


@frappe.whitelist(methods=["POST"])
def pfm_disconnect(account: str, can: str = ""):
	return A.disconnect(_user(), account, can)


@frappe.whitelist(methods=["POST"])
def pfm_save(data=None, start: int = 0, can: str = ""):
	return A.save(_user(), _data(data), bool(int(start or 0)), can)


@frappe.whitelist(methods=["POST"])
def pfm_set_status(status: str, pause_until: str | None = None):
	return A.set_status(_user(), status, pause_until)


@frappe.whitelist(methods=["GET"])
def pfm_history(start: int = 0, limit: int = 20, show: str = "all"):
	return A.history(_user(), start, limit, show)


@frappe.whitelist(methods=["GET"])
def pfm_post(name: str):
	return A.post_detail(_user(), name)


@frappe.whitelist(methods=["POST"])
def pfm_answer(name: str, decision: str, caption: str | None = None):
	return A.answer(_user(), name, decision, caption)


@frappe.whitelist(methods=["GET"])
def pfm_pictures_needed():
	return A.pictures_needed(_user())


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=30, seconds=60)
def pfm_picture_upload_url(name: str):
	return A.picture_upload_url(_user(), name)


@frappe.whitelist(methods=["POST"])
def pfm_picture_done(name: str, media_url: str):
	return A.picture_done(_user(), name, media_url)


# --- admin -------------------------------------------------------------------


@frappe.whitelist(methods=["GET"])
def admin_summary():
	require_admin()
	from frappe.utils import add_days, nowdate

	week = add_days(nowdate(), -7)
	return {
		"shares_7_days": frappe.db.count(E.LOG, {"day": [">=", week]}),
		"sharers_7_days": len(frappe.get_all(E.LOG, filters={"day": [">=", week]}, pluck="user", distinct=True)),
		"plans": {s: frappe.db.count(A.PLAN, {"status": s}) for s in ("Active", "Paused", "Ended")},
		"posts_7_days": {s: frappe.db.count(A.POST, {"status": s, "scheduled_for": [">=", week]})
						 for s in ("Posted", "Partly posted", "Failed", "Skipped")},
		"post_for_me_on": bool(frappe.db.get_single_value(E.SETTINGS, "post_for_me_enabled")),
	}
