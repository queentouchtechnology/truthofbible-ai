"""Walk with Jesus: a ship landing and a gate with a welcome banner at the start of the journey map. TOB Life Settings
gets Welcome banner on the journey map (Welcome to Jerusalem), with an Admin Guide step."""
import frappe

STEP = "Journey map start: Welcome banner on the journey map is the text on the gate where travellers come off the ship at the start of the road."


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_settings")
	if not frappe.db.exists("Singles", {"doctype": "TOB Life Settings", "field": "map_welcome"}):
		frappe.db.set_single_value("TOB Life Settings", "map_welcome", "Welcome to Jerusalem")
	if frappe.db.exists("DocType", "TOB Admin Guide"):
		g = frappe.db.get_value("TOB Admin Guide", {"doctype_name": "TOB Life Settings"}, ["name", "steps"], as_dict=True)
		if g and STEP not in (g.steps or ""):
			steps = (g.steps or "").split("\n")
			steps.insert(max(0, len(steps) - 1), STEP)
			frappe.db.set_value("TOB Admin Guide", g.name, "steps", "\n".join(steps), update_modified=False)
	from truth_of_bible.life import engine
	engine.clear_cache()
