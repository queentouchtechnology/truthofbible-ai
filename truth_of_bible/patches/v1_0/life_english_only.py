"""Walk with Jesus: English only (TOB Life Settings), turned on, so scenes, titles and name tags show in English for
everyone until an admin turns it off. Adds an Admin Guide step."""
import frappe

STEP = "Language: English only shows every Walk with Jesus scene, title, name tag and button in English, whatever the phone's language. Turn it off to use Tamil and other languages where a translation exists. Verses always come from the member's own Bible."


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_settings")
	if not frappe.db.exists("Singles", {"doctype": "TOB Life Settings", "field": "english_only"}):
		frappe.db.set_single_value("TOB Life Settings", "english_only", 1)
	if frappe.db.exists("DocType", "TOB Admin Guide"):
		g = frappe.db.get_value("TOB Admin Guide", {"doctype_name": "TOB Life Settings"}, ["name", "steps"], as_dict=True)
		if g and STEP not in (g.steps or ""):
			steps = (g.steps or "").split("\n")
			steps.insert(max(0, len(steps) - 1), STEP)
			frappe.db.set_value("TOB Admin Guide", g.name, "steps", "\n".join(steps), update_modified=False)
	from truth_of_bible.life import engine
	engine.clear_cache()
