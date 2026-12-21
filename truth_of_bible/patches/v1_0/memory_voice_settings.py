"""Memory verses: the voice marks and how long the microphone waits. Safe to run again:
only empty values are filled, so changes made in Frappe stay."""

import frappe


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_memory_verse_settings")
	s = frappe.get_doc("TOB Memory Verse Settings")
	new = {k: v for k, v in {"voice_pass_mark": 80, "from_memory_mark": 60, "voice_quiet_seconds": 45}.items() if not s.get(k)}
	if new:
		s.update(new)
		s.save(ignore_permissions=True)
