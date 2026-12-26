"""App Health: the Server and Play Console pages. Fills only the new settings, once."""

import frappe


def execute():
	for d in ("tob_service", "tob_service_event", "tob_app_health_settings"):
		frappe.reload_doc("truth_of_bible", "doctype", d)
	if frappe.db.get_single_value("TOB App Health Settings", "disk_percent"):
		return
	s = frappe.get_single("TOB App Health Settings")
	for name in ("alert_service", "service_slow_times", "disk_percent", "backup_hours", "alert_play", "play_crash_limit", "play_freeze_limit"):
		s.set(name, s.meta.get_field(name).default)
	s.save(ignore_permissions=True)
