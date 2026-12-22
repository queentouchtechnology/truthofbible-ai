"""Every app event gets a row in TOB Activity Settings → Events: kept in the cloud or not, and whether the
member sees a line for it in their activity. Fills the table once with what the app sends today."""

import frappe

# event, keep in cloud, show to member, kind, line, tap opens, once a day
EVENTS = [
	("bible_search", 1, 1, "search", 'Searched "{query}"', "Bible search", 1),
	("verse_opened", 1, 0, "", "", "", 1),
	("ai_bible_qa", 1, 0, "ai", "", "", 1),
	("ai_verse_explanation", 1, 1, "ai", "Asked AI about {reference}", "AI Explore", 1),
	("quiz_started", 1, 0, "Quiz", "", "", 1),
	("quiz_completed", 1, 1, "Quiz", "Finished a quiz · {score}/{total}", "Quiz", 0),
	("bookmark_added", 1, 0, "saved", "", "", 1),
	("course_enrolled", 1, 1, "course", "Joined a course", "Bible School", 0),
	("prayer_topic_explored", 1, 0, "prayer", "", "", 1),
	("devotional_viewed", 1, 1, "devotional", "Read: {subject}", "Devotional", 1),
	("login_success", 1, 0, "", "", "", 0),
	("signup_success", 1, 0, "", "", "", 0),
	("donation_completed", 1, 0, "", "", "", 0),
	("notification_received", 1, 0, "", "", "", 0),
	("notification_tapped", 1, 0, "", "", "", 0),
	("app_session_ended", 1, 0, "", "", "", 0),
	("bible_place_viewed", 1, 1, "places", "Visited {title}", "Bible Places", 1),
	("bible_journey_started", 1, 1, "places", "Started the journey {title}", "Bible Places", 1),
	("bible_journey_completed", 1, 1, "places", "Finished the journey {title}", "Bible Places", 1),
	("church_finder_searched", 1, 1, "church", "Looked for churches nearby", "Church Finder", 1),
	("sunday_school_verse_submitted", 1, 0, "", "", "", 0),
	("sunday_school_goal_completed", 1, 0, "", "", "", 0),
	("sunday_school_points_redeemed", 1, 0, "", "", "", 0),
	("seller_apply_submitted", 1, 0, "", "", "", 0),
	("seller_product_submitted", 1, 0, "", "", "", 0),
	("seller_product_updated", 1, 0, "", "", "", 0),
	("seller_product_deleted", 1, 0, "", "", "", 0),
	("app_language_switched", 1, 0, "", "", "", 0),
	("translated_content_viewed", 1, 0, "", "", "", 0),
	("daily_verse_fallback_used", 1, 0, "", "", "", 0),
	("verse_popup_shown", 1, 0, "", "", "", 0),
	("verse_popup_turned_off", 1, 0, "", "", "", 0),
	("verse_wallpaper_set", 1, 0, "share", "", "", 1),
	("verse_image_saved", 1, 0, "share", "", "", 1),
	("verse_shared", 1, 0, "share", "", "", 1),
	("verse_read_chapter", 1, 0, "", "", "", 1),
	("verse_feature_opened", 1, 0, "", "", "", 1),
	("verse_wallpapers_opened", 1, 0, "", "", "", 1),
	# Sent by the app but dropped by the server until now.
	("explore_today_open", 1, 0, "", "", "", 1),
	("pray_action", 1, 0, "prayer", "", "", 0),
	# Every screen opened (new in app 1.4.2). Add rows like screen:Bible Places to show one.
	("screen_opened", 1, 0, "", "", "", 1),
]

# The app writes its own timeline line for these: a Frappe line too would show twice.
SHOWN_BY_APP = {"verse_opened", "verse_read_chapter", "bookmark_added", "quiz_started", "ai_bible_qa", "pray_action",
				"prayer_topic_explored", "verse_wallpaper_set", "verse_image_saved", "verse_shared"}

GUIDE = ("Activity events", "TOB Activity Settings", "Which app events are kept, and which show in members' activity",
		 "chart", ["Open TOB Activity Settings and scroll to Events.",
				   "Keep in cloud: stored in TOB User Activity Event for reports.",
				   "Show to member: adds a line to the Member timeline. Fill Kind, Line and Tap opens.",
				   "Rows marked Shown by the app already get a line from the app; they stay off.",
				   "Line: words in {curly brackets} come from the event, e.g. Searched \"{query}\".",
				   "A screen: add event screen:Name (e.g. screen:Bible Places).", "Click Save."])


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_activity_event_rule")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_activity_settings")
	s = frappe.get_doc("TOB Activity Settings")
	if not s.get("events"):
		for event, record, show, kind, title, opens, once in EVENTS:
			s.append("events", {"event": event, "record": record, "show": show, "kind": kind, "title": title,
								"opens": opens, "once_a_day": once})
	for row in s.get("events"):
		if row.event in SHOWN_BY_APP:
			row.shown_by_app = 1
			row.show = 0
	s.save(ignore_permissions=True)
	_guide()


def _guide():
	if not frappe.db.exists("DocType", "TOB Admin Guide"):
		return
	title, doctype, summary, icon, steps = GUIDE
	if frappe.db.exists("TOB Admin Guide", {"title": title}):
		return
	last = frappe.db.sql("select coalesce(max(sort_order), 0) from `tabTOB Admin Guide`")[0][0] or 0
	frappe.get_doc({"doctype": "TOB Admin Guide", "group_name": "Admin", "title": title, "doctype_name": doctype,
					"summary": summary, "icon": icon, "steps": "\n".join(steps),
					"shows": "Within a minute. No new release.", "sort_order": last + 10,
					"enabled": 1}).insert(ignore_permissions=True)
