"""XP: puts right the totals that missed XP already in the history, gives the badges people had reached, and lets
the database refuse the same XP twice."""

import frappe

#: Come together with another activity, so they never wait for it (TOB XP Rule → No Waiting Time).
TOGETHER = ("plan_done", "share_mission", "bible_school_quiz", "bible_school_certificate", "friend_joined", "auto_post")


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_xp_rule")
	for activity in TOGETHER:
		if frappe.db.exists("TOB XP Rule", activity):
			frappe.db.set_value("TOB XP Rule", activity, "no_wait", 1, update_modified=False)
	if frappe.db.exists("TOB XP Rule", "plan_done") and not frappe.db.get_value("TOB XP Rule", "plan_done", "daily_limit"):
		frappe.db.set_value("TOB XP Rule", "plan_done", "daily_limit", 1, update_modified=False)

	twice = frappe.db.sql("""select 1 from `tabTOB Game XP Ledger` where ifnull(dedupe_key, '') != ''
		group by user, dedupe_key having count(*) > 1 limit 1""")
	if not twice:
		frappe.db.sql("update `tabTOB Game XP Ledger` set dedupe_key = null where dedupe_key = ''")
		frappe.db.add_unique("TOB Game XP Ledger", ["user", "dedupe_key"], constraint_name="unique_user_dedupe_key")

	frappe.db.sql("""update `tabTOB Game Profile` p
		join (select user, sum(xp) as xp from `tabTOB Game XP Ledger` group by user) l on l.user = p.user
		set p.total_xp = l.xp where ifnull(p.total_xp, 0) < l.xp""")
	frappe.db.commit()

	from truth_of_bible.xp import engine

	for user in frappe.get_all("TOB Game Profile", pluck="user", limit=0):
		engine.give_badges(user)
		frappe.db.commit()
