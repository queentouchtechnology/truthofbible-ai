"""TOB Analytics Settings with its first friendly names. Safe to run again: it only
fills an empty list, so changes made in Frappe stay."""

import frappe

E, P = "Event", "Page"
NAMES = [
	(E, "verse_opened", "Verse opened", "book"), (E, "app_session_ended", "App session", "play"),
	(E, "notification_receive", "Notification received", "bell"), (E, "notification_received", "Notification received", "bell"),
	(E, "notification_foreground", "Notification shown in the app", "bell"), (E, "notification_dismiss", "Notification closed", "bell"),
	(E, "notification_open", "Notification opened", "bell"), (E, "notification_tapped", "Notification opened", "bell"),
	(E, "first_open", "First time in the app", "star"), (E, "app_remove", "App removed", "phone"),
	(E, "app_update", "App updated", "phone"), (E, "os_update", "Phone updated", "phone"),
	(E, "verse_popup_shown", "Verse of the Day shown", "book"), (E, "verse_popup_turned_off", "Verse of the Day turned off", "book"),
	(E, "verse_wallpapers_opened", "Verse wallpapers opened", "image"), (E, "verse_wallpaper_set", "Verse wallpaper set", "image"),
	(E, "verse_image_saved", "Verse picture saved", "image"), (E, "verse_shared", "Verse shared", "share"),
	(E, "verse_feature_opened", "Feature opened from the verse", "star"), (E, "verse_read_chapter", "Chapter opened from the verse", "book"),
	(E, "quiz_started", "Quiz started", "star"), (E, "quiz_completed", "Quiz finished", "star"),
	(E, "explore_today_open", "Explore opened", "search"), (E, "devotional_viewed", "Devotional read", "home"),
	(E, "blog_reading", "Article read", "page"), (E, "pray_action", "Prayed", "heart"),
	(E, "prayer_topic_explored", "Prayer topic opened", "heart"), (E, "bookmark_added", "Bookmark saved", "book"),
	(E, "bible_search", "Bible searched", "search"), (E, "ai_verse_explanation", "Verse explained", "ai"),
	(E, "ai_bible_qa", "Question asked to Bible AI", "ai"), (E, "app_language_switched", "App language changed", "list"),
	(E, "bible_place_viewed", "Bible place opened", "page"), (E, "login_success", "Signed in", "person"),
	(E, "signup_success", "Account created", "person"), (E, "donation_completed", "Donation given", "heart"),
	(P, "/", "Home page", "home"), (P, "/bible", "Bible home", "book"), (P, "/bible/compare", "Compare Bibles", "book"),
	(P, "/bible/read", "Read the Bible", "book"), (P, "/bible/search", "Bible search", "search"),
	(P, "/bible/present", "Bible on the big screen", "image"), (P, "/bible/life-of-jesus", "Life of Jesus", "book"),
	(P, "/app-features", "App features", "phone"), (P, "/ministry", "Ministry", "heart"), (P, "/about-us", "About us", "person"),
	(P, "/blog", "Blog", "page"), (P, "/contact", "Contact", "person"),
]
# Google's own bookkeeping, and Sunday School, which has closed.
HIDDEN = ("screen_view", "user_engagement", "session_start", "sunday_school_verse_submitted", "sunday_school_goal_completed", "sunday_school_points_redeemed")


def execute():
	for d in ("tob_analytics_name", "tob_analytics_settings"):
		frappe.reload_doc("truth_of_bible", "doctype", d)
	s = frappe.get_single("TOB Analytics Settings")
	if s.names:
		return
	for f in s.meta.fields:
		if f.default and f.fieldtype in ("Data", "Int") and not s.get(f.fieldname):
			s.set(f.fieldname, f.default)
	for kind, match, shown, icon in NAMES:
		s.append("names", {"kind": kind, "match": match, "shown_name": shown, "icon": icon})
	for match in HIDDEN:
		s.append("names", {"kind": E, "match": match, "hidden": 1})
	s.save(ignore_permissions=True)
