"""Gate, the Bible game: its one event is kept in the cloud (TOB Activity Settings → Events), so the admin's activity
reports show what players do. Does nothing when an admin already has the row, or while the table is still empty."""

import frappe

EVENT = "gate_bible_game"


def execute():
	s = frappe.get_single("TOB Activity Settings")
	if not s.get("events") or any(r.event == EVENT for r in s.events):
		return
	s.append("events", {"event": EVENT, "record": 1, "show": 0, "kind": "Games"})
	s.save(ignore_permissions=True)
