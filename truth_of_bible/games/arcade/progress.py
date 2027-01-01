"""XP and levels, badges, daily missions and the global leaderboard for
the whole app. Started with the games (Bible Battle included); every other
activity now feeds the same ledger through truth_of_bible.xp.engine, which
holds the editable rules, missions and settings.

How it ties into the rest of the app:

- XP lives in its own ledger (TOB Game XP Ledger) — it ranks players. It
  buys things only inside Gate, the Bible game (gate/engine.py), never in
  the shop; total_xp never gets less, spent XP is counted in spent_xp.
- Reward points: playing a game earns the existing `play_game` rewards rule
  (rewards/engine.py, capped per day), and that rule also counts as an
  active day for the existing daily streak.
- BIR stays Bible Battle's own Elo rating. Battles pay XP here too, and
  the leaderboard can rank by BIR as well as by XP.
- Badges and missions pay XP once each (dedupe keys), never points.
"""

import json
import math

import frappe
from frappe.utils import add_days, get_url, getdate, now_datetime, nowdate

from truth_of_bible.games.arcade.rounds import GAMES
from truth_of_bible import errors

#: A player earns XP from at most this many rounds of each game per day;
#: more rounds are practice (still scored, 0 XP) so the leaderboard can't
#: be farmed.
DAILY_XP_ROUNDS = 10
PERFECT_BONUS = 20
BATTLE_XP = {"win": 40, "draw": 25, "loss": 15}


# --- ledger ---------------------------------------------------------------


def _lock_user(user: str) -> None:
	frappe.db.sql("select name from `tabUser` where name=%s for update", user)


def award_xp(user: str, xp: int, source: str, title: str, dedupe_key: str, session: str | None = None,
			 category: str | None = None) -> int:
	"""Grants XP once per (user, dedupe_key). Returns the XP granted.
	`category` defaults from the source (games → Games, …); game XP stops
	when TOB XP Rule "game_round" is switched off."""
	return pay(user, xp, source, title, dedupe_key, session, category)[0]


def pay(user: str, xp: int, source: str, title: str, dedupe_key: str, session: str | None = None,
		category: str | None = None) -> tuple[int, str]:
	"""(XP granted, why): "paid", or nothing because it was granted "before", is "off", or has to "wait"."""
	from truth_of_bible.xp import engine as xp_engine

	if xp <= 0:
		return 0, "off"
	category = category or xp_engine.category_of(source)
	if category == xp_engine.GAME_CATEGORY and not xp_engine.games_enabled():
		return 0, "off"
	_lock_user(user)
	if frappe.db.exists("TOB Game XP Ledger", {"user": user, "dedupe_key": dedupe_key}):
		return 0, "before"
	xp = xp_engine.guard(user, category, xp, source)  # fair play: too fast or past the day's most earns nothing
	if xp <= 0:
		return 0, "wait"
	try:
		frappe.get_doc({
			"doctype": "TOB Game XP Ledger", "user": user, "xp": xp, "source": source, "category": category,
			"title": title, "dedupe_key": dedupe_key, "session": session,
		}).insert(ignore_permissions=True)
	except (frappe.UniqueValidationError, frappe.DuplicateEntryError):
		# Another request granted it after this one began, so the check above couldn't see it.
		frappe.clear_last_message()
		return 0, "before"
	profile = get_profile(user, lock=True)
	profile.total_xp = (profile.total_xp or 0) + xp
	profile.save(ignore_permissions=True)
	return xp, "paid"


def xp_today(user: str, sources: tuple | None = None) -> int:
	cond, args = "", [user, nowdate()]
	if sources:
		cond = " and source in %s"
		args.append(sources)
	return int(frappe.db.sql(
		f"select coalesce(sum(xp),0) from `tabTOB Game XP Ledger` where user=%s and creation >= %s{cond}", args
	)[0][0])


