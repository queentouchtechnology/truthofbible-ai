"""Keeps a member's activity (Profile → Recent activity, the Activity screen, Recently read) the same on
every phone. Mirrors truth_of_bible.api.saved: the phone sends what changed (`push`), then asks for
everything new since last time (`pull`). Rows live in TOB Activity Log; settings in TOB Activity Settings.

Only the signed-in member's own rows are ever read or written here."""

import hashlib
import json
import time
from datetime import datetime

import frappe
from frappe import _

from truth_of_bible.activity import rules

MAX_ITEMS = 300
PAGE = 500


def _user() -> str:
	if frappe.session.user == "Guest":
		frappe.throw(_("Please sign in."), frappe.PermissionError)
	return frappe.session.user


def _settings():
	s = frappe.get_cached_doc("TOB Activity Settings")
	return {"enabled": bool(s.enabled), "keep_days": int(s.keep_days or 0), "max_per_member": int(s.max_per_member or 0)}


def _row_name(user: str, key: str) -> str:
	return "ACT-" + hashlib.sha256(f"{user}|{key}".encode()).hexdigest()[:36]


def _when(ms: int) -> str:
	return datetime.fromtimestamp(ms / 1000).strftime("%Y-%m-%d %H:%M:%S")


@frappe.whitelist(methods=["POST"])
def push(items, cursor: int = 0) -> dict:
	"""Stores the phone's new and changed rows. `rejected` counts rows that can't be stored."""
	user = _user()
	if not _settings()["enabled"]:
		return {"stored": 0, "rejected": [], "enabled": False}
	items = json.loads(items) if isinstance(items, str) else items
	if not isinstance(items, list) or len(items) > MAX_ITEMS:
		frappe.throw(_("Please send at most {0} items at a time.").format(MAX_ITEMS))
	for attempt in range(3):
		try:
			return _store(user, items)
		except frappe.QueryDeadlockError:
			# Several members' phones at the same moment: the database undid all of this one, so start it again.
			frappe.db.rollback()
			if attempt == 2:
				raise
			time.sleep(0.2 * (attempt + 1))


def _store(user: str, items: list) -> dict:
	now_ms = int(time.time() * 1000)

	# One phone at a time for each member, so revisions never repeat or go missing.
	frappe.db.sql("select name from `tabUser` where name = %s for update", user)
	rev = frappe.db.sql("select coalesce(max(rev), 0) from `tabTOB Activity Log` where user = %s for update", user)[0][0]

	stored_count, rejected = 0, []
	for raw in items:
		item = rules.clean(raw, now_ms)
		if item is None:
			rejected.append({"key": (raw or {}).get("key")} if isinstance(raw, dict) else {})
			continue
		name = _row_name(user, item["key"])
		row = frappe.db.sql("select changed_ms, deleted from `tabTOB Activity Log` where name = %s for update", name, as_dict=True)
		stored_ms = int(row[0].changed_ms or 0) if row else None
		if not rules.keep(stored_ms, bool(row[0].deleted) if row else False, item):
			continue
		rev += 1
		if item["deleted"]:
			frappe.db.sql(
				"update `tabTOB Activity Log` set modified = now(), rev = %s, changed_ms = %s, deleted = 1 where name = %s",
				(rev, str(item["changed_ms"]), name),
			)
		else:
			frappe.db.sql(
				"""insert into `tabTOB Activity Log`
					(name, creation, modified, owner, modified_by, docstatus, user, kind, title, description, happened_at,
					 book, chapter, verse, ref, item_key, rev, changed_ms, deleted, payload)
				values (%(name)s, now(), now(), %(user)s, %(user)s, 0, %(user)s, %(kind)s, %(title)s, %(description)s, %(at)s,
					 %(book)s, %(chapter)s, %(verse)s, %(ref)s, %(key)s, %(rev)s, %(ms)s, 0, %(extra)s)
				on duplicate key update modified = now(), kind = %(kind)s, title = %(title)s, description = %(description)s,
					happened_at = %(at)s, book = %(book)s, chapter = %(chapter)s, verse = %(verse)s, ref = %(ref)s,
					rev = %(rev)s, changed_ms = %(ms)s, deleted = 0, payload = %(extra)s""",
				# Frappe number columns can't be empty: 0 means no verse belongs to this row.
				{**item, **{k: item[k] or 0 for k in ("book", "chapter", "verse")}, "name": name, "user": user, "at": _when(item["at_ms"]), "rev": rev, "ms": str(item["changed_ms"])},
			)
		stored_count += 1
	return {"stored": stored_count, "rejected": rejected, "enabled": True}


@frappe.whitelist(allow_guest=True, methods=["GET"])
def feed() -> dict:
	"""Which app events add a line to the member's activity, and how it reads (TOB Activity Settings → Events)."""
	rows = frappe.get_cached_doc("TOB Activity Settings").get("events") or []
	return {"rules": rules.shown_rules(rows)}


@frappe.whitelist(methods=["GET", "POST"])
def pull(cursor: int = 0) -> dict:
	"""Everything that changed after `cursor`, oldest first. Ask again with the new cursor while `more` is true."""
	user = _user()
	s = _settings()
	if not s["enabled"]:
		return {"items": [], "cursor": int(cursor or 0), "more": False, "enabled": False}
	rows = frappe.get_all(
		"TOB Activity Log",
		filters={"user": user, "rev": [">", int(cursor or 0)]},
		fields=["item_key", "kind", "title", "description", "happened_at", "book", "chapter", "verse", "ref",
				"changed_ms", "deleted", "payload", "rev"],
		order_by="rev asc",
		limit_page_length=PAGE + 1,
	)
	more = len(rows) > PAGE
	rows = rows[:PAGE]
	out = []
	for r in rows:
		if r.deleted:
			out.append({"key": r.item_key, "deleted": True, "changed_ms": int(r.changed_ms or 0)})
			continue
		out.append({
			"key": r.item_key, "deleted": False, "changed_ms": int(r.changed_ms or 0), "kind": r.kind, "title": r.title,
			"description": r.description, "ref": r.ref, "book": r.book or None, "chapter": r.chapter or None,
			"verse": r.verse or None, "at_ms": int(r.happened_at.timestamp() * 1000) if r.happened_at else None,
			"extra": json.loads(r.payload) if r.payload else None,
		})
	return {"items": out, "cursor": rows[-1].rev if rows else int(cursor or 0), "more": more, "enabled": True}


def daily_cleanup():
	"""Removes activity older than TOB Activity Settings → Keep for (days), and each member's oldest
	rows past Most rows per member. Phones keep their own copy until they tidy up themselves."""
	s = _settings()
	if s["keep_days"] > 0:
		frappe.db.sql(
			"delete from `tabTOB Activity Log` where happened_at < date_sub(now(), interval %s day)", s["keep_days"]
		)
	cap = s["max_per_member"]
	if cap > 0:
		for user, count in frappe.db.sql(
			"select user, count(*) from `tabTOB Activity Log` group by user having count(*) > %s", cap
		):
			cut = frappe.db.sql(
				"select happened_at from `tabTOB Activity Log` where user = %s order by happened_at desc limit 1 offset %s",
				(user, cap - 1),
			)
			if cut and cut[0][0]:
				frappe.db.sql("delete from `tabTOB Activity Log` where user = %s and happened_at < %s", (user, cut[0][0]))
	frappe.db.commit()
