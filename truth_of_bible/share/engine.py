"""Share tab: what people can share, the words in their language, today's mission, their sharing streak and totals.

Shares are sent from the person's own phone to their own people; the app reports each one it handed to an app
(cancel doesn't count), up to TOB XP Rule's daily limits. We never claim anyone received or read it. Everything shown
comes from TOB Share Settings, TOB Verse of the Day and approved TOB Social Content."""

import frappe
from frappe.utils import add_days, getdate, nowdate

from truth_of_bible import errors
from truth_of_bible.share import rules as R
from truth_of_bible.social.verse_reference import BOOKS, parse

SETTINGS = "TOB Share Settings"
CONTENT = "TOB Social Content"
LOG = "TOB Share Log"


# --- settings ----------------------------------------------------------------


def settings():
	return frappe.get_cached_doc(SETTINGS)


def types(s=None, language: str = "en", for_post_for_me: bool = False) -> list[dict]:
	s = s or settings()
	out = []
	for t in s.share_types or []:
		if not t.enabled or (for_post_for_me and (not t.for_post_for_me or t.source == "Invite")):
			continue
		out.append({"key": t.type_key, "label": R.labelled(t.label, t.labels, language), "icon": t.icon or "share",
					"source": t.source, "content_type": t.content_type or ""})
	return out


def type_row(key: str, s=None):
	s = s or settings()
	return next((t for t in s.share_types or [] if t.type_key == key and t.enabled), None)


def caption_rows(s=None) -> list[dict]:
	s = s or settings()
	return [{"language": c.language, "share_type": c.share_type or "", "template": c.template} for c in s.captions or []]


def platforms(s=None) -> list[dict]:
	s = s or settings()
	return [{"key": p.platform, "label": p.label, "limit": p.caption_limit or 0, "needs_media": bool(p.needs_media),
			 "connection_type": p.connection_type or "", "note": p.note or "", "sign_in_page": p.get("sign_in_page") or ""} for p in s.platforms or [] if p.enabled]


# --- content -----------------------------------------------------------------


def _location(reference: str) -> dict:
	p = parse(reference or "") or {}
	if not p:
		return {}
	return {"bible_book": p["bible_book"], "book_id": BOOKS.index(p["bible_book"]) + 1, "chapter": p["chapter"],
			"verse_start": p["verse_start"], "verse_end": p["verse_end"]}


def verse_item(day=None) -> dict | None:
	from truth_of_bible import verse_of_the_day as V

	d = getdate(day or nowdate())
	v = V.for_date(d)
	if not v:
		return None
	book = v.get("bible_book")
	return {"type": "verse", "item": f"vod:{v['date']}", "title": v.get("reference"), "reference": v.get("reference"),
			"bible_book": book, "book_id": (BOOKS.index(book) + 1) if book in BOOKS else None, "chapter": v.get("chapter"),
			"verse_start": v.get("verse_start"), "verse_end": v.get("verse_end"), "image_text": "", "caption": "",
			"background": v.get("background"), "theme": v.get("theme"), "date": v["date"]}


def content_item(row, language: str) -> dict:
	"""One approved TOB Social Content row in the person's language (its translation, else as written)."""
	title, image_text, caption = row.title, row.image_text or "", row.caption or ""
	lang = (language or "en").lower()
	if lang != "en":
		for t in frappe.get_all("TOB Social Content Translation", filters={"parent": row.name, "parenttype": CONTENT},
								fields=["language", "title", "image_text", "caption"]):
			if (t.language or "").lower() == lang:
				title, image_text, caption = t.title or title, t.image_text or image_text, t.caption or caption
				break
	return {"item": row.name, "title": title, "reference": row.reference or "", "image_text": image_text,
			"caption": caption, "image_footer": row.image_footer or "", **_location(row.reference)}


def items(share_type: str, language: str = "en", limit: int = 30) -> list[dict]:
	t = type_row(share_type)
	if not t:
		return []
	if t.source == "Verse of the Day":
		from truth_of_bible import verse_of_the_day as V

		out = [verse_item()]
		out += [verse_item(h["date"]) for h in V.history(getdate(nowdate()), limit=6)]
		return [dict(i, type=share_type) for i in out if i]
	if t.source == "Invite":
		return []
	out = []
	if t.source == "Quiz":
		out = [quiz_item(q, t, language) for q in quizzes(language)]
	if t.content_type:
		rows = frappe.get_all(CONTENT, filters={"content_type": ["in", R.content_types(t.content_type)], "social_approved": 1},
							  fields=["name", "title", "reference", "image_text", "caption", "image_footer"],
							  order_by="title asc", limit_page_length=limit)
		out += [content_item(r, language) for r in rows]
	return [dict(i, type=share_type) for i in out[:limit]]


def quizzes(language: str = "en") -> list[dict]:
	"""Public LMS Quizzes that have questions, for the person's language (see rules.quizzes_for)."""
	rows = frappe.get_all("LMS Quiz", filters={"tob_private_to": ["is", "not set"]},
						  fields=["name", "title", "tob_language", "tob_share_off"], order_by="modified desc")
	with_questions = set(frappe.get_all("LMS Quiz Question", filters={"parenttype": "LMS Quiz"}, pluck="parent", distinct=True))
	return R.quizzes_for([r for r in rows if r.name in with_questions], language)


def quiz_item(q, t, language: str) -> dict:
	"""A quiz as something to share: its name in the Share Type's words for the picture."""
	words = R.labelled(t.get("item_text") or "{title}", t.get("item_texts") or "", language)
	return {"item": f"quiz:{q.name}", "title": q.title, "reference": "", "caption": "", "image_footer": "",
			"image_text": R.fill(words, {"title": q.title})}


