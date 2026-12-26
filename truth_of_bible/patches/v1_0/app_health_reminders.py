"""App Health: automatic update reminders. Fills only the new settings, once; sending stays off."""

import frappe


def execute():
	for d in ("tob_app_update_message", "tob_app_update_reminder", "tob_app_health_settings"):
		frappe.reload_doc("truth_of_bible", "doctype", d)
	if frappe.db.get_single_value("TOB App Health Settings", "auto_max"):
		return
	s = frappe.get_single("TOB App Health Settings")
	for f in s.meta.fields:
		if f.fieldname.startswith("auto_") and f.default:
			s.set(f.fieldname, f.default)
	s.save(ignore_permissions=True)
