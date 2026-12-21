"""Endpoints for the public truthofbible.org website (the static site in the
truthofbible-site repo). The site is served from the same domain, so these
are called same-origin at /api/method/truth_of_bible.api.website.*."""

import re

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import escape_html, validate_email_address

_TOPICS = ("Prayer request", "Bible study guidance", "Counselling", "Ministry & events", "The app", "Other")
_LINKS = re.compile(r"https?://|www\.", re.I)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=3600)
def submit_enquiry(
	full_name: str,
	email: str,
	message: str,
	phone: str = "",
	country: str = "",
	topic: str = "Prayer request",
	page: str = "",
	website: str = "",
) -> dict:
	"""Contact / prayer request form. Saved first, then emailed to the
	recipients in TOB Website Settings — a mail failure never loses a message."""
	# `website` is a honeypot: hidden from people, filled in by bots.
	if website:
		return {"ok": True}

	full_name = (full_name or "").strip()[:140]
	email = (email or "").strip().lower()[:140]
	message = (message or "").strip()[:5000]
	if not full_name or not message:
		frappe.throw(_("Please enter your name and message."))
	if not validate_email_address(email):
		frappe.throw(_("Please enter a valid email address."))

	doc = frappe.get_doc(
		{
			"doctype": "TOB Website Enquiry",
			"full_name": full_name,
			"email": email,
			"phone": (phone or "").strip()[:40],
			"country": (country or "").strip()[:80],
			"topic": topic if topic in _TOPICS else "Other",
			"message": message,
			"page": (page or "")[:240],
			"ip_address": frappe.local.request_ip,
			"user_agent": (frappe.get_request_header("User-Agent") or "")[:500],
			# Several links in a short message is the usual spam signature.
			"status": "Spam" if len(_LINKS.findall(message)) > 2 else "New",
		}
	).insert(ignore_permissions=True)

	if doc.status != "Spam":
		frappe.enqueue(_email_enquiry, name=doc.name, enqueue_after_commit=True)
	return {"ok": True}


def _email_enquiry(name: str) -> None:
	doc = frappe.get_doc("TOB Website Enquiry", name)
	settings = frappe.get_single("TOB Website Settings")
	recipients = [r for r in re.split(r"[\s,;]+", settings.enquiry_recipients or "") if "@" in r]
	if not recipients:
		recipients = ["help@truthofbible.org"]

	rows = "".join(
		f"<tr><td style='padding:4px 12px 4px 0;color:#666'>{label}</td><td>{escape_html(value)}</td></tr>"
		for label, value in (
			("Name", doc.full_name),
			("Email", doc.email),
			("Phone", doc.phone),
			("Country", doc.country),
			("Topic", doc.topic),
			("Page", doc.page),
		)
		if value
	)
	body = escape_html(doc.message).replace("\n", "<br>")
	frappe.sendmail(
		recipients=recipients,
		reply_to=doc.email,
		subject=f"{doc.topic}: {doc.full_name} (truthofbible.org)",
		message=f"<table>{rows}</table><hr><p>{body}</p>"
		f"<p style='color:#888'>Saved as {doc.name}. Reply to this email to answer {escape_html(doc.full_name)}.</p>",
		reference_doctype=doc.doctype,
		reference_name=doc.name,
		now=True,
	)
	doc.db_set("email_sent", 1)

	if settings.send_auto_reply and settings.auto_reply_message:
		context = {"full_name": escape_html(doc.full_name), "topic": doc.topic, "message": body}
		frappe.sendmail(
			recipients=[doc.email],
			subject=frappe.render_template(settings.auto_reply_subject or "", context) or _("We received your message"),
			message=frappe.render_template(settings.auto_reply_message, context),
			reference_doctype=doc.doctype,
			reference_name=doc.name,
			now=True,
		)


@frappe.whitelist(allow_guest=True, methods=["GET"])
def popup() -> dict:
	"""The truthofbible.org popup (TOB Website Settings → Website Popup): whether it is on, when to show it,
	and today's blessing verse as a reference -- the site shows its text in the reader's own Bible.
	Not under the cached bible_web prefix, so switching it off takes effect at once."""
	from truth_of_bible.api.bible import blessing_of_the_day

	s = frappe.get_cached_doc("TOB Website Settings")
	if not s.get("popup_enabled"):
		return {"enabled": False}
	return {
		"enabled": True,
		"title": (s.get("popup_title") or "").strip()[:120],
		"delay": max(int(s.get("popup_delay_seconds") or 0), 3),
		"every_days": max(int(s.get("popup_every_days") or 1), 1),
		"show_app": bool(s.get("popup_show_app")),
		"verse": blessing_of_the_day(),
	}


# --- Festival themes -----------------------------------------------------------------------------------------------

_FESTIVAL_FIELDS = ["name", "scene", "start", "end", "show_in_app", "show_on_website", "app_intro", "motion", "greeting",
	"greeting_ta", "message", "message_ta", "label", "label_ta", "card_style", "festival_day", "can_hide",
	"verse_reference", "bible_book", "chapter", "verse_start", "verse_end", "modified",
	"moving_scene", "scene_still", "scene_loop", "open_still", "open_video", "open_seconds", "close_seconds",
	"scene_height", "spare_sky", "title_color", "sky_color", "scene_line", "page_title", "scene_line_ta", "page_title_ta"]
