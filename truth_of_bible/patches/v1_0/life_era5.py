"""Walk with Jesus: Era V (levels 109-164, on the way to Jerusalem) becomes playable."""
import frappe

from truth_of_bible.life import seed


def execute():
	if frappe.db.get_value("TOB Life Event", "125", "refs") == "John 8:11":
		frappe.db.set_value("TOB Life Event", "125", "refs", "John 7:53-8:11", update_modified=False)
	seed.fill_levels("levels_era5.json")
	from truth_of_bible.life import engine
	engine.clear_cache()
