"""Memory verses for everyone — no teacher; a verse is learned only by a
real recitation that passes the automatic check.

How a check works (check_recitation):
1. The app hides the verse; the user says it (the phone's own speech
   recognition turns the voice into words — the recording never leaves the
   phone) or types it from memory.
2. The app sends only the words. The server takes the verse text itself
   from the web Bible database in the user's own Bible version (the admin's
   "part to learn" for that version when one is set) and compares, in
   order, with memory_verses.match. Only when the server has no copy of that
   version does it fall back to the text the app showed, and says so.
3. Pass mark from TOB Memory Verse Settings (per language when set). A pass
   marks the verse learned (+XP once) or, when it was due, counts a review
   (+XP) and schedules the next one (review_days).

Collection names, verse references, parts and meanings all live in Frappe
(TOB Memory Verse Collection / TOB Memory Verse); translations of titles and
meanings use TOB Content Translation like every other content.
"""

import json

import frappe
from frappe import _
from frappe.utils import add_days, getdate, now_datetime, nowdate

from truth_of_bible import errors
from truth_of_bible.memory_verses import match
from truth_of_bible.social import verse_reference

VERSE = "TOB Memory Verse"
COLLECTION = "TOB Memory Verse Collection"
PROGRESS = "TOB Memory Verse Progress"
MAX_PERSONAL = 200


# --- settings ----------------------------------------------------------------


def settings():
	return frappe.get_cached_doc("TOB Memory Verse Settings")


def _require_enabled():
	if not settings().enabled:
		frappe.throw(_("Memory verses are switched off right now."), frappe.ValidationError)


def pass_mark(language: str | None, method: str = "typed") -> int:
	"""The language's own mark, else the voice mark (phones mishear) or the typing mark."""
	s = settings()
	language = (language or "").strip().lower()
	for row in s.get("pass_marks") or []:
		if (row.language or "").lower() == language and row.pass_mark:
			return max(1, min(100, int(row.pass_mark)))
	mark = (s.get("voice_pass_mark") or 80) if method == "voice" else (s.default_pass_mark or 90)
	return max(1, min(100, int(mark)))


# --- verse text from the server's own Bible -------------------------------


def _bible_text(reference: str, version: str | None) -> tuple[str | None, str | None]:
	"""(text, language) of `reference` in `version` from the web Bible
	database, or (None, None) when the server has no copy of it."""
	parsed = verse_reference.parse(reference or "")
	if not parsed or not version:
		return None, None
	try:
		import os

		from truth_of_bible.api import bible_web
		from truth_of_bible.bible_web import queries as Q

		path = frappe.db.get_single_value("TOB Website Settings", "bible_db_path") or "private/bible/tob_bible_web.db"
		if not os.path.isabs(path):
			path = frappe.get_site_path(path)
		if not os.path.exists(path):
			return None, None  # (checked first: bible_web._db() would show an error message to the user)
		con = bible_web._db()
		book = verse_reference.BOOKS.index(parsed["bible_book"]) + 1
		rows = Q.passage(con, version, book, parsed["chapter"], parsed["verse_start"], parsed["verse_end"])
		if not rows:
			return None, None
		lang = None
		try:
			lang = Q._version(con, version)["lang"]
		except Exception:
			pass
		return " ".join((r.get("text") or "").strip() for r in rows).strip() or None, lang
	except Exception:
		return None, None


def _part_for(verse, version: str | None) -> str | None:
	try:
		parts = json.loads(verse.memory_part) if verse.memory_part else {}
	except ValueError:
		parts = {}
	part = parts.get(version or "") if isinstance(parts, dict) else None
	if isinstance(part, dict) and (part.get("text") or "").strip():
		return part["text"].strip()
	return None


