"""Walk with Jesus: sounds (wind, birds, sea, town, campfires, animal calls) and soft music in the films, made on the
phone with no sound files. TOB Life Settings gets Sounds, Music in the films and Sound volume (on, on, 70), with an
Admin Guide step."""
import frappe

STEP = "Sounds: Sounds turns the scene sounds on or off for everyone (members can still mute with the speaker button). Music in the films plays soft harp music during each moment's film. Sound volume is 0-100 (70 is calm)."


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_settings")
	for field, value in (("sound_on", 1), ("music_on", 1), ("sound_volume", 70)):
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