def xp_rounds_today(user: str, game: str) -> int:
	return frappe.db.count("TOB Game XP Ledger", {"user": user, "source": game, "creation": [">=", nowdate()]})


# --- profile --------------------------------------------------------------


def get_profile(user: str, country: str | None = None, language: str | None = None, lock: bool = False):
	"""The person's profile. To change it, ask with `lock`: then it is the newest one and nobody else can write it
	until this request is done. Without it, two things finished at the same moment made one of the saves fail."""
	if lock:
		_lock_user(user)
		found = frappe.db.sql("select name from `tabTOB Game Profile` where name=%s for update", user)
	else:
		found = frappe.db.exists("TOB Game Profile", user)
	if found:
		profile = frappe.get_doc("TOB Game Profile", user, for_update=True) if lock else frappe.get_doc("TOB Game Profile", user)
	elif not lock:
		return get_profile(user, country, language, lock=True)
	else:
		profile = frappe.get_doc({"doctype": "TOB Game Profile", "user": user, "total_xp": 0})
		profile.insert(ignore_permissions=True)
	if lock and not country and not language:
		return profile
	changed = False
	if not country and not profile.country:
		home = frappe.db.get_value("User", user, "country")
		country = home and frappe.db.get_value("Country", home, "code")
	if country and (country or "").upper() != (profile.country or ""):
		profile.country = country.upper()
		changed = True
	if language and language != profile.language:
		profile.language = language
		changed = True
	if changed and not lock:
		return get_profile(user, profile.country, profile.language, lock=True)
	if changed:
		profile.save(ignore_permissions=True)
		frappe.local.flags.commit = True  # the screens ask with GET, which otherwise saves nothing
	return profile


def _json(value, default):
	try:
		return json.loads(value) if value else default
	except ValueError:
		return default


def record_round(profile, game: str, correct: int, total: int, perfect: bool) -> None:
	stats = _json(profile.stats, {})
	s = stats.setdefault(game, {"played": 0, "correct": 0, "answered": 0, "best": 0})
	s["played"] += 1
	s["correct"] += correct
	s["answered"] += total
	s["best"] = max(s["best"], correct)
	profile.stats = json.dumps(stats)
	profile.games_played = (profile.games_played or 0) + 1
	if perfect:
		profile.perfect_rounds = (profile.perfect_rounds or 0) + 1
	profile.last_played = now_datetime()
	profile.save(ignore_permissions=True)


# --- levels ---------------------------------------------------------------

def _titles(language: str = "en") -> list[tuple[int, str]]:
	"""Level names from TOB XP Settings → Level Names, highest level first, in the person's language."""
	from truth_of_bible.share import rules as share_rules

	rows = frappe.get_cached_doc("TOB XP Settings").get("level_names") or []
	out = [(int(r.from_level or 1), share_rules.labelled(r.level_name or "", r.other_names or "", language)) for r in rows]
	return sorted(out, key=lambda t: -t[0])


def _title(level: int, titles: list[tuple[int, str]]) -> str:
	return next((name for start, name in titles if level >= start), "")


def _level_step() -> int:
	from truth_of_bible.xp import engine as xp_engine

	try:
		return max(1, int(xp_engine.settings()["level_step"]))
	except Exception:
		return 50


def _level_floor(level: int, step: int = 50) -> int:
	"""XP needed to reach `level`: 0, 100, 300, 600, 1000, … (step 50)."""
	return step * level * (level - 1)


def level_info(xp: int, language: str = "en") -> dict:
	step = _level_step()
	level = max(1, int((1 + math.sqrt(1 + xp * 4 / step)) / 2))
	while _level_floor(level + 1, step) <= xp:
		level += 1
	while level > 1 and _level_floor(level, step) > xp:
		level -= 1
	floor, ceil = _level_floor(level, step), _level_floor(level + 1, step)
	return {
		"level": level, "xp": xp, "level_xp": xp - floor, "level_span": ceil - floor,
		"next_level_xp": ceil, "title": _title(level, _titles(language)),
	}


