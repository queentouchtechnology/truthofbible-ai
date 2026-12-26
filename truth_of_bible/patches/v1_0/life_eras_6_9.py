"""Walk with Jesus: Eras VI-IX (levels 165-250) become playable, so all 250 levels can be played."""
import frappe

from truth_of_bible.life import seed


def execute():
	if frappe.db.get_value("TOB Life Event", "216", "refs") == "John 16:4":
		frappe.db.set_value("TOB Life Event", "216", "refs", "John 15:18-16:4", update_modified=False)
	for n in (6, 7, 8, 9):
		seed.fill_levels(f"levels_era{n}.json")
	from truth_of_bible.life import engine
	engine.clear_cache()
