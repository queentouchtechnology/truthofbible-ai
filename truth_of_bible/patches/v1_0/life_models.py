"""Walk with Jesus: real 3D animals, trees and rocks (free CC0 models by Quaternius) in place of the shapes made in code.
TOB Life Settings gets a Real animals and plants section (on/off and limits per scene), with an Admin Guide step."""
import frappe

STEP = ("Real animals and plants: Real 3D animals turns the real sheep, donkeys, deer, dogs and birds on or off. "
		"Most real animals in one scene (40) and Most of one kind (14) keep phones smooth; animals past them stay made in code. "
		"Real trees and rocks does the same for olive trees, shade trees and rocks (8 trees of each kind, 40 rocks). "
		"Load these first lists what loads before the map or a level opens, and Wait for them at most (3 seconds) is how long a scene waits for them.")

DEFAULTS = (("models_on", 1), ("models_max", 40), ("models_each", 14), ("plants_on", 1), ("trees_max", 8), ("rocks_max", 40),
			("models_first", "sheep, donkey, deer, dog, bird, olive, tree, rock"), ("models_wait", 3))


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_settings")
	for field, value in DEFAULTS:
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