def levels(language: str = "en", reach: int = 0) -> list[dict]:
	"""Every level for the Levels sheet: the XP it needs and its name, up to a little past the last named level
	(and past the person's own level)."""
	step, titles = _level_step(), _titles(language)
	last = max([t[0] for t in titles] + [reach, 1]) + 3
	return [{"level": n, "xp": _level_floor(n, step), "title": _title(n, titles)} for n in range(1, last + 1)]


# --- badges -----------------------------------------------------------------

BADGES = [
	{"code": "first_game", "icon": "flag", "en": "First Steps", "ta": "முதல் அடி", "desc_en": "Play your first game", "desc_ta": "முதல் விளையாட்டை விளையாடுங்கள்"},
	{"code": "verse_20", "icon": "menu_book", "en": "Verse Keeper", "ta": "வசனக் காவலர்", "desc_en": "Complete 20 verses", "desc_ta": "20 வசனங்களை நிறைவு செய்யுங்கள்"},
	{"code": "character_20", "icon": "person_search", "en": "Character Expert", "ta": "நபர் நிபுணர்", "desc_en": "Guess 20 characters", "desc_ta": "20 நபர்களைக் கண்டுபிடியுங்கள்"},
	{"code": "who_said_20", "icon": "record_voice_over", "en": "Listening Ear", "ta": "கவனிக்கும் செவி", "desc_en": "Name 20 speakers", "desc_ta": "20 பேசியவர்களைக் கண்டுபிடியுங்கள்"},
	{"code": "scramble_20", "icon": "abc", "en": "Word Wizard", "ta": "சொல் வித்தகர்", "desc_en": "Unscramble 20 words", "desc_ta": "20 சொற்களைச் சரிசெய்யுங்கள்"},
	{"code": "treasure_5", "icon": "diamond", "en": "Treasure Seeker", "ta": "புதையல் தேடுபவர்", "desc_en": "Finish 5 treasure hunts", "desc_ta": "5 புதையல் வேட்டைகளை முடியுங்கள்"},
	{"code": "explorer", "icon": "explore", "en": "Explorer", "ta": "ஆய்வாளர்", "desc_en": "Play all five games", "desc_ta": "ஐந்து விளையாட்டுகளையும் விளையாடுங்கள்"},
	{"code": "perfect_1", "icon": "star", "en": "Flawless", "ta": "குறையற்றவர்", "desc_en": "Score a perfect round", "desc_ta": "ஒரு சுற்றில் எல்லாம் சரி"},
	{"code": "perfect_10", "icon": "auto_awesome", "en": "Perfectionist", "ta": "பரிபூரணர்", "desc_en": "Score 10 perfect rounds", "desc_ta": "10 முழுமையான சுற்றுகள்"},
	{"code": "streak_7", "icon": "local_fire_department", "en": "Faithful Week", "ta": "உண்மையுள்ள வாரம்", "desc_en": "Keep a 7-day streak", "desc_ta": "7 நாள் தொடர்ச்சி"},
	{"code": "streak_30", "icon": "whatshot", "en": "Steadfast", "ta": "உறுதியானவர்", "desc_en": "Keep a 30-day streak", "desc_ta": "30 நாள் தொடர்ச்சி"},
	{"code": "xp_1000", "icon": "school", "en": "Scholar", "ta": "கல்விமான்", "desc_en": "Earn 1,000 XP", "desc_ta": "1,000 XP பெறுங்கள்"},
	{"code": "xp_5000", "icon": "workspace_premium", "en": "Sage", "ta": "ஞானி", "desc_en": "Earn 5,000 XP", "desc_ta": "5,000 XP பெறுங்கள்"},
	{"code": "battle_win_1", "icon": "sports_martial_arts", "en": "First Victory", "ta": "முதல் வெற்றி", "desc_en": "Win a Bible Battle", "desc_ta": "ஒரு வேதாகமப் போரில் வெல்லுங்கள்"},
	{"code": "battle_win_10", "icon": "emoji_events", "en": "Champion", "ta": "சாம்பியன்", "desc_en": "Win 10 Bible Battles", "desc_ta": "10 வேதாகமப் போர்களில் வெல்லுங்கள்"},
	{"code": "plan_first", "icon": "menu_book", "en": "Finisher", "ta": "நிறைவு செய்தவர்", "desc_en": "Finish a reading plan", "desc_ta": "ஒரு வாசிப்புத் திட்டத்தை முடியுங்கள்"},
	{"code": "plan_5", "icon": "workspace_premium", "en": "Faithful Reader", "ta": "உண்மையுள்ள வாசகர்", "desc_en": "Finish 5 reading plans", "desc_ta": "5 வாசிப்புத் திட்டங்களை முடியுங்கள்"},
	{"code": "plan_streak_7", "icon": "local_fire_department", "en": "Daily Bread", "ta": "அன்றாட அப்பம்", "desc_en": "Read a plan 7 days in a row", "desc_ta": "7 நாள் தொடர்ந்து திட்டம் வாசியுங்கள்"},
	{"code": "bible_year", "icon": "auto_awesome", "en": "Whole Bible", "ta": "முழு வேதாகமம்", "desc_en": "Finish Bible in a Year", "desc_ta": "ஒரு வருடத்தில் வேதாகமம் முடியுங்கள்"},
	{"code": "bir_1200", "icon": "trending_up", "en": "Rising Star", "ta": "உயரும் நட்சத்திரம்", "desc_en": "Reach 1,200 BIR", "desc_ta": "1,200 BIR அடையுங்கள்"},
	{"code": "memory_1", "icon": "favorite", "en": "First Verse", "desc_en": "Learn your first memory verse"},
	{"code": "memory_20", "icon": "auto_stories", "en": "Hidden in My Heart", "desc_en": "Learn 20 memory verses"},
	{"code": "memory_100", "icon": "workspace_premium", "en": "Living Word", "desc_en": "Learn 100 memory verses"},
	{"code": "review_10", "icon": "replay", "en": "Faithful Reviewer", "desc_en": "Review learned verses 10 times"},
	{"code": "quiz_10", "icon": "quiz", "en": "Quiz Regular", "desc_en": "Finish 10 quizzes"},
	{"code": "chapters_50", "icon": "menu_book", "en": "Bible Reader", "desc_en": "Read 50 Bible chapters"},
]

