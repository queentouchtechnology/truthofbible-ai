"""Walk with Jesus: the doctypes, first settings, the 250 levels (Era I playable), Bible names, XP rules, the app feature
row and the Admin Guide rows. Fills only what is missing, so it never undoes an admin's edits."""

import frappe

GUIDES = [
	("Walk with Jesus settings", "TOB Life Settings", "Scores, reviews and the 3D scene files", "tune",
	 ["Score that opens the next level, points for Order, Match and Retell.", "Review after (days): like 1,3,7.",
	  "Scene files: keep Use the scene files that come with the server on, unless you upload your own zip.", "Click Save."]),
	("Walk with Jesus levels", "TOB Life Event", "Each Gospel event: title, road, moments and films", "map",
	 ["Open a level. Playable on, with moments, lets members play it.", "Moments: the verse (in English, like Luke 2:7), name tag, place and film.",
	  "Order stage and Match stage: moment numbers like 3,5,1,4,2, or empty to shuffle.",
	  "Title in other languages: the Other languages table.", "Click Save."]),
	("Walk with Jesus eras", "TOB Life Era", "The parts of the journey map", "plan",
	 ["Title, line and the first and last level.", "Other languages: a row for title and one for line.", "Click Save."]),
	("Bible names", "TOB Bible Name", "Name tags in the films, in each language", "book",
	 ["Name in English, then a row for each language: What = name.", "A language with no row shows no tag.", "Click Save."]),
]


def execute():
	for name in ("tob_life_translation", "tob_life_settings", "tob_life_era", "tob_life_moment", "tob_life_event",
				 "tob_bible_name", "tob_life_progress", "tob_xp_rule"):
		frappe.reload_doc("truth_of_bible", "doctype", name)

	s = frappe.get_doc("TOB Life Settings")
	if not s.unlock_score:
		s.update({"enabled": 1, "unlock_score": 80, "order_points": 30, "order_slip": 6, "match_points": 35,
				  "retell_points": 35, "retell_slip": 7, "review_days": "1,3,7", "review_questions": 3, "use_built_in": 1})
		s.save(ignore_permissions=True)

	from truth_of_bible.life import seed

	seed.run()

	from truth_of_bible.xp import engine

	engine.seed()

	if frappe.db.exists("DocType", "TOB App Feature") and not frappe.db.exists("TOB App Feature", "Walk with Jesus"):
		frappe.get_doc({"doctype": "TOB App Feature", "title": "Walk with Jesus", "enabled": 1, "show_in_verse_popup": 0,
						"sort_order": 100, "app_route": "/walkWithJesus",
						"feature_line": "Walk with Jesus through the Gospels, one moment at a time",
						"feature_line_ta": "சுவிசேஷங்களில் இயேசுவோடு நடங்கள், ஒவ்வொரு நிகழ்வாக"}).insert(ignore_permissions=True)
	_guides()


def _guides():
	if not frappe.db.exists("DocType", "TOB Admin Guide"):
		return
	last = frappe.db.sql("select coalesce(max(sort_order), 0) from `tabTOB Admin Guide`")[0][0] or 0
	for i, (title, doctype, summary, icon, steps) in enumerate(GUIDES):
		if frappe.db.exists("TOB Admin Guide", {"doctype_name": doctype}):
			continue
		frappe.get_doc({"doctype": "TOB Admin Guide", "group_name": "Walk with Jesus", "title": title, "doctype_name": doctype,
						"summary": summary, "icon": icon, "steps": "\n".join(steps),
						"shows": "Within a few minutes. No new release.", "sort_order": last + (i + 1) * 10,
						"enabled": 1}).insert(ignore_permissions=True)
