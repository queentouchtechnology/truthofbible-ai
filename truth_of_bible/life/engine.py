"""Walk with Jesus (Life of Jesus → Walk with Jesus in the app).

One level for each of the 250 Gospel harmony events (TOB Life Event). A level is playable when it is switched on and has
moments. The 3D scenes run in the app from a zip of truth_of_bible/life/bundle, downloaded once and again only when its
version changes (TOB Life Settings). Verse text never comes from here: the app shows each verse from the member's own
Bible, so every language works the same way. Names on the films come from TOB Bible Name; a language with no row shows
no name tag."""

import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

import frappe
from frappe.utils import add_days, cint, date_diff, flt, get_url, getdate, now_datetime, nowdate

from truth_of_bible import errors

BUNDLE = Path(__file__).resolve().parent / "bundle"
CACHE = "tob_life:"
TTL = 300
DEFAULTS = {"unlock": 80, "order": 30, "order_slip": 6, "match": 35, "retell": 35, "retell_slip": 7, "review_n": 3}


def clear_cache() -> None:
	frappe.cache().delete_keys(CACHE)


def _cached(key, make):
	cache = frappe.cache()
	v = cache.get_value(CACHE + key)
	if v is None:
		v = make()
		cache.set_value(CACHE + key, v, expires_in_sec=TTL)
	return v


def _lang(language: str | None) -> str:
	return ((language or "en").replace("_", "-").split("-")[0] or "en").lower()


def _ui_lang(language: str | None) -> str:
	"""The member's language for scenes and titles, or English for everyone when TOB Life Settings says English only."""
	return "en" if settings().get("english_only") else _lang(language)


def _tr(rows, field: str, lang: str, english: str | None, fallback: bool = True) -> str:
	if lang == "en":
		return english or ""
	for r in rows or []:
		if _lang(r.get("language")) == lang and (r.get("field") or "title") == field and r.get("text"):
			return r["text"]
	return (english or "") if fallback else ""


# --- settings --------------------------------------------------------------


LOOKS = {"Day": "day", "Evening": "dusk", "Night": "night", "Storm": "storm", "Sorrow": "sorrow", "Darkness at noon": "darkness",
		 "Dawn": "dawn", "Heaven light": "heaven", "Festival": "festival"}
_SAY = re.compile(r"^\s*(.+?\d+:\d+)\s*:\s*(\S.*)$")


def _say(text: str | None) -> dict:
	"""What people say on the map: one line per verse, "Luke 1:1: [tell] words" → {"Luke 1:1": "[tell] words"}."""
	out = {}
	for line in (text or "").splitlines():
		m = _SAY.match(line)
		if m:
			out[m.group(1).strip()] = m.group(2).strip()
	return out


def _num(value, fallback: int) -> int:
	"""A setting that may be left empty: empty means the fallback, never zero."""
	return max(0, cint(value)) if value not in (None, "") else fallback