#: Badge shelf groups (the app groups badges by app area).
BADGE_GROUPS = {
	"first_game": "Games", "verse_20": "Games", "character_20": "Games", "who_said_20": "Games",
	"scramble_20": "Games", "treasure_5": "Games", "explorer": "Games", "perfect_1": "Games", "perfect_10": "Games",
	"battle_win_1": "Games", "battle_win_10": "Games", "bir_1200": "Games",
	"streak_7": "Streaks", "streak_30": "Streaks", "xp_1000": "XP", "xp_5000": "XP",
	"plan_first": "Reading plans", "plan_5": "Reading plans", "plan_streak_7": "Reading plans", "bible_year": "Reading plans",
	"chapters_50": "Bible reading",
	"memory_1": "Memory verses", "memory_20": "Memory verses", "memory_100": "Memory verses", "review_10": "Memory verses",
	"quiz_10": "Quiz",
}


def _badge_context(user: str, profile) -> dict:
	from truth_of_bible.rewards import engine as rewards

	from truth_of_bible.reading_plans.stats import plan_dates, streaks

	stats = _json(profile.stats, {})
	rating = frappe.db.get_value("TOB Bible Battle Rating", user, ["bir", "wins"], as_dict=True) or {}
	from truth_of_bible.xp import engine as xp_engine

	finished = frappe.get_all("TOB User Reading Plan", filters={"user": user, "status": "Completed"}, pluck="plan")
	year_plan = frappe.db.get_value("TOB Reading Plan", {"title": "Bible in a Year"}, "name")
	memory = frappe.db.sql(
		"""select count(*), coalesce(sum(reviews),0) from `tabTOB Memory Verse Progress` where user=%s and status='Learned'""", user
	)[0]
	return {
		"stats": stats,
		"played": profile.games_played or 0,
		"perfect": profile.perfect_rounds or 0,
		"xp": profile.total_xp or 0,
		"streak": max(rewards.streak(user), xp_engine.streak(user)),
		"memory_learned": int(memory[0] or 0),
		"memory_reviews": int(memory[1] or 0),
		"quizzes": frappe.db.count("TOB Game XP Ledger", {"user": user, "source": "quiz_completed"}),
		"chapters": frappe.db.count("TOB Game XP Ledger", {"user": user, "source": "read_chapter"}),
		"wins": rating.get("wins") or 0,
		"bir": rating.get("bir") or 0,
		"plans_done": len(set(finished)),
		"plan_streak": streaks(plan_dates(user))[1],
		"bible_year": bool(year_plan and year_plan in finished),
	}


