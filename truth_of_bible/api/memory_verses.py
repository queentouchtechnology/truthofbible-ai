"""Memory verses for every signed-in user (session-cookie auth; every call
acts for frappe.session.user only). See memory_verses/engine.py.

Admins manage collections and verses through the doctypes themselves
(TOB Memory Verse Collection / TOB Memory Verse, System Manager); the only
admin endpoint here is the summary for the app's admin screen."""

import frappe
from frappe.rate_limiter import rate_limit

from truth_of_bible.communication.auth import require_admin
from truth_of_bible.memory_verses import engine


def _user() -> str:
	if frappe.session.user == "Guest":
		frappe.throw(frappe._("Please sign in to learn memory verses."), frappe.PermissionError)
	return frappe.session.user


@frappe.whitelist(methods=["GET"])
def get_home():
	return engine.home(_user())


@frappe.whitelist(methods=["GET"])
def get_collection(collection: str):
	return engine.collection(_user(), collection)


@frappe.whitelist(methods=["GET"])
def get_my_verses():
	return {"verses": engine.my_verses(_user())}


@frappe.whitelist(methods=["GET"])
def get_learned():
	return {"verses": engine.learned_verses(_user())}


@frappe.whitelist(methods=["POST"])
def add_my_verse(reference: str, title: str | None = None, memory_part: str | None = None):
	return engine.add_my_verse(_user(), reference, title, memory_part)


@frappe.whitelist(methods=["POST"])
def edit_my_verse(verse: str, title: str | None = None, memory_part: str | None = None):
	"""The member's own verse: a new title, or the full verse / a part to learn."""
	return engine.edit_my_verse(_user(), verse, title, memory_part)


@frappe.whitelist(methods=["POST"])
def remove_my_verse(verse: str):
	return engine.remove_my_verse(_user(), verse)


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=60, seconds=60)
def check_recitation(verse: str, heard: str = "", method: str = "voice", version: str | None = None,
					 language: str | None = None, shown_text: str | None = None, again: str | None = None):
	"""The words the phone heard (or the user typed) → score, which words
	were said, and learned / reviewed / try again."""
	return engine.check_recitation(_user(), verse, heard, method, version, language, shown_text, again)


@frappe.whitelist(methods=["GET"])
def admin_summary():
	require_admin()
	return engine.admin_stats()