def settings() -> dict:
	def make():
		s = frappe.get_cached_doc("TOB Life Settings")
		days = [cint(x) for x in (s.review_days or "1,3,7").split(",") if cint(x) > 0] or [1, 3, 7]
		return {
			"enabled": cint(s.enabled), "unlock": cint(s.unlock_score) or 80, "order": cint(s.order_points),
			"order_slip": cint(s.order_slip), "match": cint(s.match_points), "retell": cint(s.retell_points),
			"retell_slip": cint(s.retell_slip), "review_days": days, "review_n": cint(s.review_questions) or 3,
			"bundle_url": s.bundle_url or "", "bundle_version": s.bundle_version or "", "bundle_size": cint(s.bundle_size),
			"map_talks": cint(s.get("map_talks")), "map_return": (s.get("map_return") or "").strip(),
			"english_only": cint(s.get("english_only")),
			"map_welcome": (s.get("map_welcome") or "").strip(), "talk_lines": (s.get("talk_lines") or "").strip(),
			"talk_mode": "bible" if (s.get("talk_mode") or "") == "Bible verses" else "written", "return_say": _say(s.get("map_return_say")),
			"sound_on": cint(s.get("sound_on")), "music_on": cint(s.get("music_on")),
			"sound_volume": max(0, min(100, cint(s.get("sound_volume")) if s.get("sound_volume") is not None else 70)),
			# Real animals and plants: an empty number means the scene's own fallback.
			"models": {"on": cint(s.get("models_on")), "plants": cint(s.get("plants_on")),
					   "max": _num(s.get("models_max"), 150), "each": _num(s.get("models_each"), 70), "birds": _num(s.get("birds_max"), 60),
					   "trees": _num(s.get("trees_max"), 24), "rocks": _num(s.get("rocks_max"), 400), "dress": _num(s.get("dress_pct"), 100),
					   "first": (s.get("models_first") or "").strip(), "wait": _num(s.get("models_wait"), 3),
					   "forest": cint(s.get("forest_on")), "ftrees": _num(s.get("forest_trees"), 24)},
			# Picture quality: how sharp the scenes are drawn (1 = normal, 2 = sharp, 3 = sharpest).
			"quality": {"scene": flt(s.get("sharp_scene")) or 2, "map": flt(s.get("sharp_map")) or 2, "min": flt(s.get("sharp_min")) or 1},
		}
	s = _cached("settings", make)
	if not (s["order"] or s["match"] or s["retell"]):
		s.update({k: v for k, v in DEFAULTS.items() if k in ("order", "match", "retell", "order_slip", "retell_slip")})
	return s


def app_settings() -> dict:
	"""What the app needs before it opens: on/off and the scene files."""
	s = settings()
	return {"enabled": bool(s["enabled"]), "bundle_url": get_url(s["bundle_url"]) if s["bundle_url"] else "",
			"bundle_version": s["bundle_version"], "bundle_size": s["bundle_size"]}


# --- content ---------------------------------------------------------------


def _events() -> list[dict]:
	def make():
		rows = frappe.get_all("TOB Life Event", fields=["level", "title", "refs", "enabled", "map_mark", "map_route", "map_way", "map_side", "map_talk", "map_say"], order_by="level asc")
		with_moments = set(frappe.get_all("TOB Life Moment", filters={"parenttype": "TOB Life Event"}, pluck="parent", distinct=True))
		tr = {}
		for t in frappe.get_all("TOB Life Translation", filters={"parenttype": "TOB Life Event"},
								fields=["parent", "language", "field", "text"]):
			tr.setdefault(t.parent, []).append(t)
		return [{"n": cint(r.level), "title": r.title, "mark": r.map_mark or "", "route": r.map_route or "", "way": r.map_way or "", "side": r.map_side or "",
				 "talk": (r.map_talk or r.refs or "").strip(), "say": _say(r.map_say), "playable": bool(cint(r.enabled) and str(r.level) in with_moments), "tr": tr.get(str(r.level), [])}
				for r in rows]
	return _cached("events", make)


def _eras() -> list[dict]:
	def make():
		rows = frappe.get_all("TOB Life Era", fields=["name", "era", "numeral", "title", "line", "first_level", "last_level", "look"],
							  order_by="era asc")
		tr = {}
		for t in frappe.get_all("TOB Life Translation", filters={"parenttype": "TOB Life Era"},
								fields=["parent", "language", "field", "text"]):
			tr.setdefault(t.parent, []).append(t)
		return [{**r, "tr": tr.get(r.name, [])} for r in rows]
	return _cached("eras", make)


def names(language: str | None) -> dict:
	"""Name tags in one language. English always has one; another language only where a row exists."""
	lang = _ui_lang(language)

	def make():
		rows = frappe.get_all("TOB Bible Name", fields=["name", "label"])
		if lang == "en":
			return {r.name: r.label for r in rows}
		out = {}
		for t in frappe.get_all("TOB Life Translation", filters={"parenttype": "TOB Bible Name"},
								fields=["parent", "language", "text"]):
			if _lang(t.language) == lang and t.text:
				out[t.parent] = t.text
		return out
	return _cached("names:" + lang, make)