def _badge_progress(code: str, c: dict) -> tuple[int, int]:
	"""(current, target) for one badge — the locked badge's progress bar."""
	s = c["stats"]
	correct = lambda g: (s.get(g) or {}).get("correct", 0)  # noqa: E731
	played = lambda g: (s.get(g) or {}).get("played", 0)  # noqa: E731
	return {
		"first_game": (c["played"], 1),
		"verse_20": (correct("verse"), 20),
		"character_20": (correct("character"), 20),
		"who_said_20": (correct("who_said"), 20),
		"scramble_20": (correct("scramble"), 20),
		"treasure_5": (played("treasure"), 5),
		"explorer": (sum(1 for g in GAMES if played(g)), len(GAMES)),
		"perfect_1": (c["perfect"], 1),
		"perfect_10": (c["perfect"], 10),
		"streak_7": (c["streak"], 7),
		"streak_30": (c["streak"], 30),
		"xp_1000": (c["xp"], 1000),
		"xp_5000": (c["xp"], 5000),
		"battle_win_1": (c["wins"], 1),
		"battle_win_10": (c["wins"], 10),
		"bir_1200": (c["bir"], 1200),
		"plan_first": (c["plans_done"], 1),
		"plan_5": (c["plans_done"], 5),
		"plan_streak_7": (c["plan_streak"], 7),
		"bible_year": (1 if c["bible_year"] else 0, 1),
		"memory_1": (c["memory_learned"], 1),
		"memory_20": (c["memory_learned"], 20),
		"memory_100": (c["memory_learned"], 100),
		"review_10": (c["memory_reviews"], 10),
		"quiz_10": (c["quizzes"], 10),
		"chapters_50": (c["chapters"], 50),
	}.get(code, (0, 1))


def badge_defs() -> list[dict]:
	"""The badges as the admin set them in TOB XP Badge (title,
	description, icon, group, target, on/off), in their order. BADGES above
	only supplies the codes the server can count and the first-time
	defaults (xp.engine.seed copies them into Frappe)."""
	known = {b["code"]: b for b in BADGES}
	try:
		rows = frappe.get_all(
			"TOB XP Badge", fields=["code", "title", "description", "icon", "group", "target", "enabled", "sort_order"],
			order_by="sort_order asc, creation asc", limit_page_length=0,
		)
	except Exception:
		rows = []
	seen, out = set(), []
	for r in rows:
		if r.code not in known:
			continue
		seen.add(r.code)
		if not r.enabled:
			continue
		b = known[r.code]
		out.append({
			"code": r.code, "title": r.title or b["en"], "description": r.description or b["desc_en"],
			"icon": r.icon or b["icon"], "group": r.group or BADGE_GROUPS.get(r.code, "Other"), "target": r.target or 0,
		})
	for b in BADGES:  # not in Frappe yet (before the first migrate): built-in text
		if b["code"] not in seen:
			out.append({"code": b["code"], "title": b["en"], "description": b["desc_en"], "icon": b["icon"],
						"group": BADGE_GROUPS.get(b["code"], "Other"), "target": 0})
	return out