def target_text(verse, version: str | None, shown_text: str | None) -> tuple[str, str, str | None]:
	"""(text to say, where it came from, Bible language)."""
	part = _part_for(verse, version)
	full, lang = _bible_text(verse.reference, version)
	if part and full:
		return part, "server", lang
	if full:
		return full, "server", lang
	if part:
		return part, "server", lang
	return (shown_text or "").strip(), "app", None


# --- reading ---------------------------------------------------------------


def _verse_row(v, prog=None) -> dict:
	try:
		parts = json.loads(v.memory_part) if v.memory_part else {}
	except ValueError:
		parts = {}
	today = getdate(nowdate())
	due = None
	if prog and prog.status == "Learned" and prog.next_review:
		due = "today" if getdate(prog.next_review) <= today else ("tomorrow" if getdate(prog.next_review) == add_days(today, 1) else str(prog.next_review))
	return {
		"id": v.name, "reference": v.reference, "title": v.title or v.reference,
		"simple_meaning": v.simple_meaning or "", "memory_part": parts if isinstance(parts, dict) else {},
		"collection": v.collection, "personal": bool(v.personal_user),
		"status": prog.status if prog else "Not started",
		"best_score": prog.best_score if prog else None,
		"attempts": prog.attempts if prog else 0,
		"next_review": str(prog.next_review) if prog and prog.next_review else None,
		"due": due,
	}


_VERSE_FIELDS = ["name", "reference", "title", "simple_meaning", "memory_part", "collection", "personal_user", "sort_order"]
_PROGRESS_FIELDS = ["name", "memory_verse", "status", "best_score", "attempts", "next_review", "learned_on", "reviews", "review_step"]


def _progress_map(user: str, verse_names: list) -> dict:
	if not verse_names:
		return {}
	return {
		p.memory_verse: p
		for p in frappe.get_all(PROGRESS, filters={"user": user, "memory_verse": ["in", verse_names]}, fields=_PROGRESS_FIELDS)
	}


def _collection_verses(collection: str) -> list:
	return frappe.get_all(
		VERSE, filters={"collection": collection, "status": "Published", "personal_user": ["is", "not set"]},
		fields=_VERSE_FIELDS, order_by="sort_order asc, creation asc", limit_page_length=0,
	)


def _collections() -> list:
	return frappe.get_all(
		COLLECTION, filters={"status": "Published"}, fields=["name", "title", "description", "icon", "sort_order"],
		order_by="sort_order asc, creation asc", limit_page_length=0,
	)


def home(user: str) -> dict:
	_require_enabled()
	today = getdate(nowdate())
	cols = _collections()
	learned = frappe.db.count(PROGRESS, {"user": user, "status": "Learned"})
	due_rows = frappe.get_all(
		PROGRESS, filters={"user": user, "status": "Learned", "next_review": ["<=", add_days(today, 1)]},
		fields=_PROGRESS_FIELDS, order_by="next_review asc", limit_page_length=20,
	)
	due_today = sum(1 for p in due_rows if p.next_review and getdate(p.next_review) <= today)

	collections, today_pick = [], None
	for c in cols:
		verses = _collection_verses(c.name)
		progress = _progress_map(user, [v.name for v in verses])
		done = sum(1 for p in progress.values() if p.status == "Learned")
		collections.append({
			"id": c.name, "title": c.title, "description": c.description or "", "icon": c.icon or "book",
			"total": len(verses), "learned": done, "started": bool(progress),
		})
		if today_pick is None or (not today_pick["started"] and progress):
			nxt = next((i for i, v in enumerate(verses) if (progress.get(v.name) or frappe._dict()).status != "Learned"), None)
			if nxt is not None:
				today_pick = {"verse": _verse_row(verses[nxt], progress.get(verses[nxt].name)),
							  "collection": c.title, "position": nxt + 1, "total": len(verses), "started": bool(progress)}

	review = []
	if due_rows:
		vmap = {v.name: v for v in frappe.get_all(VERSE, filters={"name": ["in", [p.memory_verse for p in due_rows]]}, fields=_VERSE_FIELDS)}
		review = [_verse_row(vmap[p.memory_verse], p) for p in due_rows if p.memory_verse in vmap]

	from truth_of_bible.xp import engine as xp_engine

	return {
		"today": today_pick,
		"stats": {"learned": learned, "due_today": due_today, "streak": xp_engine.streak(user)},
		"review": review,
		"collections": collections,
		"my_verses": frappe.db.count(VERSE, {"personal_user": user}),
		"allow_typing": bool(settings().allow_typing),
		"voice_quiet_seconds": max(10, int(settings().get("voice_quiet_seconds") or 45)),
	}