def _era_of(n: int, eras: list) -> int:
	for i, e in enumerate(eras):
		if cint(e["first_level"]) <= n <= cint(e["last_level"]):
			return i
	return max(0, len(eras) - 1)


# --- progress --------------------------------------------------------------


def _progress(user: str) -> dict:
	rows = frappe.get_all("TOB Life Progress", filters={"user": user},
						  fields=["name", "level", "status", "best_score", "next_review", "review_step"])
	return {cint(r.level): r for r in rows}


def home(user: str | None, language: str | None = None) -> dict:
	lang, s, eras = _ui_lang(language), settings(), _eras()
	prog = _progress(user) if user else {}
	today, levels, open_found = getdate(nowdate()), [], False
	for e in _events():
		p = prog.get(e["n"])
		done = bool(p and p.status == "Done")
		if not e["playable"]:
			state = "done" if done else "soon"
		elif done:
			state = "done"
		elif not open_found:
			state, open_found = "now", True
		else:
			state = "lock"
		due = bool(done and p.next_review and getdate(p.next_review) <= today)
		levels.append({"n": e["n"], "title": _tr(e["tr"], "title", lang, e["title"]), "era": _era_of(e["n"], eras),
					   "state": state, "score": cint(p.best_score) if p else None, "due": due, "mark": e["mark"],
					   "route": e["route"], "way": e["way"], "side": e["side"], "talk": e["talk"] if s["map_talks"] else ""})
	# The people's own words on the map, by the verses each group talks about (the map looks them up by those refs).
	say = {}
	if s["map_talks"] and s["talk_mode"] == "written":
		say = {e["talk"]: e["say"] for e in _events() if e["talk"] and e["say"]}
		if s["map_return"] and s["return_say"]:
			say[s["map_return"]] = s["return_say"]
	xp = 0
	if user:
		xp = cint(frappe.db.sql("select coalesce(sum(xp), 0) from `tabTOB Game XP Ledger` where user=%s and category=%s",
								(user, "Life of Jesus"))[0][0])
	return {
		"lang": lang,
		"eras": [{"numeral": e["numeral"], "title": _tr(e["tr"], "title", lang, e["title"]),
				  "line": _tr(e["tr"], "line", lang, e["line"]), "look": LOOKS.get(e.get("look") or "", "day")} for e in eras],
		"levels": levels,
		"say": say,
		"stats": {"done": sum(1 for l in levels if l["state"] == "done"), "playable": sum(1 for e in _events() if e["playable"]),
				  "xp": xp, "due": sum(1 for l in levels if l["due"])},
		"settings": {**{k: s[k] for k in DEFAULTS}, "review_days": s["review_days"], "map_return": s["map_return"] if s["map_talks"] else "",
			"sound_on": s["sound_on"], "music_on": s["music_on"], "sound_volume": s["sound_volume"], "english_only": s["english_only"], "models": s["models"], "talk_mode": s["talk_mode"], "talk_lines": s["talk_lines"] if s["map_talks"] else "",
			"map_welcome": s["map_welcome"] if (lang == "en" or s["map_welcome"] != "Welcome to Jerusalem") else ""},
	}


def _idx(value: str | None, n: int) -> list[int] | None:
	try:
		v = [int(x) - 1 for x in (value or "").split(",") if x.strip()]
		return v if sorted(v) == list(range(n)) else None
	except ValueError:
		return None


def _film(text: str | None):
	try:
		return json.loads(text) if text and text.strip() else {}
	except ValueError:
		return {}


def _at(text: str | None):
	t = (text or "").strip()
	if not t:
		return None
	if "," in t:
		try:
			return [float(x) for x in t.strip("[]").split(",")][:3]
		except ValueError:
			return None
	return t