_SCENE_IDS = {"Advent": "advent", "Christmas": "christmas", "New Year": "new_year", "Palm Sunday": "palm_sunday",
	"Good Friday": "good_friday", "Easter": "easter", "Ascension": "ascension", "Pentecost": "pentecost",
	"Harvest Thanksgiving": "harvest"}


def _festival_rows(doctype: str, **filters) -> list[dict]:
	"""A child table's rows, without Frappe's own columns."""
	from frappe.model import child_table_fields, default_fields, optional_fields

	rows = frappe.get_all(doctype, filters=filters, fields=["*"], order_by="idx asc")
	return [{k: v for k, v in r.items() if k == "parent" or k not in (*default_fields, *child_table_fields, *optional_fields)}
		for r in rows]


def _festival_words() -> dict:
	from truth_of_bible.festivals.rules import WORDS

	return {r["language"]: {w: r.get(w) or "" for w in WORDS}
		for r in _festival_rows("TOB Festival Words", parent="TOB Website Settings")}


def _festival_setting(field: str, default: int, low: int, high: int) -> int:
	return min(max(frappe.utils.cint(frappe.db.get_single_value("TOB Website Settings", field)) or default, low), high)


@frappe.whitelist(allow_guest=True, methods=["GET"])
def festival_theme(client: str = "app", preview: str = "") -> dict:
	"""The festival looks (TOB Festival Theme) for the app's Home and truthofbible.org.

	Sends the one showing now and those starting in the next days (Send Festivals Ahead), each with its Start/End as an exact moment,
	so a phone switches by itself at the right time even offline. TOB Website Settings → Festival Themes is the
	master switch: Off, Admins only (System Managers; the website, which has no sign-in, then shows nothing) or
	Everyone. preview=<scene id> (e.g. christmas) returns that scene's latest festival whatever the switch and the
	dates, so the look can be tried on the website. Not under the cached bible_web prefix: a change shows at once."""
	from zoneinfo import ZoneInfo

	from frappe.utils import add_days, get_system_timezone, now_datetime

	from truth_of_bible.festivals import rules

	tz = ZoneInfo(get_system_timezone())

	def moment(t) -> str:
		return t.replace(tzinfo=tz).isoformat()

	def payload(r) -> dict:
		seen = rules.shown(r.start, r.end, r.card_style, r.festival_day)
		return {
			"id": r.name,
			"scene": _SCENE_IDS.get(r.scene, "christmas"),
			"start": moment(seen["start"]),
			"end": moment(seen["end"]),
			"card": seen["card"],
			"day_start": moment(seen["day"][0]) if seen["day"] else None,
			"day_end": moment(seen["day"][1]) if seen["day"] else None,
			"can_hide": bool(r.can_hide),
			"texts": rules.texts(r, _festival_rows("TOB Festival Text", parent=r.name, parenttype="TOB Festival Theme")),
			"intro": bool(r.app_intro),
			"motion": (r.motion or "Normal").lower(),
			"greeting": r.greeting or "",
			"greeting_ta": r.greeting_ta or "",
			"message": r.message or "",
			"message_ta": r.message_ta or "",
			"verse": {"reference": r.verse_reference, "book": r.bible_book, "chapter": r.chapter,
				"verse_start": r.verse_start, "verse_end": r.verse_end or r.verse_start} if r.bible_book and r.chapter else None,
			"version": str(r.modified),
			"clip": rules.clip(r),
		}

	scene = next((name for name, sid in _SCENE_IDS.items() if sid == (preview or "").strip().lower()), None)
	if scene:
		rows = frappe.get_all("TOB Festival Theme", filters={"scene": scene}, fields=_FESTIVAL_FIELDS,
			order_by="start desc", limit=1)
		return {"on": True, "preview": True, "festivals": [payload(r) for r in rows]}

	mode = frappe.db.get_single_value("TOB Website Settings", "festival_themes") or "Admins only"
	website = client == "website"
	on = mode == "Everyone" or (mode == "Admins only" and not website and "System Manager" in frappe.get_roles())
	if not on:
		return {"on": False, "festivals": []}

	now = now_datetime()
	where = {"show_on_website": 1} if website else {"show_in_app": 1}
	ahead = _festival_setting("festival_days_ahead", 60, 1, 400)
	rows = frappe.get_all("TOB Festival Theme",
		filters={"enabled": 1, "end": [">", now], "start": ["<", add_days(now, ahead)], **where},
		fields=_FESTIVAL_FIELDS, order_by="start asc", limit=10)
	# "Only on the festival day": that day may be over while End is still ahead.
	rows = [r for r in rows if rules.shown(r.start, r.end, r.card_style, r.festival_day)["end"] > now]
	return {"on": True, "festivals": [payload(r) for r in rows], "words": _festival_words(),
		"intro_seconds": _festival_setting("festival_intro_seconds", 6, 2, 20)}


