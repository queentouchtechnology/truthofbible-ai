"""Walk with Jesus: people on the journey map hold a real conversation instead of one verse in a bubble.
One person starts the story with a verse (in the member's own Bible), the others react ("Really? Then what happened?")
and carry it on verse after verse. The lines around the verses go in What people say around the verses."""
import frappe

STEP = ("What people say around the verses: the lines people on the journey map say around the verses, one per line, "
		"starting with first: (before the first verse), next: (before the next ones), reply: (short reactions) or end: "
		"(after the last verse). The verses always come from the member's own Bible; these lines follow English only.")


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_settings")
	S = "TOB Life Settings"
	if not (frappe.db.get_single_value(S, "talk_lines") or "").strip():
		default = next((f.default for f in frappe.get_meta(S).fields if f.fieldname == "talk_lines"), "")
		frappe.db.set_single_value(S, "talk_lines", default or "")
	if frappe.db.exists("DocType", "TOB Admin Guide"):
		g = frappe.db.get_value("TOB Admin Guide", {"doctype_name": S}, ["name", "steps"], as_dict=True)
		if g and STEP not in (g.steps or ""):
			steps = (g.steps or "").split("\n")
			steps.insert(max(0, len(steps) - 1), STEP)
			frappe.db.set_value("TOB Admin Guide", g.name, "steps", "\n".join(steps), update_modified=False)
	from truth_of_bible.life import engine
	engine.clear_cache()
