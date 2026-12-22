"""First rows for TOB Admin Guide (the app's "Edit content in Frappe" screen). Only when there are none, so it
never undoes an admin's edits."""

import frappe

SOON = "Within a minute. No new release."
SINGLE = "Change what you need and click Save."
ADD = "Click + Add, fill it in and click Save."
EDIT = "To change one, open it from the list, change it and click Save."

ROWS = [
	# group, title, search for, short line, icon, steps
	("Share tab", "Share content", "TOB Social Content", "Promises, prayers, teachings, app features", "heart",
	 ["Click + Add.", "Pick the Content Type (Prayer, Promise, App Feature …).",
	  "Fill Title, Image Text and Caption. Add a Reference for a verse.",
	  "Add translations in the Translations table if you like.", "Tick Social Approved and click Save."]),
	("Share tab", "Kinds and words", "TOB Share Settings", "The kinds in What to share, captions, services", "settings",
	 ["Share Types: each kind's name, icon, order, on or off, and which Content Type it uses (several: split by commas).",
	  "Captions: the words that go with a post, per language.", "Platforms: the services Post for me offers.", SINGLE]),
	("Share tab", "Quizzes", "LMS Quiz", "Share Language and Hide from Share", "quiz",
	 ["Open a quiz from the list.", "Share Language: who sees it on the Share tab (en, ta …).",
	  "Tick Hide from Share to leave it out.", "Click Save."]),
	("Verse of the Day", "Backgrounds", "TOB Verse Background", "Pictures for the verse, wallpapers and posts", "image",
	 ["Click + Add.", "Upload the Image and pick the Theme and Text Position.", "Set Status to Active and click Save."]),
	("Verse of the Day", "Verses", "TOB Blessing Verse", "The verses the day's verse is picked from", "verse", [ADD, EDIT]),
	("Verse of the Day", "A day's verse", "TOB Verse of the Day", "Pin a verse or picture to a date", "book",
	 ["Open the date from the list, or click + Add for a new date.", "Pick the Blessing Verse and Background, then click Save."]),
	("Verse of the Day", "App feature lines", "TOB App Feature", "The feature line under the day's verse", "star", [ADD, EDIT]),
	("XP and memory verses", "XP rules", "TOB XP Rule", "What earns XP, how much, how often", "rule", [EDIT, ADD]),
	("XP and memory verses", "Daily missions", "TOB XP Mission", "The missions people get each day", "flag", [EDIT, ADD]),
	("XP and memory verses", "Badges", "TOB XP Badge", "Names, targets, groups and icons", "badge", [EDIT, ADD]),
	("XP and memory verses", "XP settings", "TOB XP Settings", "Mission XP, badge XP, level size", "tune", [SINGLE]),
	("XP and memory verses", "Memory verse collections", "TOB Memory Verse Collection", "Publish, order, icons", "collection", [EDIT, ADD]),
	("XP and memory verses", "Memory verses", "TOB Memory Verse", "References, parts and meanings", "verse", [ADD, EDIT]),
	("XP and memory verses", "Memory verse settings", "TOB Memory Verse Settings", "Pass marks per language, reviews, typing", "voice", [SINGLE]),
	("Festivals", "Festival looks", "TOB Festival Theme", "Dates, colours, on or off, moving scene", "festival",
	 [EDIT, "Each year's festival is its own row: copy last year's and change the dates."]),
	("Festivals", "Festival words", "TOB Festival Words", "Greetings and lines per language", "message", [EDIT, ADD]),
	("Listen", "Songs", "TOB Bible Songs", "Songs, words and audio", "music", [ADD, EDIT]),
	("Bible library", "Library settings", "TOB Library Settings", "Bibles and study tools people can download", "library", [SINGLE]),
	("Messages", "Notification words", "TOB Notification Template", "The words of each push message", "bell", [EDIT, ADD]),
	("Messages", "Encouragement", "TOB Encouragement Message", "Kind words on the Share tab and elsewhere", "message", [ADD, EDIT]),
	("Reading", "Reading plans", "TOB Reading Plan", "Plans and their days", "plan", [ADD, EDIT]),
	("Admin", "Analytics names", "TOB Analytics Settings", "Friendly names on the Analytics page", "chart", [SINGLE]),
	("Admin", "Edit content in Frappe", "TOB Admin Guide", "These rows and their steps", "settings",
	 [ADD, "Group puts it under a heading; Order sorts it.", "Steps: one per line."]),
]


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_admin_guide")
	if frappe.db.count("TOB Admin Guide"):
		return
	for i, (group, title, doctype, summary, icon, steps) in enumerate(ROWS):
		frappe.get_doc({"doctype": "TOB Admin Guide", "group_name": group, "title": title, "doctype_name": doctype,
						"summary": summary, "icon": icon, "steps": "\n".join(steps), "shows": SOON,
						"sort_order": (i + 1) * 10, "enabled": 1}).insert(ignore_permissions=True)
