"""Festival strip and page: the day itself for the festivals already in the list, and the buttons' words in English
and Tamil. Fills only what is empty, so nothing an admin set is changed."""

import frappe

DAYS = {"Christmas": (12, 25), "New Year": (1, 1)}

LABELS_TA = {
	"Advent": "திருவருகைக் காலம்", "Christmas": "கிறிஸ்துமஸ்", "New Year": "புத்தாண்டு",
	"Palm Sunday": "குருத்தோலை ஞாயிறு", "Good Friday": "புனித வெள்ளி", "Easter": "உயிர்த்தெழுதல்",
	"Ascension": "பரமேறுதல்", "Pentecost": "பெந்தெகொஸ்தே", "Harvest Thanksgiving": "அறுவடைப் பண்டிகை",
}

WORDS = [
	{"language": "en", "read": "Read", "share": "Share", "hide": "Hide until the next festival",
		"hidden": "Hidden until the next festival", "undo": "Undo", "tap_to_continue": "Tap to continue", "week": "Week {0}"},
	{"language": "ta", "read": "வாசிக்க", "share": "பகிர", "hide": "அடுத்த பண்டிகை வரை மறைக்க",
		"hidden": "அடுத்த பண்டிகை வரை மறைக்கப்பட்டது", "undo": "திரும்பக் காட்டு", "tap_to_continue": "தொடர தொடவும்",
		"week": "வாரம் {0}"},
]


def execute():
	# Patches run before the doctype sync, so the new tables and fields have to be loaded here first.
	for doctype in ("tob_festival_text", "tob_festival_words", "tob_festival_theme", "tob_website_settings"):
		frappe.reload_doc("truth_of_bible", "doctype", doctype)

	for r in frappe.get_all("TOB Festival Theme", fields=["name", "scene", "start", "end", "festival_day", "label", "label_ta"]):
		values = {}
		if not r.festival_day and r.scene != "Advent":
			day = r.start.date()
			if r.scene in DAYS:
				month, date = DAYS[r.scene]
				day = next((d for d in (r.start.date().replace(month=month, day=date), r.end.date().replace(month=month, day=date))
					if r.start.date() <= d <= r.end.date()), None)
			if day:
				values["festival_day"] = day
		if not r.label:
			values["label"] = r.scene
		if not r.label_ta and LABELS_TA.get(r.scene):
			values["label_ta"] = LABELS_TA[r.scene]
		if values:
			frappe.db.set_value("TOB Festival Theme", r.name, values)

	settings = frappe.get_single("TOB Website Settings")
	if not settings.get("festival_words"):
		for row in WORDS:
			if frappe.db.exists("Language", row["language"]):
				settings.append("festival_words", row)
	settings.festival_days_ahead = settings.festival_days_ahead or 60
	settings.festival_intro_seconds = settings.festival_intro_seconds or 6
	settings.flags.ignore_permissions = True
	settings.flags.ignore_mandatory = True
	settings.save()
