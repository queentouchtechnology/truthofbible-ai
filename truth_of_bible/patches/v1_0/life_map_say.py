"""Walk with Jesus: people on the map talk in their own words. Each Life Event gets What people say on the map (one line
per verse, from life/map_say.json, only where empty), TOB Life Settings gets How people talk (Their own words) and What
people say about Jesus coming back. Five events had refs the verse finder could not read (Luke 3:19,20 and the like,
John 211-14); they become ranges. Admin Guide steps for both."""
import json
from pathlib import Path

import frappe

FIX = {26: ("Luke 3:19,20", "Luke 3:19-20"), 54: ("Matthew 5:31,32", "Matthew 5:31-32"), 65: ("Matthew 7:13,14", "Matthew 7:13-14"),
	   85: ("Matthew 13:45,46", "Matthew 13:45-46"), 246: ("John 211-14", "John 21:1-14")}
STEPS = {
	"TOB Life Event": "What people say on the map: the people's own words near this stop, one line per verse: reference, colon, "
		"then the words, like Luke 1:1: [tell] So many people have written this down. A mood in brackets sets the face. "
		"The member sees the verse itself on a card from their own Bible.",
	"TOB Life Settings": "How people talk: Their own words uses What people say on the map from each Life Event (and What people say "
		"about Jesus coming back here); Bible verses uses only the short lines in What people say around the verses.",
}


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_event")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_settings")
	data = json.loads((Path(frappe.get_app_path("truth_of_bible")) / "life" / "map_say.json").read_text(encoding="utf-8"))
	for n, (old, new) in FIX.items():
		name = frappe.db.get_value("TOB Life Event", {"level": n}, "name")
		if name and (frappe.db.get_value("TOB Life Event", name, "refs") or "").strip() == old:
			frappe.db.set_value("TOB Life Event", name, "refs", new, update_modified=False)
	for r in frappe.get_all("TOB Life Event", fields=["name", "level", "map_say"]):
		text = data["events"].get(str(r.level))
		if text and not (r.map_say or "").strip():
			frappe.db.set_value("TOB Life Event", r.name, "map_say", text, update_modified=False)
	S = "TOB Life Settings"
	if not frappe.db.get_single_value(S, "talk_mode"):
		frappe.db.set_single_value(S, "talk_mode", "Their own words")
	if not (frappe.db.get_single_value(S, "map_return_say") or "").strip():
		frappe.db.set_single_value(S, "map_return_say", data["ret"])
	if frappe.db.exists("DocType", "TOB Admin Guide"):
		for dt, step in STEPS.items():
			g = frappe.db.get_value("TOB Admin Guide", {"doctype_name": dt}, ["name", "steps"], as_dict=True)
			if g and step not in (g.steps or ""):
				steps = (g.steps or "").split("\n")
				steps.insert(max(0, len(steps) - 1), step)
				frappe.db.set_value("TOB Admin Guide", g.name, "steps", "\n".join(steps), update_modified=False)
	from truth_of_bible.life import engine
	engine.clear_cache()
