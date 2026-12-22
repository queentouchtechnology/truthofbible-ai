"""Keeps a member's saved verses, folders, highlights, notes, favourite songs, AI answers, prayer progress and
reader preferences the same on every phone.

The phone works on its own copy, online or not. When it has a connection it first sends what changed
(`push`), then asks for everything new since last time (`pull`). Rules for two phones changing the same
thing are in truth_of_bible/saved/rules.py. Nothing here ever replaces a whole collection.

`TOB Saved Item` is closed to raw /api/resource access; these two methods only ever touch the signed-in
member's own rows."""

import hashlib
import json
import time

import frappe
from frappe import _

from truth_of_bible.saved import rules

MAX_ITEMS = 300
PAGE = 500
MAX_PER_USER = 50_000


def _user() -> str:
	if frappe.session.user == "Guest":
		frappe.throw(_("Please sign in."), frappe.PermissionError)
	return frappe.session.user


def _row_name(user: str, kind: str, key: str) -> str:
	return hashlib.sha256(f"{user}|{kind}|{key}".encode()).hexdigest()[:40]


@frappe.whitelist(methods=["POST"])
def push(items, cursor: int = 0) -> dict:
	"""Stores the phone's changes. `cursor` is the newest revision the phone has seen. `rejected` counts
	items that can't be stored, so the phone can stop sending them."""
	user = _user()
	items = json.loads(items) if isinstance(items, str) else items
	if not isinstance(items, list) or len(items) > MAX_ITEMS:
		frappe.throw(_("Please send at most {0} items at a time.").format(MAX_ITEMS))
	seen = int(cursor or 0)
	now_ms = int(time.time() * 1000)

	# One phone at a time for each member, so revisions never repeat or go missing.
	frappe.db.sql("select name from `tabUser` where name = %s for update", user)
	rev, total = frappe.db.sql("select coalesce(max(rev), 0), count(*) from `tabTOB Saved Item` where user = %s for update", user)[0]

	stored_count, rejected = 0, []
	for raw in items:
		item = rules.clean(raw, now_ms)
		if item is None or len(json.dumps(item["payload"])) > (rules.MAX_NOTE * 2 if item["kind"] in rules.LONG_KINDS else rules.MAX_PAYLOAD):
			rejected.append({"kind": (raw or {}).get("kind"), "key": (raw or {}).get("key")} if isinstance(raw, dict) else {})
			continue
		name = _row_name(user, item["kind"], item["key"])
		row = frappe.db.sql("select payload, deleted, changed_ms, rev from `tabTOB Saved Item` where name = %s for update", name, as_dict=True)
		stored = None
		if row:
			r = row[0]
			stored = {"payload": json.loads(r.payload or "{}"), "deleted": bool(r.deleted), "changed_ms": int(r.changed_ms or 0), "rev": r.rev}
		new = rules.decide(stored, item, seen)
		if new is None:
			continue
		if stored is None:
			if total >= MAX_PER_USER:
				rejected.append({"kind": item["kind"], "key": item["key"]})
				continue
			total += 1
		rev += 1
		payload = json.dumps(new["payload"], ensure_ascii=False)
		frappe.db.sql(
			"""insert into `tabTOB Saved Item`
				(name, creation, modified, owner, modified_by, docstatus, user, kind, item_key, rev, changed_ms, deleted, payload)
			values (%(name)s, now(), now(), %(user)s, %(user)s, 0, %(user)s, %(kind)s, %(key)s, %(rev)s, %(ms)s, %(deleted)s, %(payload)s)
			on duplicate key update modified = now(), rev = %(rev)s, changed_ms = %(ms)s, deleted = %(deleted)s, payload = %(payload)s""",
			{"name": name, "user": user, "kind": item["kind"], "key": item["key"], "rev": rev, "ms": str(new["changed_ms"]),
			 "deleted": int(new["deleted"]), "payload": payload},
		)
		stored_count += 1
	return {"stored": stored_count, "rejected": rejected}


@frappe.whitelist(methods=["GET", "POST"])
def pull(cursor: int = 0) -> dict:
	"""Everything that changed after `cursor`, oldest first. Ask again with the new cursor while `more` is true."""
	user = _user()
	rows = frappe.get_all(
		"TOB Saved Item",
		filters={"user": user, "rev": [">", int(cursor or 0)]},
		fields=["kind", "item_key", "payload", "deleted", "changed_ms", "rev"],
		order_by="rev asc",
		limit_page_length=PAGE + 1,
	)
	more = len(rows) > PAGE
	rows = rows[:PAGE]
	return {
		"items": [
			{"kind": r.kind, "key": r.item_key, "deleted": bool(r.deleted), "changed_ms": int(r.changed_ms or 0), "payload": json.loads(r.payload or "{}")}
			for r in rows
		],
		"cursor": rows[-1].rev if rows else int(cursor or 0),
		"more": more,
	}
