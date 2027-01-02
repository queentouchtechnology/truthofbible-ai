"""Gate, the Bible game (Godot), on the same accounts and the same XP as the Truth Of Bible app.

- XP earned in Gate is a normal row in TOB Game XP Ledger (category "Gate game"), so it counts for the level and the
  leaderboard of both apps.
- Spending never lowers TOB Game Profile.total_xp. What was spent is in `spent_xp`; the XP left is total_xp - spent_xp.
  Every purchase is a ledger row with 0 XP and `spent`; giving something back is a row with minus `spent`.
- XP from Gate is reported by the phone. It never becomes Faith Points and never counts for invite rewards
  (rewards/engine.py), because those are worth money.
- The player's progress (TOB Game Profile.gate_save) is the game's own JSON; the server only keeps it. `gate_rev` stops
  two phones from overwriting each other.
"""

import json

import frappe
from frappe import _
from frappe.utils import cint, nowdate

from truth_of_bible import errors
from truth_of_bible.games.arcade import progress
from truth_of_bible.gate import city, missions, rules
from truth_of_bible.gate.defaults import NAMES, PRICES

SETTINGS = "TOB Gate Settings"
MISSION = "TOB XP Mission"
LEDGER = "TOB Game XP Ledger"
MAX_SAVE = 400_000
MAX_EARNED = 200
_NUMBERS = ("story_xp", "review_xp", "fun_xp", "task_most", "play_day", "day_most", "pass_mark")


def seed() -> None:
	"""after_migrate: fills an empty TOB Gate Settings once. Never changes what an admin has saved."""
	try:
		if frappe.db.get_single_value(SETTINGS, "prices"):
			return
		s = frappe.get_single(SETTINGS)
		for f in s.meta.fields:
			if f.default and not s.get(f.fieldname):
				s.set(f.fieldname, f.default)
		s.prices = PRICES
		s.save(ignore_permissions=True)
		frappe.db.commit()
	except Exception:
		errors.log_error(title="Gate: seeding settings failed", message=frappe.get_traceback())


def seed_city() -> None:
	"""after_migrate: fills the tables once, also on a site where the other settings are long in use, and adds what a new
	version of the game brings. Never changes what an admin has saved."""
	try:
		s = frappe.get_single(SETTINGS)
		changed = False
		if not cint(s.get("city_ready")):
			for f in s.meta.fields:
				if f.default and f.fieldname in (*city.RIDES, *city.NUMBERS, *city.LIFE) and not s.get(f.fieldname):
					s.set(f.fieldname, f.default)
			for kind, name, colour, stops in city.LINES if not s.get("city_lines") else ():
				s.append("city_lines", {"active": 1, "kind": kind, "line_name": name, "colour": colour,
										**{f"stop_{i}": stop for i, stop in enumerate(stops, 1)}})
			for kind, place in city.PLACES if not s.get("places") else ():
				s.append("places", {"active": 1, "kind": kind, "place": place})
			for moment, words in city.WORDS if not s.get("driver_words") else ():
				s.append("driver_words", {"active": 1, "moment": moment, "words": words})
			s.city_ready = changed = 1
		there = {r.thing for r in s.get("price_list") or []}
		prices, daily, _wrong = rules.read_prices(s.prices or PRICES)          # the prices of the old text field stay
		first, first_daily, _wrong = rules.read_prices(PRICES)
		parts = rules.parts(PRICES)
		for thing, price in {**first, **prices}.items():
			if thing not in there:
				s.append("price_list", {"part": parts.get(thing, "Other"), "title": NAMES.get(thing, thing), "thing": thing, "price": price,
										"daily": daily.get(thing, 0) if thing in prices else first_daily.get(thing, 0)})
				changed = 1
		if changed:
			s.save(ignore_permissions=True)
			frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		errors.log_error(title="Gate: filling the city tables failed", message=frappe.get_traceback())


def seed_missions() -> None:
	"""after_migrate: every mission and Bible event of the game is a row of TOB XP Mission. Adds only what is not there, with
	the XP that the owner had set in the old table of TOB Gate Settings. The daily missions of the app stay as they are."""
	try:
		there = set(frappe.get_all(MISSION, filters={"activity": ["like", "gate:%"]}, pluck="activity", limit_page_length=0))
		old = {}
		if frappe.db.table_exists("TOB Gate Mission"):
			old = {r.mission: r for r in frappe.get_all("TOB Gate Mission", filters={"parent": SETTINGS}, fields=["mission", "xp", "active"], limit_page_length=0)}
		for i, (kind, name, title, xp, verse) in enumerate(missions.rows(), 1):
			if "gate:" + name in there:
				continue
			was = old.get(name)
			frappe.get_doc({
				"doctype": MISSION, "kind": kind, "title": title, "activity": "gate:" + name, "verse": verse, "sort_order": 1000 + i,
				"xp": max(0, cint(was.xp)) if was else xp, "enabled": cint(was.active) if was else 1,
			}).insert(ignore_permissions=True)
		frappe.db.commit()
	except Exception:
		frappe.db.rollback()
		errors.log_error(title="Gate: filling the missions failed", message=frappe.get_traceback())


