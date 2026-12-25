"""Walk with Jesus: Era IV (levels 68-108, miracles and parables) becomes playable, and every level and era can have a
Look (storm, sorrow, darkness at noon, dawn, festival and the times of day). Admin Guide steps for the Look fields."""
import frappe

from truth_of_bible.life import seed

STEPS = {
	"TOB Life Event": "Look: the feel of the level (Day, Evening, Night, Storm, Sorrow, Darkness at noon, Dawn, Heaven light, Festival). "
		"It sets the sky, light, weather and sounds of the level's road and of every film that has no time of its own.",
	"TOB Life Era": "Look on the journey map: the colour of the island while this era is shown (Sorrow grey, Dawn pink and gold).",
}


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_event")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_era")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_moment")
	seed.fill_levels("levels_era4.json")
	if frappe.db.exists("DocType", "TOB Admin Guide"):
		for dt, step in STEPS.items():
			g = frappe.db.get_value("TOB Admin Guide", {"doctype_name": dt}, ["name", "steps"], as_dict=True)
			if g and step not in (g.steps or ""):
				steps = (g.steps or "").split("\n")
				steps.insert(max(0, len(steps) - 1), step)
				frappe.db.set_value("TOB Admin Guide", g.name, "steps", "\n".join(steps), update_modified=False)
	from truth_of_bible.life import engine
	engine.clear_cache()
