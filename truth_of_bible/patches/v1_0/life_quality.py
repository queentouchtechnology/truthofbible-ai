"""Walk with Jesus: Picture quality (TOB Life Settings). Scenes and the map are drawn sharper (2 by default) and never drop
below 1 on slow phones, so people and words stay clear. Adds an Admin Guide step."""
import frappe

STEP = "Picture quality: Sharpness of roads and films and Sharpness of the map set how sharp the 3D scenes are drawn (1 = normal, 2 = sharp, 3 = sharpest; sharper uses more battery). Lowest sharpness on slow phones is how far the picture may drop when a phone is slow: 1 keeps people clear, 0.75 is smoother but blurry."


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_settings")
	for field, value in (("sharp_scene", 2), ("sharp_map", 2), ("sharp_min", 1)):
		if not frappe.db.exists("Singles", {"doctype": "TOB Life Settings", "field": field}):
			frappe.db.set_single_value("TOB Life Settings", field, value)
	if frappe.db.exists("DocType", "TOB Admin Guide"):
		g = frappe.db.get_value("TOB Admin Guide", {"doctype_name": "TOB Life Settings"}, ["name", "steps"], as_dict=True)
		if g and STEP not in (g.steps or ""):
			steps = (g.steps or "").split("\n")
			steps.insert(max(0, len(steps) - 1), STEP)
			frappe.db.set_value("TOB Admin Guide", g.name, "steps", "\n".join(steps), update_modified=False)
	from truth_of_bible.life import engine
	engine.clear_cache()
