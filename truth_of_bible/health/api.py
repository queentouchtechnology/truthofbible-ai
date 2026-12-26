"""App Health: phones tell how the app is doing (`report`). One TOB App Phone row per installed app, one
TOB App Report row per report, and the same problem on many phones is one TOB App Problem.

Works for guests and for members whose app stops before sign-in, so it is open to everyone; it only ever
writes, answers with nothing but the app's settings, and everything passes health.rules first."""

import hashlib
import json
import time

import frappe
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days, cint, now_datetime

from truth_of_bible import errors
from truth_of_bible.health import rules

SETTINGS = "TOB App Health Settings"
PHONE, REPORT, PROBLEM = "TOB App Phone", "TOB App Report", "TOB App Problem"
REMINDER = "TOB App Update Reminder"
MAX_REPORTS, MAX_BYTES = 10, 200_000


def app_settings() -> dict:
	"""What the app needs to know (TOB App Health Settings)."""
	s = frappe.get_cached_doc(SETTINGS)
	return {
		"enabled": bool(s.enabled), "help_after": max(1, cint(s.help_after) or 2), "start_wait": max(10, cint(s.start_wait) or 25),
		"android_url": s.android_url or "", "ios_url": s.ios_url or "",
	}


def _name(kind: str, key: str) -> str:
	return f"{kind}-" + hashlib.sha256(key.encode()).hexdigest()[:32]


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=120, seconds=600)
def report(reports=None) -> dict:
	"""Stores up to 10 reports from one phone. A report sent twice is stored once; a bad one is skipped."""
	settings = app_settings()
	stored = 0
	if settings["enabled"]:
		if isinstance(reports, str):
			reports = json.loads(reports) if len(reports) <= MAX_BYTES else []
		now, now_ms = now_datetime(), int(time.time() * 1000)
		failed = ""
		for raw in reports[:MAX_REPORTS] if isinstance(reports, list) else []:
			clean = rules.clean(raw, now, now_ms)
			if not clean:
				continue
			frappe.db.savepoint("app_report")
			try:
				stored += _store(clean, now)
			except Exception:
				frappe.db.rollback(save_point="app_report")
				failed = frappe.get_traceback()
		if failed:
			errors.log_error(title="App Health: a phone report couldn't be stored", message=failed)
	return {"stored": stored, "settings": settings}


def _store(r: dict, now) -> int:
	name = _name("REP", f"{r['install']}|{r['id']}")
	if frappe.db.exists(REPORT, name):
		return 0
	user = frappe.session.user if frappe.session.user != "Guest" else None
	phone = _phone(r, user)
	found = [] if r["kind"] == "member" else rules.problems(r)
	first = None
	for p in found:
		key = _problem(p, r, phone.name, now)
		first = first or key
	frappe.get_doc({
		"doctype": REPORT, "name": name, "phone": phone.name, "user": user or phone.user, "kind": r["kind"], "happened_at": r["at"],
		"platform": r["platform"], "app_version": r["app_version"], "build": r["build"], "model": r["device"]["model"],
		"start_ok": 1 if r["start"]["ok"] else 0, "start_ms": r["start"]["ms"], "stopped_at": r["start"]["stopped_at"],
		"server_ms": r["server_ms"], "seconds": r["seconds"], "problem": first, "area": r["area"], "message": r["message"], "ticket": r["ticket"],
		"steps": json.dumps(r["start"]["steps"]), "screens": json.dumps(r["screens"]), "features": json.dumps(r["features"]),
		"errors": json.dumps(r["errors"]),
	}).insert(ignore_permissions=True, set_name=name)
	return 1