def collection(user: str, name: str) -> dict:
	_require_enabled()
	c = frappe.db.get_value(COLLECTION, {"name": name, "status": "Published"}, ["name", "title", "description", "icon"], as_dict=True)
	if not c:
		frappe.throw(_("This collection isn't available."), frappe.DoesNotExistError)
	verses = _collection_verses(name)
	progress = _progress_map(user, [v.name for v in verses])
	return {"id": c.name, "title": c.title, "description": c.description or "", "icon": c.icon or "book",
			"verses": [_verse_row(v, progress.get(v.name)) for v in verses]}


def my_verses(user: str) -> list:
	verses = frappe.get_all(VERSE, filters={"personal_user": user}, fields=_VERSE_FIELDS, order_by="creation desc", limit_page_length=0)
	progress = _progress_map(user, [v.name for v in verses])
	return [_verse_row(v, progress.get(v.name)) for v in verses]


def learned_verses(user: str) -> list:
	rows = frappe.get_all(PROGRESS, filters={"user": user, "status": "Learned"}, fields=_PROGRESS_FIELDS, order_by="learned_on desc", limit_page_length=0)
	vmap = {v.name: v for v in frappe.get_all(VERSE, filters={"name": ["in", [p.memory_verse for p in rows] or [""]]}, fields=_VERSE_FIELDS)}
	return [_verse_row(vmap[p.memory_verse], p) for p in rows if p.memory_verse in vmap]


def clean_parts(raw) -> str:
	"""The part a member picked to learn, per Bible version ({"KJV": {"text", "start", "end"}}), checked
	and trimmed; "" for the full verse."""
	try:
		parts = json.loads(raw) if isinstance(raw, str) else raw
	except Exception:
		return ""
	if not isinstance(parts, dict):
		return ""
	out = {}
	for version, p in list(parts.items())[:10]:
		if not isinstance(p, dict):
			continue
		text = str(p.get("text") or "").strip()[:2000]
		try:
			start, end = int(p.get("start")), int(p.get("end"))
		except (TypeError, ValueError):
			continue
		if text and 0 <= start <= end < 5000:
			out[str(version)[:40]] = {"text": text, "start": start, "end": end}
	return json.dumps(out) if out else ""


def add_my_verse(user: str, reference: str, title: str | None = None, memory_part=None) -> dict:
	_require_enabled()
	parsed = verse_reference.parse(reference or "")
	if not parsed:
		frappe.throw(_("Please choose a Bible verse, for example John 3:16."), frappe.ValidationError)
	reference = verse_reference.canonical(parsed)
	existing = frappe.db.get_value(VERSE, {"personal_user": user, "reference": reference}, "name")
	if existing:
		# Added again with a new choice (full or a part): the new choice wins.
		if memory_part is not None:
			return edit_my_verse(user, existing, memory_part=memory_part)
		return _verse_row(frappe.get_doc(VERSE, existing))
	if frappe.db.count(VERSE, {"personal_user": user}) >= MAX_PERSONAL:
		frappe.throw(_("You can keep up to {0} verses of your own.").format(MAX_PERSONAL), frappe.ValidationError)
	doc = frappe.get_doc({
		"doctype": VERSE, "reference": reference, "title": (title or reference)[:140],
		"status": "Published", "personal_user": user,
		"memory_part": clean_parts(memory_part) if memory_part else "",
	}).insert(ignore_permissions=True)
	return _verse_row(doc)


