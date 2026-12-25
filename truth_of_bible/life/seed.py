"""First content for Walk with Jesus: the 250 Gospel harmony events (harmony.json), the eras, Era I's 15 playable levels
with their films (levels_era1.json) and the Bible names in English and Tamil. Fills only what is missing, so it never
undoes an admin's edits."""

import json
from pathlib import Path

import frappe

HERE = Path(__file__).resolve().parent

ERAS = [
	# era, numeral, first, last, English title, line, Tamil title, line
	(1, "I", 1, 15, "Birth and early years", "From the promise to the boy in the temple",
	 "பிறப்பும் இளமையும்", "வாக்குத்தத்தம் முதல் தேவாலயத்திலிருந்த சிறுவன் வரை"),
	(2, "II", 16, 31, "The way is prepared", "John, the baptism and the first disciples",
	 "வழி ஆயத்தமாகிறது", "யோவான், ஞானஸ்நானம், முதல் சீஷர்கள்"),
	(3, "III", 32, 67, "Ministry in Galilee", "Calling, healing and the Sermon on the Mount",
	 "கலிலேயாவில் ஊழியம்", "அழைப்பு, சுகமாக்குதல், மலைப்பிரசங்கம்"),
	(4, "IV", 68, 108, "Miracles and parables", "Faith, the four soils and bread for thousands",
	 "அற்புதங்களும் உவமைகளும்", "விசுவாசம், நான்கு நிலங்கள், ஆயிரக்கணக்கானோருக்கு அப்பம்"),
	(5, "V", 109, 164, "On the way to Jerusalem", "Who is Jesus? The good shepherd and the lost son",
	 "எருசலேமை நோக்கி", "இயேசு யார்? நல்ல மேய்ப்பர், காணாமற்போன குமாரன்"),
	(6, "VI", 165, 182, "The last journey", "Lazarus, the children and Zacchaeus",
	 "கடைசிப் பயணம்", "லாசரு, பிள்ளைகள், சகேயு"),
	(7, "VII", 183, 222, "The last week", "The King on a donkey and the Last Supper",
	 "கடைசி வாரம்", "கழுதையின்மேல் ராஜா, கடைசி இராப்போஜனம்"),
	(8, "VIII", 223, 238, "The cross", "The garden, the trials, the cross and the tomb",
	 "சிலுவை", "தோட்டம், விசாரணைகள், சிலுவை, கல்லறை"),
	(9, "IX", 239, 250, "He is risen", "From the empty tomb to the ascension",
	 "அவர் உயிர்த்தெழுந்தார்", "வெறுமையான கல்லறை முதல் பரமேறுதல் வரை"),
]

TITLES_TA = {
	1: "லூக்கா எழுதிய நோக்கம்", 2: "வார்த்தை மாம்சமானார்", 3: "இயேசுவின் வம்சவரலாறு",
	4: "யோவானின் பிறப்பைத் தூதன் சகரியாவுக்கு அறிவிக்கிறான்", 5: "இயேசுவின் பிறப்பைத் தூதன் மரியாளுக்கு அறிவிக்கிறான்",
	6: "மரியாள் எலிசபெத்தைச் சந்திக்கிறாள்", 7: "யோவான் ஸ்நானகன் பிறக்கிறான்", 8: "தூதன் யோசேப்புக்குத் தோன்றுகிறான்",
	9: "இயேசு பெத்லகேமில் பிறக்கிறார்", 10: "மேய்ப்பர்கள் இயேசுவைக் காண வருகிறார்கள்",
	11: "மரியாளும் யோசேப்பும் இயேசுவைத் தேவாலயத்துக்குக் கொண்டுவருகிறார்கள்", 12: "கிழக்கிலிருந்து சாஸ்திரிகள் வருகிறார்கள்",
	13: "எகிப்துக்குத் தப்பிப்போகுதல்", 14: "நாசரேத்துக்குத் திரும்புதல்", 15: "இயேசு போதகர்களுடன் பேசுகிறார்",
}

# A landmark on the journey map for the levels still to come, from the harmony group.
GROUP_MARK = [
	("Temple", "temple"), ("Baptism", "river"), ("John the Baptist", "river"), ("Temptation", "tent"),
	("Sermon", "hill"), ("Teaching", "hill"), ("Parables", "field"), ("Transfiguration", "hill"), ("Miracles", "village"),
	("Prayer", "garden"), ("Resurrection", "garden"), ("Ascension", "hill"), ("Commission", "hill"), ("Passover", "house"),
	("Last Supper", "house"), ("Trial", "palace"), ("Crucifixion", "hill"), ("Burial", "garden"),
]


def _mark(group: str) -> str:
	return next((m for k, m in GROUP_MARK if k.lower() in (group or "").lower()), "village")


