"""Walk with Jesus: real models everywhere, the shapes made in code only as the last choice.
- Birds and fish get their own limit (Most real birds and fish in one scene), so flocks of sheep never use up the birds.
- Higher limits (150 animals, 70 of one kind, 60 birds): on the journey map most sheep were still made in code.
- Goats, hens, oxen, cows, horses, chicks and fish are real too; a Forest island with wild animals (stag, deer, foxes,
  wolves, a husky, an alpaca) and its own number of trees.
- Real plants and stones scattered over the roads, the map and the films, with field walls of piled stones
  (Plants and stones on the land, %); more real trees per scene (24).
Values the admin changed are left alone; only the old starting values move up."""
import frappe

OLD_FIRST = "sheep, donkey, deer, dog, bird, olive, tree, rock"
NEW_FIRST = "sheep, donkey, deer, goat, dog, bird, hen, ox, cow, horse, whitehorse, chick, fish, stag, fox, wolf, husky, alpaca, pine, olive, tree, rock"
STEP = ("Real animals everywhere: the shapes made in code are only the last choice. Most real birds and fish in one scene (60) "
		"is counted on its own. Forest island turns the island of pines and wild animals (stag, deer, foxes, wolves, husky, alpaca) "
		"on or off; Trees on the forest island (24) is its own count. Camels stay made in code because no free model exists. Plants and stones on the land (%) sets how many bushes, flowers, "
		"stones and field walls are scattered over the roads, the map and the films (100 = normal).")


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_settings")
	S = "TOB Life Settings"
	for field, value in (("birds_max", 60), ("forest_on", 1), ("forest_trees", 24), ("dress_pct", 100)):
		if not frappe.db.exists("Singles", {"doctype": S, "field": field}):
			frappe.db.set_single_value(S, field, value)
	for field, old, new in (("models_max", 40, 150), ("models_each", 14, 70), ("trees_max", 8, 24), ("rocks_max", 40, 400)):
		if frappe.utils.cint(frappe.db.get_single_value(S, field)) == old:
			frappe.db.set_single_value(S, field, new)
	if (frappe.db.get_single_value(S, "models_first") or "").strip() == OLD_FIRST:
		frappe.db.set_single_value(S, "models_first", NEW_FIRST)
	if frappe.db.exists("DocType", "TOB Admin Guide"):
		g = frappe.db.get_value("TOB Admin Guide", {"doctype_name": S}, ["name", "steps"], as_dict=True)
		if g and STEP not in (g.steps or ""):
			steps = (g.steps or "").split("\n")
			steps.insert(max(0, len(steps) - 1), STEP)
			frappe.db.set_value("TOB Admin Guide", g.name, "steps", "\n".join(steps), update_modified=False)
	from truth_of_bible.life import engine
	engine.clear_cache()
