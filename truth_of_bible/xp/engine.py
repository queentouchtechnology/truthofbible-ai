"""App-wide XP: one score for every activity in the app.

Every grant is one row in TOB Game XP Ledger (the games started it; it now
holds everything), written by `games.arcade.progress.award_xp` with a
`category` (TOB XP Rule's categories). What each activity is worth and how
often a day it pays lives in TOB XP Rule, editable in Frappe; missions in
TOB XP Mission; badge names, targets and icons in TOB XP Badge; the rest in
TOB XP Settings. Nothing about amounts is fixed
in code — the seeds below only fill an empty table once.

XP is only ever granted here on the server: from server-side actions (a
reading-plan day, a quiz submission, a recitation that passed the check)
or from the app's activity events, each capped per day by its rule.
"""

import random

import frappe
from frappe.utils import add_days, getdate, nowdate

from truth_of_bible import errors

GAME_CATEGORY = "Games"
#: Ledger sources that aren't TOB XP Rule activities.
_FIXED_CATEGORIES = {"battle": "Games", "mission": "Missions", "badge": "Badges", "reading_plan": "Reading plans"}

# --- defaults (seeded once; admins change them in Frappe) --------------------

DEFAULT_RULES = [
	# activity, label, category, xp, daily_limit, event, bonus_xp
	("read_chapter", "Read a Bible chapter", "Bible reading", 5, 10, "verse_opened", 0),
	("bible_search", "Search the Bible", "Bible reading", 1, 3, "bible_search", 0),
	("memory_learned", "Learn a memory verse", "Memory verses", 20, 5, "", 0),
	("memory_review", "Review a memory verse", "Memory verses", 5, 10, "", 0),
	("quiz_completed", "Finish a quiz", "Quiz", 10, 5, "", 20),
	("game_round", "Game rounds (scored by each game)", "Games", 0, 0, "", 0),
	("devotional", "Read a devotional", "Devotionals", 5, 1, "devotional_viewed", 0),
	("ai_question", "Ask AI Explore", "AI Explore", 2, 5, "ai_bible_qa", 0),
	("ai_explanation", "AI verse explanation", "AI Explore", 2, 5, "ai_verse_explanation", 0),
	("prayer_topic", "Explore a prayer topic", "Prayer", 2, 5, "prayer_topic_explored", 0),
	("bible_place", "Visit a Bible place", "Discover", 2, 5, "bible_place_viewed", 0),
	("bible_journey", "Finish a Bible journey", "Discover", 10, 2, "bible_journey_completed", 0),
	("verse_shared", "Share a verse", "Sharing", 2, 3, "verse_shared", 0),
	("daily_checkin", "Daily check-in", "Streaks", 5, 1, "", 0),
	("bible_school_lesson", "Finish a Bible School lesson", "Bible School", 10, 3, "", 0),
	("bible_school_quiz", "Take a Bible School quiz", "Bible School", 15, 3, "", 0),
	("bible_school_certificate", "Earn a Bible School certificate", "Bible School", 100, 0, "", 0),
	# Share tab and Post for Me (share/engine.py, share/autopost.py)
	("share_sent", "Share God's Word", "Sharing", 5, 3, "", 0),
	("share_mission", "Finish today's sharing mission", "Sharing", 15, 1, "", 0),
	("friend_joined", "A friend you invited joins", "Sharing", 50, 0, "", 0),
	("auto_post", "Post for me posted", "Sharing", 2, 1, "", 0),
]

DEFAULT_MISSIONS = [
	# title, counts, target
	("Read a Bible chapter", "read_chapter", 1),
	("Practise a memory verse", "category:Memory verses", 1),
	("Play one game round", "category:Games", 1),
	("Finish a quiz", "quiz_completed", 1),
	("Read your reading-plan day", "category:Reading plans", 1),
	("Play 3 game rounds", "category:Games", 3),
	("Ask AI Explore a question", "category:AI Explore", 1),
	("Read a devotional", "devotional", 1),
]


def seed() -> None:
	"""after_migrate: adds any missing default rule or (on an empty table)
	the default missions. Never changes a row an admin has saved."""
	try:
		for activity, label, category, xp, limit, event, bonus in DEFAULT_RULES:
			if frappe.db.exists("TOB XP Rule", activity):
				continue
			frappe.get_doc({
				"doctype": "TOB XP Rule", "activity": activity, "label": label, "category": category,
				"xp": xp, "daily_limit": limit, "event": event or None, "bonus_xp": bonus, "enabled": 1,
			}).insert(ignore_permissions=True)
		from truth_of_bible.games.arcade.progress import BADGE_GROUPS, BADGES

		for i, b in enumerate(BADGES):
			if frappe.db.exists("TOB XP Badge", b["code"]):
				continue
			frappe.get_doc({
				"doctype": "TOB XP Badge", "code": b["code"], "title": b["en"], "description": b["desc_en"],
				"icon": b["icon"], "group": BADGE_GROUPS.get(b["code"], "Other"), "enabled": 1, "sort_order": i,
			}).insert(ignore_permissions=True)
		if not frappe.db.count("TOB XP Mission"):
			for i, (title, counts, target) in enumerate(DEFAULT_MISSIONS):
				frappe.get_doc({
					"doctype": "TOB XP Mission", "title": title, "activity": counts, "target": target,
					"enabled": 1, "sort_order": i,
				}).insert(ignore_permissions=True)
		frappe.db.commit()
	except Exception:
		errors.log_error(title="XP: seeding rules failed", message=frappe.get_traceback())


