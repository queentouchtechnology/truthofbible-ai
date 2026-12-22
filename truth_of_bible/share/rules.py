"""Share tab and Post for Me — the rules (pure: no frappe; tests/test_share_rules.py runs them without a bench).

Everything a person sees or gets — types, words, services, limits, XP — is set in Frappe (TOB Share Settings, TOB XP
Rule); these functions only apply those values."""

import json
import re
from datetime import date, datetime, timedelta
from urllib.parse import quote

PLAN_STATUSES = ("Not started", "Active", "Paused", "Ended")
UNTIL = ("stop", "count", "date")
# Posts still waiting to go out (planned ahead); the rest are done.
OPEN = ("Planned", "Waiting approval", "Approved")
DONE = ("Posted", "Partly posted", "Failed", "Skipped")

# Seeds for an empty TOB Share Settings (admins change them in Frappe).
DEFAULT_TYPES = [
	# key, label, icon, source, content type
	("verse", "Bible verse", "menu_book", "Verse of the Day", ""),
	("promise", "Promise", "favorite", "Social Content", "Promise"),
	("teaching", "Jesus' teaching", "forum", "Social Content", "Jesus Teaching"),
	("miracle", "Jesus' miracle", "auto_awesome", "Social Content", "Jesus Miracle"),
	("story", "Bible story", "auto_stories", "Social Content", "Bible Story"),
	("gospel", "Gospel message", "wb_sunny", "Social Content", "Gospel Message"),
	("prayer", "Prayer", "volunteer_activism", "Social Content", "Prayer"),
	("testimony", "Testimony", "person", "Social Content", "Testimony"),
	("quiz", "Quiz challenge", "quiz", "Social Content", "Quiz Challenge"),
	("invite", "Invite to the app", "group_add", "Invite", ""),
]
# Connection Type of a service without a sign-in page: the person gives a username and an app password in the app.
APP_PASSWORD = "app_password"
DEFAULT_PLATFORMS = [
	# key, label, caption limit, needs a picture, connection type, note
	("instagram", "Instagram", 2200, 1, "instagram", "Creator or Business account"),
	("facebook", "Facebook Page", 60000, 0, "", "A page you run"),
	("threads", "Threads", 500, 0, "", "Your profile"),
	("x", "X", 280, 0, "", "Your profile"),
	("linkedin", "LinkedIn page", 3000, 0, "organization", "A page you run"),
	("bluesky", "Bluesky", 300, 0, APP_PASSWORD, "Your profile"),
	("pinterest", "Pinterest", 500, 1, "", "Your boards"),
	("tiktok", "TikTok", 2200, 1, "", "Picture posts"),
	("youtube", "YouTube", 5000, 1, "", "Your channel"),
]
DEFAULT_CAPTION = "{title} — {reference}\n{personal}\nRead it free in the Truth of Bible app: {link}"
DEFAULT_ENCOURAGEMENT = [
	"One message can encourage someone's whole day. | ",
	"Always be ready to give an answer for the hope that is in you. | 1 Peter 3:15",
]


def load_list(value) -> list:
	if isinstance(value, list):
		return value
	try:
		v = json.loads(value or "[]")
	except (TypeError, ValueError):
		return []
	return v if isinstance(v, list) else []


def int_choices(text, default=(1,)) -> list[int]:
	"""'1,2,7' → [1, 2, 7] (1–30 only)."""
	out = []
	for part in re.split(r"[,\s]+", str(text or "")):
		if part.isdigit() and 1 <= int(part) <= 365 and int(part) not in out:
			out.append(int(part))
	return out or list(default)


def lines(text) -> list[tuple[str, str]]:
	"""'text | reference' per line → [(text, reference)]."""
	out = []
	for line in str(text or "").splitlines():
		if not line.strip():
			continue
		t, _, ref = line.partition("|")
		out.append((t.strip(), ref.strip()))
	return out


def labelled(label: str, labels_text: str, language: str) -> str:
	"""A type's label in the person's language ('ta | …' lines), else its own label."""
	for lang, text in lines(labels_text):
		if lang.lower() == (language or "").lower() and text:
			return text
	return label


def pick_caption(rows: list[dict], language: str, share_type: str) -> str:
	"""The words template for this language and type: exact type, then any type, then English, then the default."""
	language = (language or "en").lower()

	def find(lang, kind):
		for r in rows:
			if (r.get("language") or "").lower() == lang and (r.get("share_type") or "") == kind and r.get("template"):
				return r["template"]
		return None

	return (find(language, share_type) or find(language, "") or find("en", share_type) or find("en", "")
			or DEFAULT_CAPTION)


