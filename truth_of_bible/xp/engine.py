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

import frappe
from frappe.utils import add_days, add_to_date, get_datetime, getdate, now_datetime, nowdate

from truth_of_bible import errors
from truth_of_bible.xp import rules as pure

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
	# Reading plans (api/reading_plan.py); the activity names keep the ledger keys they always had
	("plan_day", "Reading plan day", "Reading plans", 10, 3, "", 0),
	("plan_done", "Finished a reading plan", "Reading plans", 50, 1, "", 0),
	# Walk with Jesus (life/engine.py): once a level, once a review step
	("life_event_done", "Pass a Walk with Jesus level", "Life of Jesus", 40, 0, "", 0),
	("life_event_review", "Review a Walk with Jesus level", "Life of Jesus", 10, 10, "", 0),
]

#: First fair-play limits (TOB XP Settings → Fair Play). Memory verses and quizzes prove themselves: no row.
DEFAULT_GUARDS = [
	# category, most XP a day, seconds between, most times a minute
	("Bible reading", 60, 45, 2),
	("Reading plans", 80, 60, 1),
	("Games", 300, 15, 4),
	("AI Explore", 0, 20, 3),
	("Discover", 0, 20, 3),
	("Prayer", 0, 20, 3),
	("Sharing", 0, 20, 3),
	("Devotionals", 0, 60, 1),
	("Bible School", 0, 60, 2),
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
		if not frappe.db.count("TOB XP Mission", DAILY):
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
		"guards": {(g.category or "").strip(): g for g in (s.get("xp_guards") or [])},
		"plan_days_ahead": s.get("plan_days_ahead") if s.get("plan_days_ahead") is not None else 1,
		"review_xp_per_day": s.get("review_xp_per_day") or 400,
		"review_per_minute": s.get("review_per_minute") or 8,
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
		"TOB XP Rule", activity,
		["activity", "label", "category", "enabled", "xp", "bonus_xp", "daily_limit", "event", "pay_after_seconds"], as_dict=True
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
		frappe.db.savepoint("tob_xp")
		while True:
			key = f"{activity}:{once_key}" if once_key else f"{activity}:{nowdate()}:{n + 1}"
			granted, why = progress.pay(user, int(amount), activity, title or r.label, key, reference, category=r.category)
			if once_key or why != "before":
				break
			n += 1  # the same activity was counted a moment ago by another request: this is the next one
			if r.daily_limit and n >= r.daily_limit:
				break
	except Exception:
		_undo(f"XP: recording {activity} failed")
		return 0
	if granted:
		try:
			frappe.db.savepoint("tob_xp")
			missions(user)
		except Exception:
			_undo("XP: today's missions failed")
	return granted


def _undo(title: str) -> None:
	"""All of it or none: never XP in the history that the total doesn't have."""
	message = frappe.get_traceback()
	try:
		frappe.db.rollback(save_point="tob_xp")
	except Exception:
		pass  # the database already took everything back
	errors.log_error(title=title, message=message)


def give_badges(user: str) -> None:
	"""Badges reached by anything, not only by games. Never raises."""
	from truth_of_bible.games.arcade import progress

	try:
		frappe.db.savepoint("tob_xp")
		progress.check_badges(user)
	except Exception:
		_undo("XP: giving badges failed")


# --- fair play -------------------------------------------------------------


def guard(user: str, category: str, xp: int, source: str = "") -> int:
	"""How much of this XP may be paid now, by the category's Fair Play limits: none while it comes faster than
	"Seconds Between" or "Most Times a Minute" allow, and never past "Most XP a Day". Activities with No Waiting Time
	(TOB XP Rule) come together with another one: they neither wait nor make others wait."""
	g = settings()["guards"].get((category or "").strip())
	if not g or xp <= 0:
		return xp
	free = frappe.get_all("TOB XP Rule", filters={"no_wait": 1}, pluck="activity")
	others = {"source": ["not in", free]} if free else {}
	waits = source not in free
	if waits and g.gap_seconds and frappe.db.exists("TOB Game XP Ledger", {
			**others, "user": user, "category": category, "creation": [">=", add_to_date(now_datetime(), seconds=-int(g.gap_seconds))]}):
		return 0
	if waits and g.per_minute and frappe.db.count("TOB Game XP Ledger", {
			**others, "user": user, "category": category, "creation": [">=", add_to_date(now_datetime(), seconds=-60)]}) >= g.per_minute:
		return 0
	if g.daily_xp_cap:
		today = int(frappe.db.sql("""select coalesce(sum(xp),0) from `tabTOB Game XP Ledger`
			where user=%s and category=%s and creation >= %s""", (user, category, nowdate()))[0][0])
		return max(0, min(xp, int(g.daily_xp_cap) - today))
	return xp


def _pending_key(user: str) -> str:
	return f"tob_xp_pending:{user}"


def _settle(user: str, event_time) -> None:
	"""Pays what was waiting for a long enough stay (a chapter left open ≥ its rule's seconds). Anything left
	sooner earns nothing: opened and swiped past."""
	cache = frappe.cache()
	raw = cache.get_value(_pending_key(user))
	if not raw:
		return
	cache.delete_value(_pending_key(user))
	at = get_datetime(event_time) if event_time else now_datetime()
	try:
		started = get_datetime(raw["at"])
	except Exception:
		return
	if getdate(started) != getdate(nowdate()):
		return
	if (at - started).total_seconds() >= int(raw.get("seconds") or 0):
		if record(user, raw["activity"], once_key=raw.get("once_key")):
			give_badges(user)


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
	if not user or user == "Guest":
		return
	# Whatever they do next shows how long they stayed on the last thing that waits for a stay.
	_settle(user, event_time)
	for r in frappe.get_all("TOB XP Rule", filters={"event": event, "enabled": 1}, fields=["activity", "pay_after_seconds"]):
		if r.pay_after_seconds:
			frappe.cache().set_value(_pending_key(user), {
				"activity": r.activity, "once_key": _once_key(data, day), "seconds": int(r.pay_after_seconds),
				"at": str(get_datetime(event_time) if event_time else now_datetime())}, expires_in_sec=6 * 3600)
		else:
			if record(user, r.activity, once_key=_once_key(data, day)):
				give_badges(user)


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
	granted = record(user, "quiz_completed", f"Finished a quiz · {round(pct)}%", quiz_submission, once_key=quiz_submission, xp=amount)
	if granted:
		give_badges(user)
	return granted


# --- streak ------------------------------------------------------------------


def active_days(user: str) -> set:
	rows = frappe.db.sql(
		"""select distinct date(creation) from `tabTOB Game XP Ledger`
		where user=%s and creation >= %s and xp > 0 and coalesce(category,'') not in ('Missions','Badges')""",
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

#: The same list holds the missions of Gate, the Bible game (Counts = "gate:..."). They are never a daily mission of the app.
DAILY = {"activity": ["not like", "gate:%"]}


def _todays_missions(user: str) -> list:
	enabled = frappe.get_all(
		"TOB XP Mission", filters={"enabled": 1, **DAILY}, fields=["name", "title", "activity", "target", "opens"], order_by="sort_order asc, creation asc"
	)
	if not enabled:
		return []
	return pure.pick_missions(enabled, f"{user}:{nowdate()}", settings()["missions_per_day"], lambda counts: _can_do(user, counts))


def _can_do(user: str, counts: str) -> bool:
	"""A reading-plan mission is only for someone who had a plan to read when the day began."""
	if counts not in ("category:Reading plans", "plan_day", "plan_done"):
		return True
	return bool(frappe.db.sql("""select 1 from `tabTOB User Reading Plan` where user = %s and started_at < %s
		and (status = 'Active' or completed_at >= %s) limit 1""", (user, nowdate(), nowdate())))


# Counts → the app screen a mission opens when "Opens in app" is Auto.
_OPENS_AUTO = {
	"read_chapter": "Bible", "category:Bible reading": "Bible", "category:Reading plans": "Reading plans",
	"devotional": "Devotional", "category:Memory verses": "Memory verses", "category:Games": "Games",
	"quiz_completed": "Quiz", "category:Quizzes": "Quiz", "category:AI Explore": "AI Explore",
	"category:Prayer": "Pray", "category:Sharing": "Share", "category:Bible School": "Bible School",
}


def mission_opens(chosen, counts: str) -> str:
	"""Where the app goes when the mission is tapped (TOB XP Mission → Opens in app)."""
	if chosen and chosen != "Auto":
		return chosen
	return _OPENS_AUTO.get(counts or "", "")


def _mission_progress(user: str, counts: str) -> int:
	today = nowdate()
	if counts == "category:Memory verses":
		# Saying a learned verse again before its review day is practice too, though it earns no XP of its own.
		practised = frappe.db.count("TOB Memory Verse Progress", {"user": user, "status": "Learned", "attempts": [">", 0], "modified": [">=", today]})
		paid = frappe.db.count("TOB Game XP Ledger", {"user": user, "category": "Memory verses", "creation": [">=", today]})
		return max(practised, paid)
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
			"opens": mission_opens(m.get("opens"), m.activity),
		})
	all_done = bool(rows) and all(r["done"] for r in rows)
	if all_done and award and cfg["all_missions_xp"] and progress.award_xp(
		user, cfg["all_missions_xp"], "mission", "All daily missions", f"mission:{today}:all", category="Missions"
	):
		completed_now.append("all")
	if completed_now:
		frappe.local.flags.commit = True  # the screens ask with GET, which otherwise saves nothing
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
	filters = {"user": user, "xp": [">", 0]}  # purchases in Gate are rows with 0 XP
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


