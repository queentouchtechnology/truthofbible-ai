"""XP fair play: first limits per category, a chapter pays only after a real stay, and the admin guide rows.
Only fills what is empty, so admins' edits stay."""

import frappe

from truth_of_bible.xp import engine as E


def execute():
	for name in ("tob_xp_guard", "tob_xp_review", "tob_xp_rule", "tob_xp_settings"):
		frappe.reload_doc("truth_of_bible", "doctype", name)
	E.seed()  # adds plan_day and plan_done
	s = frappe.get_doc("TOB XP Settings")
	if not s.get("xp_guards"):
		for category, cap, gap, per_minute in E.DEFAULT_GUARDS:
			s.append("xp_guards", {"category": category, "daily_xp_cap": cap, "gap_seconds": gap, "per_minute": per_minute})
	if s.get("plan_days_ahead") is None:
		s.plan_days_ahead = 1
	s.review_xp_per_day = s.get("review_xp_per_day") or 400
	s.review_per_minute = s.get("review_per_minute") or 8
	s.save(ignore_permissions=True)
	if frappe.db.exists("TOB XP Rule", "read_chapter") and not frappe.db.get_value("TOB XP Rule", "read_chapter", "pay_after_seconds"):
		frappe.db.set_value("TOB XP Rule", "read_chapter", "pay_after_seconds", 60)
	if frappe.db.exists("DocType", "TOB Admin Guide"):
		for title, doctype, summary, icon, steps, order in [
			("Fair play", "TOB XP Settings", "Limits per category, plan days ahead, when to check", "rule",
			 "Scroll to Fair Play.\nLimits per Category: most XP a day, seconds between, most times a minute.\n"
			 "A chapter's XP waits for a stay: TOB XP Rule → read_chapter → Pay After Seconds.\nClick Save.", 145),
			("XP review", "TOB XP Review", "Accounts too fast to be real", "flag",
			 "Open a row to see why it was flagged.\nStatus Cleared: a real person, back on the leaderboard.\n"
			 "Confirmed: kept off the leaderboard.\nClick Save. Nobody's XP is changed here.", 146),
		]:
			if not frappe.db.exists("TOB Admin Guide", {"doctype_name": doctype, "title": title}):
				frappe.get_doc({"doctype": "TOB Admin Guide", "group_name": "XP and memory verses", "title": title,
								"doctype_name": doctype, "summary": summary, "icon": icon, "steps": steps,
								"shows": "At once.", "sort_order": order, "enabled": 1}).insert(ignore_permissions=True)
