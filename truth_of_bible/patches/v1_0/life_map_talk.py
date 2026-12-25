"""Walk with Jesus: people on the journey map talk about their stop's verses. Adds Verses people talk about on the map
(TOB Life Event) and People on the map talk about the verses (TOB Life Settings, turned on), with Admin Guide steps."""
import frappe

RETURN = "Acts 1:11; John 14:3; Matthew 24:30-31; 1 Thessalonians 4:16-17; Revelation 22:12; Revelation 22:20; Titus 2:13"
STEPS = {
	"TOB Life Event": "Journey map talk: Verses people talk about on the map lists the verses (; between) that people near this stop say when the member comes close. Empty uses the Gospel passages.",
	"TOB Life Settings": "Journey map: People on the map talk about the verses turns the talking on or off for everyone. Verses about Jesus coming back are what some groups (and the watchers on the Mount of Olives) talk about.",
}


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_event")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_settings")
	if frappe.db.get_single_value("TOB Life Settings", "map_talks") is None or not frappe.db.exists("Singles", {"doctype": "TOB Life Settings", "field": "map_talks"}):
		frappe.db.set_single_value("TOB Life Settings", "map_talks", 1)
	if not frappe.db.exists("Singles", {"doctype": "TOB Life Settings", "field": "map_return"}):
		frappe.db.set_single_value("TOB Life Settings", "map_return", RETURN)
	if frappe.db.exists("DocType", "TOB Admin Guide"):
		for dt, step in STEPS.items():
			g = frappe.db.get_value("TOB Admin Guide", {"doctype_name": dt}, ["name", "steps"], as_dict=True)
			if g and step not in (g.steps or ""):
				steps = (g.steps or "").split("\n")
				steps.insert(max(0, len(steps) - 1), step)
				frappe.db.set_value("TOB Admin Guide", g.name, "steps", "\n".join(steps), update_modified=False)
	from truth_of_bible.life import engine
	engine.clear_cache()