def fill(template: str, values: dict, limit: int | None = None) -> str:
	"""Puts the values in, drops empty lines a missing value leaves, and keeps under the service's limit — the link
	stays (the title is shortened first)."""
	values = {k: (str(v) if v is not None else "") for k, v in values.items()}
	text = template
	for k, v in values.items():
		text = text.replace("{" + k + "}", v)
	text = re.sub(r"\{[a-z_]+\}", "", text.replace("\\n", "\n"))
	kept = []
	for line in text.splitlines():
		line = line.strip().strip("—-·").strip() if not line.strip(" —-·") else line.strip()
		line = re.sub(r"\s*[—·-]\s*$", "", line)
		line = re.sub(r"^\s*[—·]\s*", "", line)
		if line:
			kept.append(line)
	out = "\n".join(kept)
	if limit and len(out) > limit:
		link = values.get("link") or ""
		body = out.replace(link, "").strip()
		room = max(0, limit - len(link) - 2)
		body = (body[: max(0, room - 1)].rstrip() + "…") if len(body) > room else body
		out = (body + ("\n" + link if link else "")).strip()[:limit]
	return out


def clean_personal(text, max_len: int) -> str:
	t = re.sub(r"\s+", " ", str(text or "")).strip()
	return t[:max_len]


def next_dates(start: date, every_days: int, horizon: date, *, until: str = "stop", left: int | None = None,
			   until_date: date | None = None) -> list[date]:
	"""The plan's days from `start` up to `horizon`, every N days, stopping at its number of posts or its date."""
	every_days = max(1, int(every_days or 1))
	out, d = [], start
	while d <= horizon:
		if until == "date" and until_date and d > until_date:
			break
		if until == "count" and left is not None and len(out) >= left:
			break
		out.append(d)
		d = d + timedelta(days=every_days)
	return out


def after(dates: list[date], start: date, every_days: int) -> date:
	"""The next day to plan after these."""
	return (dates[-1] + timedelta(days=max(1, int(every_days or 1)))) if dates else start


def type_for(n: int, types: list[str]) -> str | None:
	"""Types take turns: the plan's nth post is types[n % len]."""
	return types[n % len(types)] if types else None


def streak(days: set, today: date) -> int:
	"""Days in a row with a share, ending today (or yesterday, so the streak isn't lost before today's share)."""
	d = today if today in days else today - timedelta(days=1)
	n = 0
	while d in days:
		n += 1
		d -= timedelta(days=1)
	return n


def ask_moment(post_day: date, ask_time) -> datetime:
	"""Ask me first: the evening before the post, at the set time (the person's own clock)."""
	t = _time(ask_time, (19, 0))
	return datetime.combine(post_day - timedelta(days=1), datetime.min.time()).replace(hour=t[0], minute=t[1])