# --- Festival themes: the app's admin screen (Admin → Festivals) ---------------------------------------------------

_FESTIVAL_EDIT = ["title", "enabled", "scene", "start", "end", "card_style", "festival_day", "can_hide", "show_in_app",
	"app_intro", "show_on_website", "motion", "label", "greeting", "message", "label_ta", "greeting_ta", "message_ta",
	"verse_reference", "bible_book", "chapter", "verse_start", "verse_end",
	"moving_scene", "scene_line", "page_title", "scene_line_ta", "page_title_ta"]


def _festival_options(doctype: str, field: str) -> list[str]:
	return [o for o in (frappe.get_meta(doctype).get_field(field).options or "").split("\n") if o]


@frappe.whitelist(methods=["GET"])
def festival_admin() -> dict:
	"""Everything the app's Festivals admin screen edits: the same documents as in the desk (TOB Festival Theme and
	TOB Website Settings → Festival Themes). Dates are the site's own time, as typed in the desk."""
	frappe.only_for("System Manager")
	from frappe.utils import get_system_timezone

	texts = {}
	for row in _festival_rows("TOB Festival Text", parenttype="TOB Festival Theme"):
		texts.setdefault(row.pop("parent"), []).append(row)
	festivals = []
	for r in frappe.get_all("TOB Festival Theme", fields=["name", *_FESTIVAL_EDIT], order_by="start asc", limit=0):
		for field in ("start", "end", "festival_day"):
			r[field] = str(r[field]).split(".")[0] if r[field] else None
		r["scene_id"] = _SCENE_IDS.get(r.scene, "christmas")
		r["texts"] = texts.get(r.name, [])
		festivals.append(r)
	words = _festival_rows("TOB Festival Words", parent="TOB Website Settings")
	for w in words:
		w.pop("parent", None)
	return {
		"festivals": festivals,
		"mode": frappe.db.get_single_value("TOB Website Settings", "festival_themes") or "Admins only",
		"days_ahead": _festival_setting("festival_days_ahead", 60, 1, 400),
		"intro_seconds": _festival_setting("festival_intro_seconds", 6, 2, 20),
		"words": words,
		"timezone": get_system_timezone(),
		"options": {
			"mode": _festival_options("TOB Website Settings", "festival_themes"),
			"scene": _festival_options("TOB Festival Theme", "scene"),
			"card_style": _festival_options("TOB Festival Theme", "card_style"),
			"motion": _festival_options("TOB Festival Theme", "motion"),
		},
		"scene_ids": _SCENE_IDS,
	}


def _festival_body(value) -> dict:
	value = frappe.parse_json(value) if isinstance(value, str) else value
	if not isinstance(value, dict):
		frappe.throw(_("Nothing to save."))
	return value


@frappe.whitelist(methods=["POST"])
def save_festival(festival: str | dict, name: str | None = None) -> dict:
	"""Add a festival, or change the one called [name]. Only the fields sent are changed."""
	frappe.only_for("System Manager")
	data = _festival_body(festival)
	title = (data.get("title") or "").strip()
	if name and title and title != name:
		name = frappe.rename_doc("TOB Festival Theme", name, title)
	doc = frappe.get_doc("TOB Festival Theme", name) if name else frappe.new_doc("TOB Festival Theme")
	doc.update({f: data[f] for f in _FESTIVAL_EDIT if f in data and not (f == "title" and not title)})
	if isinstance(data.get("texts"), list):
		from truth_of_bible.festivals.rules import TEXTS

		# An app from before the moving scene doesn't send its words: they stay as they are.
		before = {row.language: row for row in doc.texts}
		doc.set("texts", [{"language": row["language"],
				**{k: row[k] if k in row else (before.get(row["language"]) or {}).get(k) for k in TEXTS}}
			for row in data["texts"] if isinstance(row, dict) and row.get("language") and row.get("greeting")])
	doc.save()
	return {"name": doc.name}


@frappe.whitelist(methods=["POST"])
def delete_festival(name: str) -> dict:
	frappe.only_for("System Manager")
	frappe.delete_doc("TOB Festival Theme", name)
	return {"ok": True}


@frappe.whitelist(methods=["POST"])
def save_festival_settings(settings: str | dict) -> dict:
	"""The master switch, days ahead, opening seconds and the buttons' words. Only what is sent is changed."""
	frappe.only_for("System Manager")
	from truth_of_bible.festivals.rules import WORDS

	data = _festival_body(settings)
	doc = frappe.get_single("TOB Website Settings")
	for key, field in {"mode": "festival_themes", "days_ahead": "festival_days_ahead",
			"intro_seconds": "festival_intro_seconds"}.items():
		if key in data:
			doc.set(field, data[key])
	if isinstance(data.get("words"), list):
		doc.set("festival_words", [{k: row.get(k) for k in ("language", *WORDS)}
			for row in data["words"] if isinstance(row, dict) and row.get("language")])
	doc.save()
	return {"ok": True}
