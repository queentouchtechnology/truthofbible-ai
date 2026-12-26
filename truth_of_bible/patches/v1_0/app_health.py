"""App Health: phone reports and their settings. Safe to run again: only empty settings are filled."""

import frappe


def execute():
	for d in ("tob_app_phone", "tob_app_problem_phone", "tob_app_problem", "tob_app_report", "tob_app_health_settings"):
		frappe.reload_doc("truth_of_bible", "doctype", d)
	if frappe.db.get_single_value("TOB App Health Settings", "help_after"):
		return
	s = frappe.get_single("TOB App Health Settings")
	for f in s.meta.fields:
		if f.default and f.fieldtype in ("Data", "Int", "Check"):
			s.set(f.fieldname, f.default)
	s.save(ignore_permissions=True)
