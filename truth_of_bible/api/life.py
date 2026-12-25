"""Walk with Jesus (truth_of_bible/life/engine.py). Session-cookie auth; every call acts for frappe.session.user only.
The map and levels are open to guests (they play and keep progress on the phone); saving needs a signed-in member."""

import json

import frappe
from frappe.rate_limiter import rate_limit

from truth_of_bible.life import engine


def _member() -> str | None:
	return None if frappe.session.user == "Guest" else frappe.session.user


def _user() -> str:
	if frappe.session.user == "Guest":
		frappe.throw(frappe._("Please sign in to save your walk."), frappe.PermissionError)
	return frappe.session.user


@frappe.whitelist(allow_guest=True, methods=["GET"])
def get_settings():
	return engine.app_settings()


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=60, seconds=60)
def get_home(language: str | None = None):
	return engine.home(_member(), language)


@frappe.whitelist(allow_guest=True, methods=["GET"])
@rate_limit(limit=60, seconds=60)
def get_level(level: int, language: str | None = None, review: int = 0):
	return engine.level(_member(), level, language, bool(int(review or 0)))


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=30, seconds=60)
def save_result(payload):
	if isinstance(payload, str):
		payload = json.loads(payload)
	return engine.save_result(_user(), payload or {})