def edit_my_verse(user: str, name: str, title: str | None = None, memory_part=None) -> dict:
	"""A member's own verse: a new title, or learn the full verse / another part of it."""
	if frappe.db.get_value(VERSE, name, "personal_user") != user:
		frappe.throw(_("That verse isn't one of yours."), frappe.PermissionError)
	doc = frappe.get_doc(VERSE, name)
	if title is not None:
		doc.title = (title.strip() or doc.reference)[:140]
	if memory_part is not None:
		doc.memory_part = clean_parts(memory_part)
	doc.save(ignore_permissions=True)
	return _verse_row(doc)


def remove_my_verse(user: str, name: str) -> dict:
	if frappe.db.get_value(VERSE, name, "personal_user") != user:
		frappe.throw(_("That verse isn't one of yours."), frappe.PermissionError)
	frappe.db.delete(PROGRESS, {"memory_verse": name, "user": user})
	frappe.delete_doc(VERSE, name, ignore_permissions=True, force=True)
	return {"removed": name}


# --- the check -----------------------------------------------------------------


def _get_verse_for(user: str, name: str):
	v = frappe.db.get_value(VERSE, name, _VERSE_FIELDS + ["status"], as_dict=True)
	if not v or (v.personal_user and v.personal_user != user):
		frappe.throw(_("This verse isn't available."), frappe.DoesNotExistError)
	if not v.personal_user:
		published = v.collection and frappe.db.get_value(COLLECTION, v.collection, "status") == "Published"
		# A verse someone has already started or learned stays theirs to practise
		# and review, also when its collection goes back to Draft.
		if v.status != "Published" or not (published or frappe.db.exists(PROGRESS, {"user": user, "memory_verse": v.name})):
			frappe.throw(_("This verse isn't available."), frappe.DoesNotExistError)
	return v


def _again(text: str) -> dict:
	"""{place in the verse: what was heard} from the app; anything else is left out."""
	try:
		given = json.loads(text)
	except ValueError:
		return {}
	if not isinstance(given, dict):
		return {}
	return {int(k): str(v)[:200] for k, v in list(given.items())[:200] if str(k).isdecimal()}


