"""Members' activity goes to the cloud (TOB Activity Log), and the saved-data sync takes three new kinds
(AI answers, prayer progress, reader preferences). Fills TOB Activity Settings once."""

import frappe


def execute():
	for name in ("tob_activity_log", "tob_activity_settings", "tob_saved_item"):
		frappe.reload_doc("truth_of_bible", "doctype", name)
	s = frappe.get_doc("TOB Activity Settings")
	if not s.keep_days and not s.max_per_member:
		s.enabled = 1
		s.keep_days = 365
		s.max_per_member = 5000
		s.save(ignore_permissions=True)
	frappe.reload_doc("truth_of_bible", "doctype", "tob_xp_mission")
	_guides()


GUIDES = [
	# title, search for, short line, icon, steps
	("Activity settings", "TOB Activity Settings", "Keep members' activity in the cloud: on or off, how long", "tune",
	 ["Enabled: off keeps activity on each phone only.", "Keep Days: older activity is removed each night.",
	  "Max per Member: only the newest this many are kept.", "Click Save."]),
	("Members' activity", "TOB Activity Log", "What each member read, prayed, practised, listened to, shared", "chart",
	 ["Filter by User to see one member.", "Rows come from the app; members remove their own from the Activity screen."]),
]


def _guides():
	"""Adds the two rows to the app's "Edit content in Frappe" screen once, and tells admins about a
	mission's Opens in app."""
	if not frappe.db.exists("DocType", "TOB Admin Guide"):
		return
	last = frappe.db.sql("select coalesce(max(sort_order), 0) from `tabTOB Admin Guide`")[0][0] or 0
	for i, (title, doctype, summary, icon, steps) in enumerate(GUIDES):
		if frappe.db.exists("TOB Admin Guide", {"doctype_name": doctype}):
			continue
		frappe.get_doc({"doctype": "TOB Admin Guide", "group_name": "Admin", "title": title, "doctype_name": doctype,
						"summary": summary, "icon": icon, "steps": "\n".join(steps),
						"shows": "Within a minute. No new release.", "sort_order": last + (i + 1) * 10,
						"enabled": 1}).insert(ignore_permissions=True)
	name = frappe.db.get_value("TOB Admin Guide", {"doctype_name": "TOB XP Mission"})
	if name:
		steps = frappe.db.get_value("TOB Admin Guide", name, "steps") or ""
		if "Opens in app" not in steps:
			frappe.db.set_value("TOB Admin Guide", name, "steps",
								(steps + "\n" if steps else "") + "Opens in app: the screen a tap on the mission opens (Auto picks it from Counts).")
