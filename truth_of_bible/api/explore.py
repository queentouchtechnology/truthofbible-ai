"""Explore → Bible tools: the tools (TOB Explore Tool) and each member's For you slide (TOB Explore Settings)."""

import frappe
from frappe.utils import add_days, now_datetime

from truth_of_bible.explore import rules


def _settings() -> dict:
	s = frappe.get_cached_doc("TOB Explore Settings")
	return {
		"on": bool(s.for_you), "count": s.for_you_count or 0, "try_count": s.try_count or 0,
		"days": s.look_back_days or 30, "min_uses": s.min_uses or 0,
		"weight_taps": s.weight_taps or 0, "weight_activity": s.weight_activity or 0, "weight_xp": s.weight_xp or 0,
	}


def _counts(user: str, days: int) -> tuple[dict, dict, dict]:
	since = add_days(now_datetime(), -int(days))
	taps, kinds = {}, {}
	for r in frappe.db.sql(
		"""select kind, title, count(*) n from `tabTOB Activity Log`
		where user=%s and deleted=0 and happened_at>=%s group by kind, title""", (user, since), as_dict=True):
		if r.kind == "tool":
			taps[r.title] = taps.get(r.title, 0) + r.n
		else:
			kinds[r.kind] = kinds.get(r.kind, 0) + r.n
	cats = {r.category: r.n for r in frappe.db.sql(
		"""select category, count(*) n from `tabTOB Game XP Ledger`
		where user=%s and creation>=%s group by category""", (user, since), as_dict=True) if r.category}
	return taps, kinds, cats


@frappe.whitelist(allow_guest=True)
def tools(language: str = "en") -> dict:
	"""Every tool that is on, named in `language`, and the For you slide (starter tools for a guest)."""
	rows = frappe.get_all("TOB Explore Tool", filters={"enabled": 1},
						  fields=["name", "tool", "label", "tab", "sort_order", "starter", "badge", "activity_kinds", "xp_categories"],
						  order_by="sort_order asc, creation asc")
	names = {}
	if language and language != "en" and rows:
		for n in frappe.get_all("TOB Explore Tool Name", filters={"parenttype": "TOB Explore Tool", "language": language,
																 "parent": ["in", [r.name for r in rows]]}, fields=["parent", "label"]):
			names[n.parent] = n.label
	out = [{"key": r.tool, "label": names.get(r.name) or r.label, "tab": r.tab, "order": r.sort_order or 0,
			"starter": bool(r.starter), "badge": r.badge or ""} for r in rows]
	cfg = _settings()
	for_you = []
	if cfg["on"]:
		user = frappe.session.user
		taps, kinds, cats = ({}, {}, {}) if user == "Guest" else _counts(user, cfg["days"])
		if user == "Guest":
			cfg = {**cfg, "min_uses": 1}  # always the starter tools
		for_you = rules.pick_for_you(
			[{"key": r.tool, "tab": r.tab, "order": r.sort_order, "starter": r.starter,
			  "kinds": rules.split(r.activity_kinds), "cats": rules.split(r.xp_categories)} for r in rows],
			taps, kinds, cats, cfg)
	return {"tools": out, "for_you": for_you, "for_you_on": cfg["on"]}
