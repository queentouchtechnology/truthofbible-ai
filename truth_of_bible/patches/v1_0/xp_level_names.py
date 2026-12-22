"""Level names move from code into TOB XP Settings → Level Names, and levels get bigger (Level Step 50 → 300:
the most active people had passed level 30). Only fills an empty table and only changes the old step."""

import frappe

NAMES = [(1, "Seeker", "ta | தேடுபவர்"), (3, "Disciple", "ta | சீஷன்"), (5, "Scholar", "ta | கல்விமான்"),
		 (8, "Teacher", "ta | போதகர்"), (12, "Elder", "ta | மூப்பர்")]


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_xp_level_name")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_xp_settings")
	s = frappe.get_doc("TOB XP Settings")
	if not s.get("level_names"):
		for start, name, other in NAMES:
			s.append("level_names", {"from_level": start, "level_name": name, "other_names": other})
	if (s.level_step or 50) == 50:
		s.level_step = 300
	s.save(ignore_permissions=True)