def _progress_of(b: dict, c: dict) -> tuple[int, int]:
	current, default_target = _badge_progress(b["code"], c)
	return int(current or 0), max(1, int(b.get("target") or default_target))


def _badge_row(b: dict, earned_on: str | None, ctx: dict | None = None) -> dict:
	current, target = _progress_of(b, ctx) if ctx else (0, max(1, int(b.get("target") or 1)))
	return {
		"code": b["code"], "icon": b["icon"], "title": b["title"], "description": b["description"],
		"earned": bool(earned_on), "earned_on": earned_on, "group": b["group"],
		"progress": min(current, target), "target": target,
	}


def check_badges(user: str, language: str = "en") -> list[dict]:
	"""Awards any newly met badges (+XP each) and returns them."""
	profile = get_profile(user)
	earned = _json(profile.badges, {})
	ctx = _badge_context(user, profile)
	new = []
	for b in badge_defs():
		if b["code"] in earned:
			continue
		current, target = _progress_of(b, ctx)
		if current < target:
			continue
		earned[b["code"]] = nowdate()
		new.append(b)
	if not new:
		return []
	profile = get_profile(user, lock=True)
	earned = _json(profile.badges, {})
	new = [b for b in new if b["code"] not in earned]
	if not new:
		return []
	earned.update({b["code"]: nowdate() for b in new})
	profile.badges = json.dumps(earned)
	profile.save(ignore_permissions=True)
	from truth_of_bible.xp import engine as xp_engine

	badge_xp = xp_engine.settings()["badge_xp"]
	for b in new:
		award_xp(user, badge_xp, "badge", f"Badge: {b['title']}", f"badge:{b['code']}", category="Badges")
	return [_badge_row(b, earned[b["code"]], ctx) for b in new]


def badges(user: str, language: str = "en") -> list[dict]:
	"""Every enabled badge, earned or with its progress. Titles are the
	admin's (English); the app translates them like other content."""
	profile = get_profile(user)
	earned = _json(profile.badges, {})
	ctx = _badge_context(user, profile)
	return [_badge_row(b, earned.get(b["code"]), ctx) for b in badge_defs()]


# --- daily missions -------------------------------------------------------


def missions(user: str, language: str = "en", award: bool = True) -> dict:
	"""Today's missions — app-wide now (TOB XP Mission), not only games."""
	from truth_of_bible.xp import engine as xp_engine

	return xp_engine.missions(user, language, award)


# --- Bible Battle ----------------------------------------------------------


def on_battle_finished(battle) -> None:
	"""Called from bible_battle.engine._finalize_battle. Never raises into
	the battle — progress is a bonus, the battle result is what matters."""
	from truth_of_bible.rewards import engine as rewards

	for slot in ("player_1", "player_2"):
		user = battle.get(slot)
		if not user:
			continue
		try:
			if not battle.winner:
				outcome = "draw"
			else:
				outcome = "win" if battle.winner == user else "loss"
			award_xp(user, BATTLE_XP[outcome], "battle", f"Bible Battle — {outcome}", f"battle:{battle.name}", battle.name)
			rewards._award_rule(user, "play_game")
			check_badges(user)
			missions(user)
		except Exception:
			errors.log_error(title="Bible Battle progress", message=frappe.get_traceback())


# --- leaderboard ------------------------------------------------------------


def _image(path: str | None) -> str | None:
	"""A photo's whole address: uploaded photos are saved as /files/…, which an app can't open by itself."""
	path = (path or "").strip()
	return get_url(path) if path.startswith("/files/") else path or None