def _phone(r: dict, user):
	name = _name("PHONE", r["install"])
	if not frappe.db.exists(PHONE, name):
		try:
			frappe.get_doc({"doctype": PHONE, "name": name, "platform": r["platform"], "first_seen": r["at"], "last_seen": r["at"]}).insert(
				ignore_permissions=True, set_name=name)
		except frappe.DuplicateEntryError:
			pass  # the same phone sent two reports at once
	doc = frappe.get_doc(PHONE, name, for_update=True)
	if user:
		doc.user = user  # a report before sign-in keeps the member already known
	doc.features = json.dumps(rules.merge_features(json.loads(doc.features or "{}"), r["features"], str(r["at"])))
	if str(r["at"]) >= str(doc.last_seen or ""):  # an older report sent late doesn't undo newer facts
		if r["app_version"] and doc.app_version and (r["app_version"], r["build"]) != (doc.app_version, doc.build or ""):
			doc.previous_version, doc.updated_at = doc.app_version, r["at"]
		doc.last_seen = r["at"]
		doc.platform = r["platform"]
		for key in ("app_version", "build"):
			if r[key]:
				doc.set(key, r[key])
		for key, value in r["device"].items():
			if value not in (None, ""):
				doc.set(key, value)
		if r["server_ms"] is not None:
			doc.server_ms = r["server_ms"]
		slow = max(r["screens"], key=lambda s: s["ms"], default=None)
		if slow:
			doc.slowest_screen, doc.slowest_ms = slow["name"], slow["ms"]
		if r["start"]["ok"] is not None:
			doc.start_ok = 1 if r["start"]["ok"] else 0
			doc.stopped_at = r["start"]["stopped_at"]
			doc.failed_starts = 0 if r["start"]["ok"] else r["start"]["tries"]
			if r["start"]["ok"] and r["start"]["ms"]:
				doc.start_ms = r["start"]["ms"]
			doc.start_steps = json.dumps(r["start"]["steps"])
	doc.status = rules.phone_status(False if doc.stopped_at and not doc.start_ok else None, json.loads(doc.features))
	doc.save(ignore_permissions=True)
	return doc


def _problem(p: dict, r: dict, phone: str, now) -> str:
	name = "PROBLEM-" + p["key"]
	if not frappe.db.exists(PROBLEM, name):
		try:
			frappe.get_doc({
				"doctype": PROBLEM, "name": name, "title": p["title"][:140], "kind": p["kind"], "status": "Open", "stopped_at": p["step"],
				"first_seen": r["at"], "last_seen": r["at"], "first_version": r["app_version"], "error": p["text"], "stack": "\n".join(p["stack"]),
			}).insert(ignore_permissions=True, set_name=name)
		except frappe.DuplicateEntryError:
			pass
	doc = frappe.get_doc(PROBLEM, name, for_update=True)
	doc.times = cint(doc.times) + p["times"]
	if str(r["at"]) >= str(doc.last_seen or ""):
		doc.last_seen, doc.last_version = r["at"], r["app_version"]
	if doc.status == "Fixed" and rules.opens_again(doc.fixed_in, r["app_version"]):
		doc.status = "Open"
		doc.alerted_at = None  # the admins hear that the fix didn't hold
	row = next((x for x in doc.phones if x.phone == phone), None)
	if row:
		row.times, row.last_seen, row.app_version = cint(row.times) + p["times"], r["at"], r["app_version"]
	else:
		doc.append("phones", {"phone": phone, "times": p["times"], "last_seen": r["at"], "app_version": r["app_version"]})
	doc.phone_count = len(doc.phones)
	doc.save(ignore_permissions=True)
	return name


def remove_for_user(doc, method=None):
	"""The member deleted their account: their phones and reports go too."""
	phones = frappe.get_all(PHONE, filters={"user": doc.name}, pluck="name")
	frappe.db.delete(REPORT, {"user": doc.name})
	frappe.db.delete(REMINDER, {"user": doc.name})
	_forget(phones)


def _forget(phones: list) -> None:
	for i in range(0, len(phones), 500):
		some = phones[i : i + 500]
		frappe.db.delete(REPORT, {"phone": ["in", some]})
		frappe.db.delete("TOB App Problem Phone", {"phone": ["in", some]})
		frappe.db.delete(PHONE, {"name": ["in", some]})


def daily_cleanup() -> None:
	"""Drops reports, phones not seen, and problems past TOB App Health Settings → Keep reports for (days)."""
	# Kept longer than reports: they stop a member from being reminded again and again about one version.
	frappe.db.delete(REMINDER, {"sent_at": ["<", add_days(now_datetime(), -400)]})
	frappe.db.delete("TOB Service Event", {"started_at": ["<", add_days(now_datetime(), -90)]})
	days = cint(frappe.db.get_single_value(SETTINGS, "keep_days"))
	if days <= 0:
		return
	before = add_days(now_datetime(), -days)
	frappe.db.delete(REPORT, {"happened_at": ["<", before]})
	_forget(frappe.get_all(PHONE, filters={"last_seen": ["<", before]}, pluck="name"))
	old = frappe.get_all(PROBLEM, filters={"last_seen": ["<", before]}, pluck="name")
	if old:
		frappe.db.delete("TOB App Problem Phone", {"parent": ["in", old]})
		frappe.db.delete(PROBLEM, {"name": ["in", old]})
