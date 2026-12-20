"""App-wide XP and memory verses for everyone (Sunday School is closing).

1. Every existing XP row gets its category, so the leaderboard tabs count
   what users earned before (games, Bible Battle, reading plans, missions,
   badges).
2. Sunday School's memory verses are copied (never moved or deleted) into
   the new memory verses: one Draft collection per Sunday School course, so
   nothing is shown to everyone until an admin publishes it. Parts to
   learn, meanings and their translations come along. Anyone whose verse
   was Verified by a teacher keeps it as learned, first review in a week.

Safe to run again: copies are found by their source verse and skipped.
"""

import frappe
from frappe.utils import add_days, getdate, nowdate

OLD_VERSE = "TOB Sunday School Memory Verse"
OLD_DONE = "TOB Sunday School Verse Completion"


def execute():
	for doctype in ("TOB XP Rule", "TOB XP Mission", "TOB XP Badge", "TOB XP Settings", "TOB Memory Verse Settings",
					"TOB Memory Verse Pass Mark", "TOB Memory Verse Collection", "TOB Memory Verse", "TOB Memory Verse Progress"):
		frappe.reload_doc("truth_of_bible", "doctype", doctype.lower().replace(" ", "_"))
	frappe.reload_doc("truth_of_bible", "doctype", "tob_game_xp_ledger")
	_backfill_categories()
	_defaults()
	if frappe.db.table_exists(OLD_VERSE):
		_copy_sunday_school_verses()


def _backfill_categories():
	from truth_of_bible.games.arcade.rounds import GAMES

	games = tuple(GAMES) + ("battle",)
	frappe.db.sql("update `tabTOB Game XP Ledger` set category='Games' where (category is null or category='') and source in %s", (games,))
	for source, category in (("mission", "Missions"), ("badge", "Badges"), ("reading_plan", "Reading plans")):
		frappe.db.sql("update `tabTOB Game XP Ledger` set category=%s where (category is null or category='') and source=%s", (category, source))
	frappe.db.sql("update `tabTOB Game XP Ledger` set category='Other' where category is null or category=''")


def _defaults():
	s = frappe.get_single("TOB XP Settings")
	if not s.missions_per_day:
		s.update({"missions_per_day": 3, "mission_xp": 15, "all_missions_xp": 25, "badge_xp": 20, "level_step": 50})
		s.save(ignore_permissions=True)
	m = frappe.get_single("TOB Memory Verse Settings")
	if not m.default_pass_mark:
		m.update({"enabled": 1, "default_pass_mark": 90, "allow_typing": 1, "review_days": "2,7,30"})
		m.save(ignore_permissions=True)


def _collection_for(course: str | None, cache: dict) -> str:
	key = course or ""
	if key in cache:
		return cache[key]
	title = None
	if course and frappe.db.table_exists("LMS Course"):
		title = frappe.db.get_value("LMS Course", course, "title")
	title = f"Sunday School: {title or course}" if (title or course) else "Sunday School verses"
	existing = frappe.db.get_value("TOB Memory Verse Collection", {"title": title}, "name")
	if not existing:
		existing = frappe.get_doc({
			"doctype": "TOB Memory Verse Collection", "title": title, "status": "Draft", "icon": "book",
			"description": "Copied from Sunday School. Check the verses, then publish to share with everyone.",
			"sort_order": 100 + len(cache),
		}).insert(ignore_permissions=True).name
	cache[key] = existing
	return existing


def _copy_sunday_school_verses():
	cache = {}
	old = frappe.get_all(
		OLD_VERSE, fields=["name", "title", "course", "reference", "memory_part", "simple_meaning", "week_start"],
		order_by="week_start asc, creation asc", limit_page_length=0,
	)
	review = add_days(getdate(nowdate()), 7)
	for i, v in enumerate(old):
		new = frappe.db.get_value("TOB Memory Verse", {"source_sunday_school_verse": v.name}, "name")
		if not new:
			new = frappe.get_doc({
				"doctype": "TOB Memory Verse", "collection": _collection_for(v.course, cache),
				"reference": v.reference, "title": v.title, "memory_part": v.memory_part,
				"simple_meaning": v.simple_meaning, "status": "Published", "sort_order": i,
				"source_sunday_school_verse": v.name,
			}).insert(ignore_permissions=True).name
			for t in frappe.get_all(
				"TOB Content Translation", filters={"source_doctype": OLD_VERSE, "source_name": v.name},
				fields=["field", "language", "translation_status", "source_hash", "translated_text", "provider", "model", "translated_by", "reviewed_by"],
				limit_page_length=0,
			):
				if t.field not in ("title", "simple_meaning"):
					continue
				if frappe.db.exists("TOB Content Translation", {"source_doctype": "TOB Memory Verse", "source_name": new, "field": t.field, "language": t.language}):
					continue
				frappe.get_doc({"doctype": "TOB Content Translation", "source_doctype": "TOB Memory Verse", "source_name": new, **t}).insert(ignore_permissions=True)
		collection = frappe.db.get_value("TOB Memory Verse", new, "collection")
		for done in frappe.get_all(OLD_DONE, filters={"memory_verse": v.name, "status": "Verified"}, fields=["user", "completed_at"], limit_page_length=0):
			if frappe.db.exists("TOB Memory Verse Progress", {"user": done.user, "memory_verse": new}):
				continue
			frappe.get_doc({
				"doctype": "TOB Memory Verse Progress", "user": done.user, "memory_verse": new, "collection": collection,
				"status": "Learned", "learned_on": done.completed_at, "best_score": 100, "attempts": 1,
				"review_step": 0, "reviews": 0, "next_review": review,
			}).insert(ignore_permissions=True)
	frappe.db.commit()
