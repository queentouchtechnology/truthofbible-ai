"""The app's admin screen "Edit content in Frappe" (TOB Admin Guide): where each kind of content is changed in
Frappe Desk, with the steps. Phones can't open Desk links, so the app shows the name to search for and copies the
address instead."""

import frappe
from frappe.utils import get_url

from truth_of_bible.communication.auth import require_admin


def _address(row) -> str:
	path = (row.desk_path or "").strip().strip("/") or (row.doctype_name or "").strip().lower().replace(" ", "-")
	return f"{get_url()}/app/{path}"


@frappe.whitelist(methods=["GET"])
def guides() -> dict:
	require_admin()
	rows = frappe.get_all("TOB Admin Guide", filters={"enabled": 1},
						  fields=["title", "group_name", "doctype_name", "summary", "icon", "sort_order", "desk_path", "steps", "shows"],
						  order_by="sort_order asc, title asc")
	first = {}
	for r in rows:
		first.setdefault(r.group_name, r.sort_order or 0)
	rows.sort(key=lambda r: (first[r.group_name], r.group_name, r.sort_order or 0, r.title))
	return {"desk": f"{get_url()}/app", "guides": [{
		"title": r.title, "group": r.group_name, "doctype": r.doctype_name, "summary": r.summary or "", "icon": r.icon or "",
		"steps": [s.strip() for s in (r.steps or "").splitlines() if s.strip()], "shows": r.shows or "",
		"address": _address(r)} for r in rows]}