def _since(period: str):
	if period == "week":
		return add_days(getdate(nowdate()), -6)
	if period == "month":
		return add_days(getdate(nowdate()), -29)
	return None


#: A person's country on the leaderboard: the one the app last sent, else the one on their profile.
_COUNTRY = "coalesce(nullif(p.country, ''), upper(c.code))"


def xp_engine_held() -> set:
	from truth_of_bible.xp import engine as xp_engine

	return xp_engine.held_users()


def leaderboard(user: str, board: str = "xp", period: str = "week", country: str | None = None, limit: int = 50,
				category: str | None = None) -> dict:
	"""XP (or BIR) ranking. `category` narrows XP to one app area (Games,
	Memory verses, Quiz …); `country` to one country. Countries carry no
	preference: the list is every country that has players, A to Z by code."""
	country = (country or "").strip().upper() or None
	category = (category or "").strip() or None
	args: list = []
	if board == "bir":
		cond = f" and {_COUNTRY} = %s" if country else ""
		if country:
			args.append(country)
		rows = frappe.db.sql(
			f"""select r.user, r.bir as score, {_COUNTRY} as country
			from `tabTOB Bible Battle Rating` r left join `tabTOB Game Profile` p on p.user = r.user
			left join `tabUser` u on u.name = r.user left join `tabCountry` c on c.name = u.country
			where r.games_played > 0{cond} order by r.bir desc, r.wins desc""",
			args, as_dict=True,
		)
	else:
		since = _since(period)
		if since:
			cond = " and l.creation >= %s"
			args.append(since)
		else:
			cond = ""
		if country:
			cond += f" and {_COUNTRY} = %s"
			args.append(country)
		if category:
			cond += " and l.category = %s"
			args.append(category)
		rows = frappe.db.sql(
			f"""select l.user, sum(l.xp) as score, {_COUNTRY} as country
			from `tabTOB Game XP Ledger` l left join `tabTOB Game Profile` p on p.user = l.user
			left join `tabUser` u on u.name = l.user left join `tabCountry` c on c.name = u.country
			where 1=1{cond} group by l.user, {_COUNTRY} having score > 0 order by score desc""",
			args, as_dict=True,
		)
	held = xp_engine_held() if board != "bir" else set()
	rows = [r for r in rows if r.user not in held or r.user == user]
	me = None
	for i, r in enumerate(rows):
		r["rank"] = i + 1
		if r.user == user:
			me = r
	top = rows[:limit]
	names = {}
	wanted = [r.user for r in top] + ([me.user] if me else [])
	if wanted:
		for u in frappe.get_all("User", filters={"name": ["in", wanted]}, fields=["name", "full_name", "user_image"]):
			names[u.name] = u
	xp_by_user = dict(frappe.get_all("TOB Game Profile", filters={"user": ["in", wanted or [""]]}, fields=["user", "total_xp"], as_list=True))

	def row(r):
		u = names.get(r.user) or {}
		return {
			"rank": r["rank"], "user": r.user, "name": u.get("full_name") or "Player", "image": _image(u.get("user_image")),
			"country": r.country, "score": int(r.score or 0), "level": level_info(int(xp_by_user.get(r.user) or 0))["level"],
			"is_me": r.user == user,
		}

	countries = frappe.db.sql(
		f"""select {_COUNTRY} as country, count(*) as players from `tabTOB Game Profile` p
		left join `tabUser` u on u.name = p.user left join `tabCountry` c on c.name = u.country
		where p.total_xp > 0 and {_COUNTRY} != '' group by {_COUNTRY} order by 1 asc""",
		as_dict=True,
	)
	return {
		"board": board, "period": period, "country": country, "category": category,
		"rows": [row(r) for r in top], "me": row(me) if me else None, "total": len(rows),
		"countries": [{"code": c.country, "players": c.players} for c in countries],
	}
