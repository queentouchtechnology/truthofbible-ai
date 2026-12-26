"""App Health alerts and the update reminder's words: fills only the new settings, once."""

import frappe


def execute():
	for d in ("tob_app_problem", "tob_app_health_settings"):
		frappe.reload_doc("truth_of_bible", "doctype", d)
	if frappe.db.get_single_value("TOB App Health Settings", "alert_phones"):
		return
	s = frappe.get_single("TOB App Health Settings")
	names = [f.fieldname for f in s.meta.fields]
	for f in s.meta.fields[names.index("s2") :]:
		if f.default:
			s.set(f.fieldname, f.default)
	s.save(ignore_permissions=True)
