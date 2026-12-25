"""Walk with Jesus: Era III (levels 32-67, ministry in Galilee) becomes playable. Adds the Bible names, and fills each
level that has no moments yet with its road, games and moments (levels_era3.json), turns it on and adds its Tamil title.
Levels an admin has already filled are left as they are."""
import json

import frappe

from truth_of_bible.life import seed


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_moment")
	path = seed.HERE / "levels_era3.json"
	if not path.exists():
		return
	data = json.loads(path.read_text(encoding="utf-8"))
	seed.add_names(data["names"])
	titles = data.get("titles_ta") or {}
	for l in data["levels"]:
		name = str(l["level"])
		if not frappe.db.exists("TOB Life Event", name):
			continue
		doc = frappe.get_doc("TOB Life Event", name)
		if doc.moments:
			continue
		doc.update(seed.level_fields(l))
		doc.enabled = 1
		doc.map_mark = l.get("mark") or doc.map_mark
		ta = titles.get(name)
		if ta and not any(t.language == "ta" and t.field == "title" for t in doc.translations):
			doc.append("translations", {"language": "ta", "field": "title", "text": ta})
		doc.save(ignore_permissions=True)
	from truth_of_bible.life import engine
	engine.clear_cache()