def caption_for(item: dict, language: str, personal: str = "", limit: int | None = None, s=None, link: str | None = None) -> str:
	"""link: what goes where {link} is; the App Link in TOB Share Settings unless a placeholder is wanted."""
	s = s or settings()
	if item.get("caption"):  # the item's own words, then the link
		template = item["caption"] + "\n{personal}\n{link}"
	else:
		template = R.pick_caption(caption_rows(s), language, item.get("type") or "")
	title, reference = item.get("title") or "", item.get("reference") or ""
	if title.strip() == reference.strip():  # a verse's title is its reference: say it once
		title = ""
	return R.fill(template, {"title": title, "reference": reference,
							 "link": (s.app_link or "") if link is None else link, "personal": personal or ""}, limit)


# --- the Share tab -----------------------------------------------------------


def _share_days(user: str, since) -> set:
	return {getdate(d) for d in frappe.get_all(LOG, filters={"user": user, "day": [">=", since]}, pluck="day", distinct=True)}


def progress(user: str, s=None) -> dict:
	s = s or settings()
	today = getdate(nowdate())
	shared_today = frappe.db.count(LOG, {"user": user, "day": today}) if user != "Guest" else 0
	return {"shared_today": shared_today, "target": s.daily_target or 3,
			"done": shared_today >= (s.daily_target or 3)}


def stats(user: str) -> dict:
	if user == "Guest":
		return {"streak": 0, "shared": 0, "friends_joined": 0}
	today = getdate(nowdate())
	days = _share_days(user, add_days(today, -400))
	return {"streak": R.streak(days, today), "shared": frappe.db.count(LOG, {"user": user}),
			"friends_joined": frappe.db.count("TOB Reward Referral", {"referrer": user, "status": ["in", ["REWARDED", "CAPPED"]]})}


def home(user: str, language: str = "en") -> dict:
	s = settings()
	if not s.enabled:
		return {"enabled": False}
	enc = R.lines(s.encouragement) or R.lines("\n".join(R.DEFAULT_ENCOURAGEMENT))
	line = enc[getdate(nowdate()).toordinal() % len(enc)] if enc else ("", "")
	invite = None
	if user != "Guest":
		try:
			from truth_of_bible.rewards import engine as rewards

			invite = rewards.referral_code(user)
		except Exception:
			errors.log_error(title="Share: invite code failed", message=frappe.get_traceback())
	mission = verse_item()
	if mission:
		mission["caption"] = caption_for(dict(mission, caption=""), language, s=s)
	from truth_of_bible.share import autopost

	return {
		"enabled": True,
		"mission": mission,
		"progress": progress(user, s),
		"stats": stats(user),
		"types": types(s, language),
		"app_link": s.app_link or "",
		"hashtags": s.hashtags or "",
		"invite_code": invite,
		"encouragement": {"text": line[0], "reference": line[1]},
		"post_for_me": autopost.summary(user),
	}


def record_share(user: str, share_type: str, item: str = "", reference: str = "", target: str = "") -> dict:
	"""The phone handed a share to an app: count it, then XP (TOB XP Rule share_sent, and share_mission once the day's
	target is reached), both capped there."""
	from truth_of_bible.xp import engine as xp

	s = settings()
	if user == "Guest":
		return {"xp": 0, "progress": progress(user, s)}
	if share_type and not type_row(share_type, s):
		share_type = "other"
	today = getdate(nowdate())
	frappe.get_doc({"doctype": LOG, "user": user, "day": today, "share_type": (share_type or "")[:60],
					"item": (item or "")[:140], "reference": (reference or "")[:140], "target": (target or "")[:80]}
				   ).insert(ignore_permissions=True)
	gained = xp.record(user, "share_sent", reference=reference or item or None)
	p = progress(user, s)
	if p["shared_today"] >= p["target"]:
		gained += xp.record(user, "share_mission", once_key=str(today))
	return {"xp": gained, "progress": p, "stats": stats(user)}


# --- seed --------------------------------------------------------------------


def seed() -> None:
	"""after_migrate: fills an empty TOB Share Settings once (types, services, English words, encouragement). Never
	changes what an admin saved."""
	try:
		s = frappe.get_single(SETTINGS)
		changed = False
		if not s.share_types:
			for key, label, icon, source, ctype in R.DEFAULT_TYPES:
				s.append("share_types", {"type_key": key, "label": label, "icon": icon, "source": source,
										 "content_type": ctype, "enabled": 1, "for_post_for_me": int(source != "Invite")})
			changed = True
		if not s.platforms:
			for key, label, limit, media, ctype, note in R.DEFAULT_PLATFORMS:
				s.append("platforms", {"platform": key, "label": label, "caption_limit": limit, "needs_media": media,
									   "connection_type": ctype, "note": note, "enabled": 1})
			changed = True
		if not s.captions and frappe.db.exists("Language", "en"):
			s.append("captions", {"language": "en", "template": R.DEFAULT_CAPTION})
			changed = True
		if not s.encouragement:
			s.encouragement = "\n".join(R.DEFAULT_ENCOURAGEMENT)
			changed = True
		if changed:
			s.flags.ignore_mandatory = True
			s.save(ignore_permissions=True)
			frappe.db.commit()
	except Exception:
		errors.log_error(title="Share: seeding settings failed", message=frappe.get_traceback())