def _time(value, default) -> tuple[int, int]:
	if value is None:
		return default
	if hasattr(value, "seconds"):  # timedelta, as frappe returns Time
		s = int(value.total_seconds())
		return (s // 3600) % 24, (s % 3600) // 60
	m = re.match(r"^(\d{1,2}):(\d{2})", str(value))
	return (int(m.group(1)) % 24, int(m.group(2))) if m else default


def local_moment(day: date, at) -> datetime:
	h, m = _time(at, (7, 0))
	return datetime.combine(day, datetime.min.time()).replace(hour=h, minute=m)


def outcome(results: list[dict], expected: int) -> str | None:
	"""Posted / Partly posted / Failed from each account's result, or None while some haven't answered."""
	if not results or len(results) < expected:
		return None
	ok = sum(1 for r in results if r.get("success"))
	if ok == len(results):
		return "Posted"
	return "Partly posted" if ok else "Failed"


def error_text(results: list[dict]) -> str | None:
	reasons = []
	for r in results:
		if r.get("success"):
			continue
		e = r.get("error")
		msg = e.get("message") if isinstance(e, dict) else e
		reasons.append(str(msg or "Not posted")[:200])
	return "; ".join(dict.fromkeys(reasons)) or None


_AUTH_WORDS = ("token", "expired", "reauth", "re-auth", "authoriz", "authoris", "permission", "sign in", "login", "disconnected")


def needs_sign_in(error) -> bool:
	"""Does a failed account's error mean the person must sign in to it again?"""
	msg = (error.get("message") if isinstance(error, dict) else error) or ""
	return any(w in str(msg).lower() for w in _AUTH_WORDS)


def latin_only(text: str) -> bool:
	"""Can the server's own fallback font draw this? (Latin letters, digits, punctuation only.)"""
	for ch in text or "":
		o = ord(ch)
		if o < 0x250 or 0x2000 <= o <= 0x206F or 0x1E00 <= o <= 0x1EFF:
			continue
		return False
	return True


def connect_link(url: str, page: str | None) -> str:
	"""The address the app opens to connect an account. With a start page set, the page notes that Truth of Bible
	started and goes on to `url`; the sign-in address is after the #, so it never reaches that site's logs."""
	page = (page or "").strip()
	if not url or not page.startswith("https://"):
		return url
	return f"{page.split('#')[0]}#for=tob&go={quote(url, safe='')}"


# --- services that take a username and an app password (Bluesky) ---

_HIDDEN = re.compile("[\\s\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
_HANDLE = re.compile(r"^(?=.{4,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]([a-z0-9-]{0,61}[a-z0-9])?$")
_APP_PASSWORD = re.compile(r"^[a-z0-9]{4}(-[a-z0-9]{4}){3}$")


def clean_handle(value) -> str:
	"""name, @name.bsky.social or a profile link → name.bsky.social; "" when it can't be a username."""
	v = _HIDDEN.sub("", str(value or "")).lower()
	if "/profile/" in v:
		v = v.split("/profile/", 1)[1].split("/")[0].split("?")[0]
	v = v.lstrip("@")
	if v and "." not in v:
		v += ".bsky.social"
	return v if _HANDLE.match(v) else ""


def clean_app_password(value) -> str:
	"""The app password, or "" when it isn't shaped like one (somebody's main password must never be sent on)."""
	v = _HIDDEN.sub("", str(value or "")).lower()
	return v if _APP_PASSWORD.match(v) else ""


def sign_in_problem(error) -> str:
	"""rejected (wrong username or app password), taken (connected by someone else) or service."""
	e = str(error or "").lower()
	if "external id already exists" in e:
		return "taken"
	if "invalid identifier" in e or "password" in e or "unable to resolve handle" in e:
		return "rejected"
	return "service"


def offered_platforms(platforms: list[dict], can: str = "") -> list[dict]:
	"""App versions without the app password screen aren't offered services that need it."""
	return [p for p in platforms if p["connection_type"] != APP_PASSWORD or APP_PASSWORD in (can or "").split(",")]


# --- quizzes on the Share tab -------------------------------------------------

_SCRIPTS = {"ta": "\u0b80-\u0bff", "hi": "\u0900-\u097f", "mr": "\u0900-\u097f", "te": "\u0c00-\u0c7f",
			"kn": "\u0c80-\u0cff", "ml": "\u0d00-\u0d7f", "bn": "\u0980-\u09ff", "gu": "\u0a80-\u0aff",
			"pa": "\u0a00-\u0a7f", "or": "\u0b00-\u0b7f"}
_NAMES = {"tamil": "ta", "hindi": "hi", "telugu": "te", "kannada": "kn", "malayalam": "ml", "marathi": "mr",
		  "bengali": "bn", "gujarati": "gu", "punjabi": "pa", "odia": "or"}


def guess_language(title: str) -> str:
	"""A first guess for a quiz's Share Language, from its title's script or a language named in it; else English.
	Only used to fill the field once: admins change it on the quiz."""
	t = title or ""
	for code, chars in _SCRIPTS.items():
		if re.search(f"[{chars}]", t):
			return code
	low = t.lower()
	for name, code in _NAMES.items():
		if re.search(rf"\b{name}\b", low):
			return code
	return "en"


def quizzes_for(rows: list[dict], language: str) -> list[dict]:
	"""The quizzes to offer: in the person's language; when there are none, the English ones (as content falls back
	to how it was written). Hidden ones never."""
	lang = (language or "en").lower()
	shown = [r for r in rows if not r.get("tob_share_off")]
	mine = [r for r in shown if (r.get("tob_language") or "en").lower() == lang]
	return mine or [r for r in shown if (r.get("tob_language") or "en").lower() == "en"]


def content_types(text: str) -> list[str]:
	"""A Share Type's Content Type: one, or several split by commas ("Prayer, Salvation Prayer")."""
	return [t.strip() for t in (text or "").split(",") if t.strip()] or [""]