# --- settings & rules --------------------------------------------------------


def settings() -> dict:
	s = frappe.get_cached_doc("TOB XP Settings")
	return {
		"missions_per_day": s.missions_per_day or 3,
		"mission_xp": s.mission_xp if s.mission_xp is not None else 15,
		"all_missions_xp": s.all_missions_xp if s.all_missions_xp is not None else 25,
		"badge_xp": s.badge_xp if s.badge_xp is not None else 20,
		"level_step": s.level_step or 50,
	}


def rules() -> dict:
	return {
		r.activity: r
		for r in frappe.get_all(
			"TOB XP Rule",
			fields=["activity", "label", "category", "enabled", "xp", "bonus_xp", "daily_limit", "event"],
			limit_page_length=0,
		)
	}


def rule(activity: str):
	return frappe.db.get_value(
		"TOB XP Rule", activity, ["activity", "label", "category", "enabled", "xp", "bonus_xp", "daily_limit", "event"], as_dict=True
	)


def category_of(source: str) -> str:
	"""Ledger category for a source: games and Bible Battle → Games,
	missions, badges, reading plans → their own, otherwise the rule's."""
	if source in _FIXED_CATEGORIES:
		return _FIXED_CATEGORIES[source]
	from truth_of_bible.games.arcade.rounds import GAMES

	if source in GAMES:
		return GAME_CATEGORY
	r = rule(source)
	return (r and r.category) or "Other"


def games_enabled() -> bool:
	r = rule("game_round")
	return bool(r is None or r.enabled)


# --- granting ----------------------------------------------------------------


def count_today(user: str, activity: str) -> int:
	return frappe.db.count("TOB Game XP Ledger", {"user": user, "source": activity, "creation": [">=", nowdate()]})


def record(user: str, activity: str, title: str | None = None, reference: str | None = None,
		   once_key: str | None = None, xp: int | None = None) -> int:
	"""Grants one activity's XP, following its TOB XP Rule (enabled, XP,
	daily limit). `once_key` makes it pay at most once ever (e.g. one
	learned verse); otherwise each counted time today gets its own key.
	Returns the XP granted (0 when switched off, over the limit or already
	paid). Never raises into the caller's own action."""
	if not user or user == "Guest":
		return 0
	try:
		from truth_of_bible.games.arcade import progress

		r = rule(activity)
		if not r or not r.enabled:
			return 0
		amount = r.xp if xp is None else xp
		if amount <= 0:
			return 0
		n = count_today(user, activity)
		if r.daily_limit and n >= r.daily_limit:
			return 0
		key = f"{activity}:{once_key}" if once_key else f"{activity}:{nowdate()}:{n + 1}"
		granted = progress.award_xp(user, int(amount), activity, title or r.label, key, reference, category=r.category)
		if granted:
			missions(user)
		return granted
	except Exception:
		errors.log_error(title=f"XP: recording {activity} failed", message=frappe.get_traceback())
		return 0


def on_activity(user: str, event: str, event_time, data=None) -> None:
	"""The app's activity events (analytics/activity.py) → XP, for rules
	that name that event. Only today's events earn, so a queue that
	flushes late can't back-fill XP."""
	if not event:
		return
	day = getdate(event_time) if event_time else getdate(nowdate())
	if day != getdate(nowdate()):
		return
	data = data if isinstance(data, dict) else {}
	for activity in frappe.get_all("TOB XP Rule", filters={"event": event, "enabled": 1}, pluck="activity"):
		record(user, activity, once_key=_once_key(data, day))


def _once_key(data: dict, day) -> str | None:
	"""The same chapter (or place, verse …) opened twice in a day pays once."""
	if data.get("book_id") and data.get("chapter"):
		return f"{day}:{data.get('book_id')}:{data.get('chapter')}"
	for field in ("place", "place_id", "journey", "verse_id", "reference", "topic", "id"):
		if data.get(field):
			return f"{day}:{field}:{str(data.get(field))[:80]}"
	return None


def quiz_xp(user: str, quiz_submission: str, percentage: float | None) -> int:
	r = rule("quiz_completed")
	if not r:
		return 0
	pct = max(0.0, min(100.0, float(percentage or 0)))
	amount = (r.xp or 0) + round((r.bonus_xp or 0) * pct / 100)
	return record(user, "quiz_completed", f"Finished a quiz · {round(pct)}%", quiz_submission, once_key=quiz_submission, xp=amount)