# --- the daily check: accounts too fast to be real ---------------------------


def review_scan(day=None) -> int:
	"""Lists yesterday's accounts whose XP came faster than a person could (TOB XP Review). Changes nobody's XP;
	Open and Confirmed reviews keep them off the leaderboard until an admin clears them."""
	cfg = settings()
	day = getdate(day or add_days(nowdate(), -1))
	start, end = str(day), str(add_days(day, 1))
	rows = frappe.db.sql("""select user, sum(xp) xp, count(*) n from `tabTOB Game XP Ledger`
		where creation >= %s and creation < %s and coalesce(category,'') not in ('Missions','Badges','Gate game','Gate shop')
		group by user""", (start, end), as_dict=True)
	made = 0
	for r in rows:
		busiest = int(frappe.db.sql("""select coalesce(max(c),0) from (select count(*) c from `tabTOB Game XP Ledger`
			where user=%s and creation >= %s and creation < %s and coalesce(category,'') not in ('Missions','Badges','Gate game','Gate shop')
			group by date_format(creation, '%%Y-%%m-%%d %%H:%%i')) t""", (r.user, start, end))[0][0])
		why = []
		if int(r.xp or 0) > cfg["review_xp_per_day"]:
			why.append(f"{int(r.xp)} XP in the day (check above {cfg['review_xp_per_day']})")
		if busiest > cfg["review_per_minute"]:
			why.append(f"{busiest} paid actions in one minute (check above {cfg['review_per_minute']})")
		if not why or frappe.db.exists("TOB XP Review", {"user": r.user, "day": day}):
			continue
		frappe.get_doc({"doctype": "TOB XP Review", "user": r.user, "day": day, "status": "Open", "xp": int(r.xp or 0),
						"actions": int(r.n or 0), "busiest_minute": busiest, "reason": "\n".join(why)}).insert(ignore_permissions=True)
		made += 1
	return made


def held_users() -> set:
	"""Accounts kept off the leaderboard: an Open or Confirmed review."""
	return set(frappe.get_all("TOB XP Review", filters={"status": ["in", ["Open", "Confirmed"]]}, pluck="user", distinct=True))


def daily_review() -> None:
	try:
		review_scan()
	except Exception:
		errors.log_error(title="XP: daily review failed", message=frappe.get_traceback())