def _missions() -> dict:
	"""XP, verse and "closed" of every mission, by its name in the game."""
	rows = frappe.get_all(MISSION, filters={"activity": ["like", "gate:%"]}, fields=["activity", "xp", "verse", "enabled"], limit_page_length=0)
	return rules.missions(rows)


def _stops(row) -> list:
	return city.line_stops(row.kind, [row.get(f"stop_{i}") for i in range(1, city.MOST_STOPS + 1)])[0]


def _city(s) -> dict:
	"""Empty until seed_city() has run, so that the game uses its own plan and nothing is free by mistake."""
	if not cint(s.get("city_ready")):
		return {}
	lines = []
	for row in s.get("city_lines") or []:
		stops = _stops(row)
		if cint(row.active) and len(stops) > 1:
			lines.append({"kind": row.kind.lower(), "name": row.line_name, "colour": row.colour or "#191709", "stops": stops})
	words = {}
	for row in s.get("driver_words") or []:
		if cint(row.active) and row.words:
			words.setdefault(row.moment, []).append(row.words)
	return {
		"prices": {k: max(0, cint(s.get(k))) for k in city.RIDES},
		"horse_minutes": city.within(s.get("horse_minutes"), 1, 60),
		"gift_xp": max(0, cint(s.get("gift_xp"))),
		"vehicles_near": city.within(s.get("vehicles_near"), 2, 12),
		"tram_seconds": city.within(s.get("tram_seconds"), 20, 600),
		"life": {k: cint(s.get(k)) for k in city.LIFE},
		"lines": lines,
		"places": [{"kind": r.kind, "place": r.place} for r in s.get("places") or [] if cint(r.active)],
		"words": words,
	}


def settings() -> dict:
	s = frappe.get_cached_doc(SETTINGS)
	rows = s.get("price_list") or []
	if rows:
		prices = {r.thing: max(0, cint(r.price)) for r in rows}
		daily = {r.thing: cint(r.daily) for r in rows if cint(r.daily) > 0}
	else:
		prices, daily, _wrong = rules.read_prices(s.prices or PRICES)
	out = {k: cint(s.get(k)) for k in _NUMBERS}
	return {**out, "prices": prices, "daily": daily, **_missions(), "city": _city(s)}


def start(version: str = "") -> dict:
	"""What the game asks for when it opens, signed in or not."""
	s = frappe.get_cached_doc(SETTINGS)
	return {
		"maintenance": cint(s.maintenance),
		"maintenance_message": s.maintenance_message or _("Gate is being improved. Please come back soon."),
		"update": rules.update_state(version, s.latest_version, s.oldest_version),
		"update_message": s.update_message or _("A new version of Gate is ready."),
		"store_url": s.store_url or "",
		"accounts": cint(s.accounts),
		"settings": settings(),
	}


# --- XP ----------------------------------------------------------------------


def _today(user: str, source: str | None = None) -> int:
	cond, args = "", [user, rules.GAME, nowdate()]
	if source:
		cond = " and source = %s"
		args.append(source)
	return int(frappe.db.sql(
		f"select coalesce(sum(xp), 0) from `tabTOB Game XP Ledger` where user=%s and category=%s and creation >= %s{cond}", args
	)[0][0])


def _earn(user: str, earned: list, cfg: dict) -> list:
	"""Pays what the player earned. Returns the keys the phone should send again tomorrow (the day's most is reached)."""
	later, paid = [], 0
	known = lambda item: frappe.db.exists(LEDGER, {"user": user, "dedupe_key": "gate:" + item["key"]})
	today, play = _today(user), _today(user, "gate_play")
	for raw in earned[:MAX_EARNED]:
		item = rules.clean_earned(raw)
		if item is None:
			continue
		amount = rules.worth(item, cfg, play)
		if amount <= 0:
			if item["key"].startswith("play:") and item["xp"] > 0 and not known(item):  # today's most is reached: it waits
				later.append(item["key"])
			continue
		if cfg["day_most"] and today + amount > cfg["day_most"]:
			if not known(item):
				later.append(item["key"])
			continue
		kind = item["key"].split(":", 1)[0]
		got, why = progress.pay(user, amount, "gate_" + kind, item["title"] or "Gate", "gate:" + item["key"], category=rules.GAME)
		if why == "wait":
			later.append(item["key"])
		today += got
		paid += got
		if kind == "play":
			play += got
	later += [str(r.get("key")) for r in earned[MAX_EARNED:] if isinstance(r, dict)]
	if paid:
		from truth_of_bible.xp import engine as xp_engine

		xp_engine.give_badges(user)
	return later