def level(user: str | None, n: int, language: str | None = None, review: bool = False) -> dict:
	lang, s, n = _ui_lang(language), settings(), cint(n)

	def make():
		if not frappe.db.exists("TOB Life Event", str(n)):
			return None
		d = frappe.get_doc("TOB Life Event", str(n))
		# The level's look: its road, and every film with no time of its own.
		look = LOOKS.get(d.get("look") or "")
		road, films = _film(d.road), [_film(m.film) for m in d.moments]
		if look:
			if isinstance(road, dict):
				road["time"] = look
			for f in films:
				if isinstance(f, dict) and not f.get("time"):
					f["time"] = look
		return {"n": cint(d.level), "title": d.title, "refs": d.refs or "", "enabled": cint(d.enabled),
				"tr": [t.as_dict() for t in d.translations], "road": road, "order": d.order_list, "match": d.match_list,
				"moments": [{"ref": m.reference, "name": m.name_key or "", "place": m.place_key or "", "pin": m.pin or "",
							 "at": _at(m.at), "fly": m.fly or None, "film": films[i],
							 "also": [r.strip() for r in (m.read_also or "").split(",") if r.strip()]} for i, m in enumerate(d.moments)]}
	d = _cached(f"level:{n}", make)
	if not d or not d["enabled"] or not d["moments"]:
		frappe.throw(frappe._("This level is coming soon."), frappe.DoesNotExistError)
	k = len(d["moments"])
	import random

	rnd = random.Random(f"{user}:{n}:{nowdate()}")
	order = _idx(d["order"], k) or rnd.sample(range(k), k)
	match = _idx(d["match"], k) or rnd.sample(range(k), k)
	if review:
		match = rnd.sample(range(k), k)
	nxt = next((e for e in _events() if e["n"] > n), None)
	return {
		"n": d["n"], "title": _tr(d["tr"], "title", lang, d["title"]), "refs": d["refs"],
		"road": {**d["road"], "seed": d["n"]}, "moments": d["moments"], "order": order, "match": match,
		"names": names(lang), "review": bool(review), "review_n": s["review_n"],
		"settings": {k2: s[k2] for k2 in ("unlock", "order", "order_slip", "match", "retell", "retell_slip")},
		"next": {"n": nxt["n"], "title": _tr(nxt["tr"], "title", lang, nxt["title"]), "has": nxt["playable"]} if nxt else None,
	}


def _score(s: dict, k: int, slips: int, rslips: int, tries: list) -> int:
	"""The same sum the scene shows: Order and Retell lose points for slips; Match pays less after a wrong first try."""
	per = s["match"] / max(1, k)
	m = sum(per if t == 1 else per * .43 if t == 2 else per * .14 for t in (tries or [])[:k])
	o = max(0, s["order"] - s["order_slip"] * max(0, slips))
	r = max(0, s["retell"] - s["retell_slip"] * max(0, rslips))
	return min(100, round(o + round(m) + r))


