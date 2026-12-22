"""Explore → Bible tools move to Frappe (TOB Explore Tool) with the For you slide (TOB Explore Settings).
Fills the 24 tools the app had built in, only when the list is empty, so it never undoes an admin's edits."""

import frappe

# tool, name, slide, starter, activity kinds, XP categories
TOOLS = [
	("reading_plans", "Reading plans", "Daily", 1, "", "Reading plans"),
	("bible_search", "Search", "Daily", 1, "", ""),
	("ai_explore", "AI Explore", "Daily", 1, "ai", "AI Explore"),
	("songs", "Songs", "Daily", 1, "listen", ""),
	("prayers", "Prayers", "Daily", 0, "prayer", "Prayer"),
	("bible_notes", "Bible notes", "Daily", 0, "", ""),
	("devotions", "Devotions", "Daily", 1, "", "Devotionals"),
	("wallpapers", "Wallpapers", "Daily", 0, "share", "Sharing"),
	("commentary", "Commentary", "Study", 0, "", ""),
	("cross_refs", "Cross refs", "Study", 0, "", ""),
	("dictionary", "Dictionary", "Study", 0, "", ""),
	("topics", "Topics", "Study", 0, "", ""),
	("harmony", "Harmony", "Study", 0, "", ""),
	("strongs", "Strong's", "Study", 0, "", ""),
	("library", "Library", "Study", 0, "", ""),
	("life_of_jesus", "Life of Jesus", "Study", 0, "", ""),
	("people", "People", "Discover", 0, "", "Discover"),
	("map", "Map", "Discover", 0, "", ""),
	("timeline", "Timeline", "Discover", 0, "", ""),
	("themes", "Themes", "Discover", 0, "", ""),
	("memory_verses", "Memory verses", "Discover", 1, "memory", "Memory verses"),
	("games", "Games", "Discover", 1, "", "Games"),
	("places", "Places", "Discover", 0, "", ""),
	("quiz", "Quiz", "Discover", 0, "Quiz", "Quiz"),
]

TA = {
	"reading_plans": "வாசிப்புத் திட்டம்", "bible_search": "தேடல்", "ai_explore": "AI ஆய்வு", "songs": "பாடல்கள்",
	"prayers": "ஜெபங்கள்", "bible_notes": "குறிப்புகள்", "devotions": "தியானங்கள்", "wallpapers": "வால்பேப்பர்",
	"commentary": "விளக்கவுரை", "cross_refs": "இணை வசனங்கள்", "dictionary": "அகராதி", "topics": "தலைப்புகள்",
	"harmony": "சுவிசேஷ இணக்கம்", "strongs": "ஸ்ட்ராங்ஸ்", "library": "நூலகம்", "life_of_jesus": "இயேசுவின் வாழ்க்கை",
	"people": "நபர்கள்", "map": "வரைபடம்", "timeline": "காலவரிசை", "themes": "கருப்பொருள்கள்",
	"memory_verses": "மனப்பாட வசனங்கள்", "games": "விளையாட்டுகள்", "places": "இடங்கள்", "quiz": "வினாடி வினா",
}

GUIDES = [
	("Bible tools", "TOB Explore Tool", "Explore → Bible tools: names, slide, order, on/off", "grid",
	 ["Open a tool to change its Name, Slide or Order, or switch it off.", "Names in other languages: the Names table.",
	  "Starter: shown on For you to new members.", "Activity kinds and XP categories: what counts as using it.", "Click Save."]),
	("For you settings", "TOB Explore Settings", "The For you slide: how many, what to try, weights", "tune",
	 ["Tools on For you, Places for Try, Look back days.", "Weights: how much taps, activity and XP count.", "Click Save."]),
]


def execute():
	for name in ("tob_explore_tool_name", "tob_explore_tool", "tob_explore_settings"):
		frappe.reload_doc("truth_of_bible", "doctype", name)
	if not frappe.db.count("TOB Explore Tool"):
		orders = {}
		for tool, label, tab, starter, kinds, cats in TOOLS:
			orders[tab] = orders.get(tab, 0) + 10
			frappe.get_doc({"doctype": "TOB Explore Tool", "tool": tool, "label": label, "tab": tab,
							"sort_order": orders[tab], "enabled": 1, "starter": starter,
							"activity_kinds": kinds, "xp_categories": cats,
							"names": [{"language": "ta", "label": TA[tool]}] if tool in TA else []}).insert(ignore_permissions=True)
	s = frappe.get_doc("TOB Explore Settings")
	if not s.for_you_count:
		s.update({"for_you": 1, "for_you_count": 8, "try_count": 2, "look_back_days": 30, "min_uses": 5,
				  "weight_taps": 3, "weight_activity": 2, "weight_xp": 1})
		s.save(ignore_permissions=True)
	_guides()


def _guides():
	if not frappe.db.exists("DocType", "TOB Admin Guide"):
		return
	last = frappe.db.sql("select coalesce(max(sort_order), 0) from `tabTOB Admin Guide`")[0][0] or 0
	for i, (title, doctype, summary, icon, steps) in enumerate(GUIDES):
		if frappe.db.exists("TOB Admin Guide", {"doctype_name": doctype}):
			continue
		frappe.get_doc({"doctype": "TOB Admin Guide", "group_name": "Explore", "title": title, "doctype_name": doctype,
						"summary": summary, "icon": icon, "steps": "\n".join(steps),
						"shows": "Within a few minutes. No new release.", "sort_order": last + (i + 1) * 10,
						"enabled": 1}).insert(ignore_permissions=True)