# --- streak ------------------------------------------------------------------


def active_days(user: str) -> set:
	rows = frappe.db.sql(
		"""select distinct date(creation) from `tabTOB Game XP Ledger`
		where user=%s and creation >= %s and coalesce(category,'') not in ('Missions','Badges')""",
		(user, add_days(getdate(nowdate()), -400)),
	)
	return {getdate(r[0]) for r in rows}


def streak(user: str) -> int:
	"""Days in a row with any activity that earned XP (today or ending
	yesterday, so a streak isn't lost before the day is over)."""
	days = active_days(user)
	today = getdate(nowdate())
	cursor = today if today in days else add_days(today, -1)
	count = 0
	while cursor in days:
		count += 1
		cursor = add_days(cursor, -1)
	return count


# --- missions ----------------------------------------------------------------


def _todays_missions(user: str) -> list:
	enabled = frappe.get_all(
		"TOB XP Mission", filters={"enabled": 1}, fields=["name", "title", "activity", "target"], order_by="sort_order asc, creation asc"
	)
	if not enabled:
		return []
	per_day = min(settings()["missions_per_day"], len(enabled))
	rng = random.Random(f"{user}:{nowdate()}")
	picked = rng.sample(enabled, per_day)
	# Never two missions counting the same thing on one day.
	seen, out = set(), []
	for m in picked:
		if m.activity not in seen:
			seen.add(m.activity)
			out.append(m)
	return out


def _mission_progress(user: str, counts: str) -> int:
	today = nowdate()
	if counts.startswith("category:"):
		return frappe.db.count("TOB Game XP Ledger", {"user": user, "category": counts.split(":", 1)[1], "creation": [">=", today]})
	return frappe.db.count("TOB Game XP Ledger", {"user": user, "source": counts, "creation": [">=", today]})


def missions(user: str, language: str = "en", award: bool = True) -> dict:
	"""Today's missions with progress; pays any that are newly done.
	Same shape the games hub already reads."""
	from truth_of_bible.games.arcade import progress

	cfg = settings()
	today = nowdate()
	rows, completed_now = [], []
	for m in _todays_missions(user):
		target = max(1, m.target or 1)
		done_count = min(target, _mission_progress(user, m.activity))
		done = done_count >= target
		if done and award and cfg["mission_xp"] and progress.award_xp(
			user, cfg["mission_xp"], "mission", f"Mission: {m.title}", f"mission:{today}:{m.name}", category="Missions"
		):
			completed_now.append(m.title)
		rows.append({
			"code": m.name, "title": m.title, "progress": done_count, "target": target, "done": done,
			"xp": cfg["mission_xp"], "counts": m.activity, "game": None,
		})
	all_done = bool(rows) and all(r["done"] for r in rows)
	if all_done and award and cfg["all_missions_xp"] and progress.award_xp(
		user, cfg["all_missions_xp"], "mission", "All daily missions", f"mission:{today}:all", category="Missions"
	):
		completed_now.append("all")
	return {"missions": rows, "all_done": all_done, "bonus_xp": cfg["all_missions_xp"], "completed_now": completed_now}


# --- summaries ---------------------------------------------------------------


def xp_by_category(user: str, days: int = 7) -> list[dict]:
	since = add_days(getdate(nowdate()), -(days - 1))
	rows = frappe.db.sql(
		"""select coalesce(category, 'Other') as category, sum(xp) as xp from `tabTOB Game XP Ledger`
		where user=%s and creation >= %s group by coalesce(category, 'Other') order by xp desc""",
		(user, since), as_dict=True,
	)
	return [{"category": r.category, "xp": int(r.xp or 0)} for r in rows if r.xp]


def history(user: str, category: str | None = None, limit: int = 50, offset: int = 0) -> list[dict]:
	filters = {"user": user}
	if category:
		filters["category"] = category
	rows = frappe.get_all(
		"TOB Game XP Ledger", filters=filters, fields=["title", "xp", "source", "category", "creation"],
		order_by="creation desc", limit_start=max(0, int(offset)), limit_page_length=max(1, min(int(limit), 200)),
	)
	return [{"title": r.title, "xp": r.xp, "activity": r.source, "category": r.category or "Other", "at": str(r.creation)} for r in rows]


def admin_stats() -> dict:
	today = getdate(nowdate())
	given = frappe.db.sql("select coalesce(sum(xp),0), count(distinct user) from `tabTOB Game XP Ledger` where creation >= %s", (today,))[0]
	on_streak = frappe.db.sql(
		"""select count(*) from (select user from `tabTOB Game XP Ledger` where creation >= %s
		group by user having count(distinct date(creation)) = 2) t""",
		(add_days(today, -1),),
	)[0][0]
	return {"xp_today": int(given[0] or 0), "active_today": int(given[1] or 0), "on_streak": int(on_streak or 0)}