def check_recitation(user: str, verse: str, heard: str, method: str = "voice", version: str | None = None,
					 language: str | None = None, shown_text: str | None = None, again: str | None = None) -> dict:
	_require_enabled()
	method = "typed" if method == "typed" else "voice"
	if method == "typed" and not settings().allow_typing:
		frappe.throw(_("Please say the verse out loud."), frappe.ValidationError)
	v = _get_verse_for(user, verse)
	text, source, bible_lang = target_text(v, version, shown_text)
	if not text:
		frappe.throw(_("We couldn't find this verse in your Bible. Please try again."), frappe.ValidationError)

	result = match.compare(text, heard or "")
	mark = pass_mark(bible_lang or language, method)
	# Missed words can be said once more, reading them, but only by someone who knew most of the verse.
	from_memory = method == "voice" and result["score"] >= max(1, min(100, int(settings().get("from_memory_mark") or 60)))
	if again and from_memory:
		result = match.with_again(result, _again(again))
	passed = result["total"] > 0 and result["score"] >= mark

	frappe.db.sql("select name from `tabUser` where name=%s for update", user)
	name = frappe.db.get_value(PROGRESS, {"user": user, "memory_verse": v.name})
	prog = frappe.get_doc(PROGRESS, name) if name else frappe.get_doc({
		"doctype": PROGRESS, "user": user, "memory_verse": v.name, "collection": v.collection,
		"status": "Learning", "attempts": 0, "best_score": 0, "review_step": 0, "reviews": 0,
	})
	prog.attempts = (prog.attempts or 0) + 1
	prog.best_score = max(prog.best_score or 0, result["score"])
	prog.last_method = method
	prog.last_heard = (heard or "")[:1000]

	from truth_of_bible.xp import engine as xp_engine
	from truth_of_bible.games.arcade import progress as xp_progress

	today = getdate(nowdate())
	outcome, xp = "try_again", 0
	cfg = settings()
	if passed and prog.status != "Learned":
		prog.status = "Learned"
		prog.learned_on = now_datetime()
		prog.review_step = 0
		prog.next_review = add_days(today, match.review_gap(cfg.review_days, 0))
		outcome = "learned"
	elif passed and prog.next_review and getdate(prog.next_review) <= today:
		prog.reviews = (prog.reviews or 0) + 1
		prog.review_step = (prog.review_step or 0) + 1
		prog.next_review = add_days(today, match.review_gap(cfg.review_days, prog.review_step))
		outcome = "reviewed"
	elif passed:
		outcome = "practised"
	prog.save(ignore_permissions=True) if name else prog.insert(ignore_permissions=True)

	if outcome == "learned":
		xp = xp_engine.record(user, "memory_learned", f"Learned {v.reference} · {result['score']}%", v.name, once_key=v.name)
	elif outcome == "reviewed":
		xp = xp_engine.record(user, "memory_review", f"Reviewed {v.reference}", v.name, once_key=f"{v.name}:{today}")

	new_badges = []
	if prog.status == "Learned" and not xp:
		try:
			xp_progress.missions(user)  # practice counts for today's mission also when it earns no XP itself
		except Exception:
			errors.log_error(title="Memory verses: missions failed", message=frappe.get_traceback())
	if passed:
		try:
			new_badges = xp_progress.check_badges(user)
		except Exception:
			errors.log_error(title="Memory verses: badges failed", message=frappe.get_traceback())

	profile_xp = xp_progress.get_profile(user).total_xp or 0
	return {
		"verse": v.name, "reference": v.reference,
		"score": result["score"], "pass_mark": mark, "passed": passed, "outcome": outcome,
		"can_say_missed": from_memory and not passed,
		"words": result["words"], "said": result["said"], "matched": result["matched"], "total": result["total"],
		"checked_against": source,
		"xp": xp, "level": xp_progress.level_info(profile_xp),
		"next_review": str(prog.next_review) if prog.next_review else None,
		"best_score": prog.best_score, "attempts": prog.attempts,
		"new_badges": new_badges,
	}


# --- admin ---------------------------------------------------------------------


def admin_stats() -> dict:
	learned = frappe.db.sql(
		f"""select count(*), sum(attempts = 1), avg(attempts) from `tab{PROGRESS}` where status='Learned'"""
	)[0]
	methods = frappe.db.sql(f"""select last_method, count(*) from `tab{PROGRESS}` where last_method in ('voice','typed') group by last_method""")
	by_method = {m: int(n) for m, n in methods}
	all_methods = sum(by_method.values()) or 1
	learning = {
		r.collection: int(r.users)
		for r in frappe.db.sql(
			f"""select collection, count(distinct user) as users from `tab{PROGRESS}` where collection is not null group by collection""",
			as_dict=True,
		)
	}
	total_learned = int(learned[0] or 0)
	collections = []
	for c in frappe.get_all(COLLECTION, fields=["name", "title", "status", "icon", "sort_order"], order_by="sort_order asc, creation asc", limit_page_length=0):
		collections.append({
			"id": c.name, "title": c.title, "status": c.status, "icon": c.icon or "book",
			"verses": frappe.db.count(VERSE, {"collection": c.name, "personal_user": ["is", "not set"]}),
			"learning": learning.get(c.name, 0),
		})
	return {
		"learned": total_learned,
		"first_try_percent": round(100 * int(learned[1] or 0) / total_learned) if total_learned else None,
		"voice_percent": round(100 * by_method.get("voice", 0) / all_methods) if by_method else None,
		"average_tries": round(float(learned[2]), 1) if learned[2] else None,
		"collections": collections,
	}