def save_result(user: str, payload: dict) -> dict:
	s, n = settings(), cint(payload.get("n"))
	d = level(user, n)  # throws for a level that is not playable
	k, days = len(d["moments"]), s["review_days"]
	name = frappe.db.get_value("TOB Life Progress", {"user": user, "level": n})
	p = frappe.get_doc("TOB Life Progress", name) if name else frappe.get_doc(
		{"doctype": "TOB Life Progress", "user": user, "level": n, "status": "Learning"})
	today, xp, next_days = getdate(nowdate()), 0, None
	from truth_of_bible.xp import engine as xp_engine

	if payload.get("kind") == "review":
		asked = max(1, min(cint(payload.get("asked")) or 1, k))
		right = max(0, min(cint(payload.get("right")), asked))
		due = p.status == "Done" and p.next_review and getdate(p.next_review) <= today
		if due and right * 100 >= s["unlock"] * asked:
			step = cint(p.review_step) + 1
			p.review_step, p.reviews = step, cint(p.reviews) + right
			xp = xp_engine.record(user, "life_event_review", d["title"], f"life:{n}", once_key=f"{n}:{step}")
			if step < len(days):
				next_days, p.next_review = days[step], add_days(today, days[step])
			else:
				p.next_review = None
		elif due:
			next_days, p.next_review = 1, add_days(today, 1)
		elif p.next_review:
			next_days = max(1, date_diff(p.next_review, today))
	else:
		tries = [cint(t) for t in (payload.get("tries") or [])]
		sc = _score(s, k, cint(payload.get("slips")), cint(payload.get("rslips")), tries)
		p.last_score, p.plays = sc, cint(p.plays) + 1
		p.best_score = max(cint(p.best_score), sc)
		p.stages = json.dumps({"order": payload.get("order"), "match": payload.get("match"), "retell": payload.get("retell"),
							   "score": sc})
		if sc >= s["unlock"] and p.status != "Done":
			p.status, p.learned_on, p.review_step = "Done", now_datetime(), 0
			p.next_review, next_days = add_days(today, days[0]), days[0]
			xp = xp_engine.record(user, "life_event_done", d["title"], f"life:{n}", once_key=str(n))
		elif p.status == "Done" and p.next_review:
			next_days = max(1, date_diff(p.next_review, today))
	p.flags.ignore_permissions = True
	p.save()
	return {"xp": cint(xp), "next_days": next_days, "where": "cloud", "guest": False, "score": cint(p.last_score)}


# --- scene files -----------------------------------------------------------


def _zip_bundle() -> tuple[bytes, str]:
	"""A zip of the bundle folder that is the same bytes for the same files, so the version only changes with them."""
	buf, h = io.BytesIO(), hashlib.sha1()
	with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
		for f in sorted(p for p in BUNDLE.rglob("*") if p.is_file()):
			rel = f.relative_to(BUNDLE).as_posix()
			data = f.read_bytes()
			h.update(rel.encode() + b"\0" + data)
			info = zipfile.ZipInfo(rel, date_time=(2026, 1, 1, 0, 0, 0))
			info.compress_type = zipfile.ZIP_DEFLATED
			z.writestr(info, data)
	return buf.getvalue(), h.hexdigest()[:10]


def sync_bundle() -> None:
	"""after_migrate: with Use the scene files that come with the server on, the zip of truth_of_bible/life/bundle becomes
	a public file and the settings point at it. With it off, the admin's own zip is used as it is."""
	try:
		if not frappe.db.exists("DocType", "TOB Life Settings") or not BUNDLE.exists():
			return
		s = frappe.get_doc("TOB Life Settings")
		# Own zip only when one is uploaded: with the box off and no zip, phones got no scenes at all
		# ("Could not get the scenes"), so the built-in files are used instead.
		if not cint(s.use_built_in) and s.bundle:
			url = s.bundle
			if url != (s.bundle_url or ""):
				size = cint(frappe.db.get_value("File", {"file_url": url}, "file_size")) if url else 0
				frappe.db.set_value("TOB Life Settings", None, {
					"bundle_url": url, "bundle_size": size,
					"bundle_version": s.bundle_version or hashlib.sha1(url.encode()).hexdigest()[:10]})
				clear_cache()
			return
		data, version = _zip_bundle()
		if version == s.bundle_version and s.bundle_url and frappe.db.exists("File", {"file_url": s.bundle_url}):
			return
		file_name = f"walk-with-jesus-{version}.zip"
		url = frappe.db.get_value("File", {"file_name": file_name, "is_private": 0}, "file_url")
		if not url:
			doc = frappe.get_doc({"doctype": "File", "file_name": file_name, "is_private": 0, "content": data})
			doc.insert(ignore_permissions=True)
			url = doc.file_url
		frappe.db.set_value("TOB Life Settings", None, {"bundle_url": url, "bundle_version": version, "bundle_size": len(data)})
		frappe.db.commit()
		clear_cache()
	except Exception:
		errors.log_error(title="Walk with Jesus: scene files sync failed", message=frappe.get_traceback())