def _ids(v: list) -> str:
	return ",".join(str(i + 1) for i in v)


def _film(f: dict) -> str:
	return json.dumps(f, ensure_ascii=False, separators=(",", ":"))


def level_fields(l: dict) -> dict:
	"""What a playable level stores on its TOB Life Event: the road, the order and match games, the moments with films."""
	return {
		"road": _film(l["road"]), "order_list": _ids(l["order"]), "match_list": _ids(l["match"]),
		"moments": [{"reference": m["ref"], "name_key": m.get("name") or None, "place_key": m.get("place") or None,
					 "pin": m.get("pin") or "", "fly": m.get("fly") or "", "read_also": m.get("also") or "",
					 "at": ",".join(str(x) for x in m["at"]) if isinstance(m.get("at"), list) else (m.get("at") or ""),
					 "film": _film(m["film"])} for m in l["moments"]],
	}


def level_files() -> list[dict]:
	return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(HERE.glob("levels_era*.json"))]


def add_names(names: dict) -> None:
	for key, (kind, en, ta) in names.items():
		if not frappe.db.exists("TOB Bible Name", key):
			frappe.get_doc({"doctype": "TOB Bible Name", "key": key, "label": en, "kind": kind,
							"translations": [{"language": "ta", "field": "name", "text": ta}]}).insert(ignore_permissions=True)


LOOK_LABEL = {"day": "Day", "dusk": "Evening", "night": "Night", "storm": "Storm", "sorrow": "Sorrow", "darkness": "Darkness at noon", "dawn": "Dawn", "heaven": "Heaven light", "festival": "Festival"}
ERA_LOOKS = {4: "Day", 5: "Day", 6: "Evening", 7: "Day", 8: "Sorrow", 9: "Dawn"}


def fill_levels(file_name: str) -> None:
	"""Makes the levels in one levels_era*.json playable: names, then each level with no moments yet gets its road, games,
	moments, look and Tamil title. Levels an admin has already filled are left as they are."""
	path = HERE / file_name
	if not path.exists():
		return
	data = json.loads(path.read_text(encoding="utf-8"))
	add_names(data["names"])
	titles = data.get("titles_ta") or {}
	for l in data["levels"]:
		name = str(l["level"])
		if not frappe.db.exists("TOB Life Event", name):
			continue
		doc = frappe.get_doc("TOB Life Event", name)
		if doc.moments:
			continue
		doc.update(level_fields(l))
		doc.enabled = 1
		marks = (doc.meta.get_field("map_mark").options or "").split("\n")
		if l.get("mark") in marks:
			doc.map_mark = l["mark"]
		if l.get("look") and not doc.get("look"):
			doc.look = LOOK_LABEL.get(l["look"], "")
		ta = titles.get(name)
		if ta and not any(t.language == "ta" and t.field == "title" for t in doc.translations):
			doc.append("translations", {"language": "ta", "field": "title", "text": ta})
		doc.save(ignore_permissions=True)
	for era, look in ERA_LOOKS.items():
		if frappe.db.exists("TOB Life Era", str(era)) and not frappe.db.get_value("TOB Life Era", str(era), "look"):
			frappe.db.set_value("TOB Life Era", str(era), "look", look, update_modified=False)


def run() -> None:
	files = level_files()
	harmony = json.loads((HERE / "harmony.json").read_text(encoding="utf-8"))
	titles_ta = dict(TITLES_TA)
	for f in files:
		add_names(f["names"])
		titles_ta.update({int(k): v for k, v in (f.get("titles_ta") or {}).items()})

	for era, numeral, first, last, title, line, title_ta, line_ta in ERAS:
		if not frappe.db.exists("TOB Life Era", str(era)):
			frappe.get_doc({"doctype": "TOB Life Era", "era": era, "numeral": numeral, "title": title, "line": line,
							"first_level": first, "last_level": last,
							"translations": [{"language": "ta", "field": "title", "text": title_ta},
											 {"language": "ta", "field": "line", "text": line_ta}]}).insert(ignore_permissions=True)

	playable = {l["level"]: l for f in files for l in f["levels"]}
	for n, title, refs, group in harmony:
		if frappe.db.exists("TOB Life Event", str(n)):
			continue
		l = playable.get(n)
		doc = {"doctype": "TOB Life Event", "level": n, "title": title, "refs": refs, "harmony_group": group,
			   "enabled": 1 if l else 0, "map_mark": (l or {}).get("mark") or _mark(group),
			   "map_route": (l or {}).get("route") or "", "map_way": (l or {}).get("way") or "", "map_side": (l or {}).get("side") or "",
			   "translations": [{"language": "ta", "field": "title", "text": titles_ta[n]}] if n in titles_ta else []}
		if l:
			doc.update(level_fields(l))
		frappe.get_doc(doc).insert(ignore_permissions=True)