def _spend(user: str, source: str, title: str, key: str, thing: str, spent: int) -> bool:
	"""One row of the shop. False when this very purchase was counted before. Call with the user locked."""
	if frappe.db.exists(LEDGER, {"user": user, "dedupe_key": key}):
		return False
	frappe.get_doc({
		"doctype": LEDGER, "user": user, "xp": 0, "spent": spent, "source": source, "category": rules.SHOP,
		"title": title, "dedupe_key": key, "session": thing,
	}).insert(ignore_permissions=True)
	profile = progress.get_profile(user, lock=True)
	profile.spent_xp = (profile.spent_xp or 0) + spent
	profile.save(ignore_permissions=True)
	return True


def owned(user: str) -> dict:
	"""{ref: thing} he has now: bought and not given back. For things of the city the ref is the thing itself."""
	rows = frappe.get_all(LEDGER, filters={"user": user, "category": rules.SHOP, "source": ["in", ["gate_buy", "gate_back"]]},
						  fields=["source", "session", "dedupe_key"], limit_page_length=0)
	back = {r.dedupe_key.split(":", 1)[1] for r in rows if r.source == "gate_back"}
	return {ref: r.session for r in rows if r.source == "gate_buy" and (ref := r.dedupe_key.split(":", 1)[1]) not in back}


def _rent(user: str, mine: dict, cfg: dict) -> int:
	"""Once a day: what his shops and houses bring. It is XP to spend, not XP earned: the level stays honest."""
	sum_ = sum(cfg["daily"].get(thing, 0) for thing in mine.values())
	if sum_ <= 0 or not _spend(user, "gate_rent", "Your properties", f"gate_rent:{nowdate()}", "", -sum_):
		return 0
	return sum_


def balance(user: str) -> dict:
	p = progress.get_profile(user)
	total, spent = cint(p.total_xp), cint(p.spent_xp)
	return {"xp": total, "xp_left": max(0, total - spent)}


def buy(user: str, thing: str, ref: str) -> dict:
	cfg = settings()
	ride = thing in city.RIDES
	price = (cfg["city"].get("prices", {}) if ride else cfg["prices"]).get(thing)
	if price is None or not rules.good_ref(ref):
		frappe.throw(_("This can't be bought."), frappe.ValidationError)
	progress._lock_user(user)
	done = frappe.db.exists(LEDGER, {"user": user, "dedupe_key": f"gate_buy:{ref}"})
	if not done:
		p = progress.get_profile(user, lock=True)
		if cint(p.total_xp) - cint(p.spent_xp) < price:
			return {"ok": 0, "missing": price - (cint(p.total_xp) - cint(p.spent_xp)), **balance(user)}
		_spend(user, "gate_ride" if ride else "gate_buy", city.RIDES[thing] if ride else NAMES.get(thing, thing), f"gate_buy:{ref}", thing, price)
	return {"ok": 1, **balance(user)}


def give_back(user: str, ref: str) -> dict:
	"""Takes a thing away and gives back what it cost when he bought it, even if the price is another one today."""
	progress._lock_user(user)
	row = frappe.db.get_value(LEDGER, {"user": user, "source": "gate_buy", "dedupe_key": f"gate_buy:{ref}"}, ["spent", "session", "title"], as_dict=True) if rules.good_ref(ref) else None
	if not row:
		return {"ok": 0, **balance(user)}
	_spend(user, "gate_back", f"{row.title}: given back", f"gate_back:{ref}", row.session, -cint(row.spent))
	return {"ok": 1, **balance(user)}


# --- progress ------------------------------------------------------------------


def sync(user: str, earned, save, rev: int) -> dict:
	"""The phone sends what was earned and its progress; it gets back the XP, what he owns and, when another phone was
	here in between (`newer`), that progress to join with its own and send again."""
	earned = json.loads(earned) if isinstance(earned, str) else earned
	if save is not None and not isinstance(save, str):
		save = json.dumps(save, ensure_ascii=False)
	progress._lock_user(user)
	cfg = settings()
	later = _earn(user, earned if isinstance(earned, list) else [], cfg)
	mine = owned(user)
	rent = _rent(user, mine, cfg)
	profile = progress.get_profile(user, lock=True)
	out = {"later": later, "rent": rent, "own": mine}
	stored = cint(profile.get("gate_rev"))
	if stored != cint(rev):
		out["newer"] = json.loads(profile.gate_save or "{}")
	elif save and save != profile.gate_save:
		if len(save) > MAX_SAVE or not isinstance(json.loads(save), dict):
			frappe.throw(_("This progress can't be saved."), frappe.ValidationError)
		stored += 1
		profile.gate_save, profile.gate_rev = save, stored
		profile.save(ignore_permissions=True)
	out["rev"] = stored
	return {**out, **balance(user)}
