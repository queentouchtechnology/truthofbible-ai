"""App-wide XP for the signed-in user: My progress, the leaderboard for
every activity, badges and the XP history. Session-cookie auth; every call
acts for frappe.session.user only. See xp/engine.py and
games/arcade/progress.py.

Countries carry no preference anywhere: the leaderboard is everyone unless
the app asks for one country, and the country list is every country that
has people on the board."""

import frappe

from truth_of_bible.communication.auth import require_admin
from truth_of_bible.games.arcade import progress
from truth_of_bible.xp import engine

_PERIODS = ("week", "month", "all")


def _user() -> str:
	if frappe.session.user == "Guest":
		frappe.throw(frappe._("Please sign in to see your progress."), frappe.PermissionError)
	return frappe.session.user


def _rank(user: str, period: str, country: str | None = None):
	me = progress.leaderboard(user, "xp", period, country, limit=0)["me"]
	return me["rank"] if me else None


@frappe.whitelist(methods=["GET", "POST"])
def get_progress(country: str | None = None, language: str | None = None):
	"""Everything the My progress screen shows. `country` (the user's own,
	from the phone or profile) is saved for the leaderboard flag."""
	user = _user()
	profile = progress.get_profile(user, country, language)
	total = profile.total_xp or 0
	badges = progress.badges(user)
	earned = [b for b in badges if b["earned"]]
	locked = sorted((b for b in badges if not b["earned"]), key=lambda b: -(b["progress"] / max(1, b["target"])))
	return {
		"xp": total,
		"xp_left": max(0, total - (profile.get("spent_xp") or 0)),  # what was spent in Gate is gone here too
		"level": (level := progress.level_info(total, language or "en")),
		"levels": progress.levels(language or "en", level["level"]),
		"xp_today": progress.xp_today(user),
		"streak": engine.streak(user),
		"country": profile.country,
		"rank_world": _rank(user, "week"),
		"rank_country": _rank(user, "week", profile.country) if profile.country else None,
		"missions": engine.missions(user),
		"by_category": engine.xp_by_category(user, 7),
		"badges": {"earned": len(earned), "total": len(badges), "recent": earned[-3:], "next": locked[:1]},
	}


@frappe.whitelist(methods=["GET", "POST"])
def get_leaderboard(period: str = "week", category: str | None = None, country: str | None = None, limit: int = 50):
	"""XP ranking for everyone (or one category / one country)."""
	period = period if period in _PERIODS else "week"
	return progress.leaderboard(_user(), "xp", period, country, limit=max(1, min(int(limit or 50), 100)), category=category)


@frappe.whitelist(methods=["GET"])
def get_badges():
	return {"badges": progress.badges(_user())}


@frappe.whitelist(methods=["GET"])
def get_history(category: str | None = None, limit: int = 50, offset: int = 0):
	return {"entries": engine.history(_user(), category or None, limit, offset)}


@frappe.whitelist(methods=["GET"])
def get_rules():
	"""What earns XP — enabled rules only, for a "How to earn XP" sheet."""
	_user()
	return {"rules": [
		{"activity": r.activity, "label": r.label, "category": r.category, "xp": r.xp, "bonus_xp": r.bonus_xp, "daily_limit": r.daily_limit}
		for r in engine.rules().values() if r.enabled and (r.xp or r.activity == "game_round")
	]}


@frappe.whitelist(methods=["GET"])
def admin_summary():
	"""The XP rules admin screen's top strip. Rules themselves are edited
	through TOB XP Rule (System Manager)."""
	require_admin()
	return engine.admin_stats()
