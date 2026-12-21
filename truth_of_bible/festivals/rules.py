"""What a festival shows, and when (pure functions; no site or database needed)."""

from datetime import date, datetime, time, timedelta

STRIP_AND_DAY = "Strip, large card on the festival day"
STRIP = "Strip every day"
LARGE = "Large card every day"
DAY_ONLY = "Only on the festival day"
CARD_STYLES = [STRIP_AND_DAY, STRIP, LARGE, DAY_ONLY]

# A festival's words in one language.
TEXTS = ["label", "greeting", "message", "scene_line", "page_title"]

WORDS = ["read", "share", "hide", "hidden", "undo", "tap_to_continue", "week"]


def day_of(festival_day: date) -> tuple[datetime, datetime]:
	start = datetime.combine(festival_day, time.min)
	return start, start + timedelta(days=1)


def problem(start: datetime, end: datetime, style: str, festival_day: date | None) -> str | None:
	"""Why these settings can't be saved, or None."""
	if end <= start:
		return "End must be after Start."
	if style == DAY_ONLY and not festival_day:
		return "Choose the Festival Day, or pick another way to show it."
	if festival_day:
		first, last = day_of(festival_day)
		if last <= start or first >= end:
			return "The Festival Day must be between Start and End."
	return None


def shown(start: datetime, end: datetime, style: str | None, festival_day: date | None) -> dict:
	"""When it shows, as a strip or a large card, and the day a strip grows into the large card.
	"Only on the festival day" is sent as that day's own start and end, so older apps and the website follow it too."""
	style = style or STRIP_AND_DAY
	day = day_of(festival_day) if festival_day else None
	if style == DAY_ONLY and day:
		return {"start": max(start, day[0]), "end": min(end, day[1]), "card": "large", "day": None}
	return {
		"start": start,
		"end": end,
		"card": "large" if style in (LARGE, DAY_ONLY) else "strip",
		"day": day if style == STRIP_AND_DAY else None,
	}


def texts(doc: dict, rows: list[dict]) -> dict:
	"""{"en": {...}, "ta": {...}}: the main fields are English, the Tamil fields are Tamil, rows add or replace."""
	out = {}

	def put(language, row, end=""):
		if row.get("greeting" + end):
			out[(language or "").split("-")[0].lower()] = {f: row.get(f + end) or "" for f in TEXTS}

	put("en", doc)
	put("ta", doc, "_ta")
	for r in rows:
		put(r.get("language"), r)
	return out


def scene_problem(doc: dict) -> str | None:
	"""Why the moving scene can't be saved like this, or None."""
	if not doc.get("moving_scene"):
		return None
	if not doc.get("scene_still") or not doc.get("scene_loop"):
		return "The moving scene needs a Still Picture and a Looping Video."
	for field, label in (("scene_loop", "Looping Video"), ("open_video", "Opening Video")):
		if doc.get(field) and not doc[field].split("?")[0].lower().endswith(".mp4"):
			return f"The {label} must be an MP4 file."
	if doc.get("open_video") and not (doc.get("open_seconds") or 0) > 0:
		return "Say how many seconds the Opening Part of the Opening Video lasts."
	return None


def clip(doc: dict) -> dict | None:
	"""The moving scene for the app (its files, lengths, size and colours), or None for the strip or card."""
	if not doc.get("moving_scene") or scene_problem(doc):
		return None
	return {
		"still": doc["scene_still"],
		"loop": doc["scene_loop"],
		"open_still": doc.get("open_still") or "",
		"open": doc.get("open_video") or "",
		"open_ms": round((doc.get("open_seconds") or 0) * 1000),
		"close_ms": round((doc.get("close_seconds") or 0) * 1000),
		"height": round((doc.get("scene_height") or 106) / 100, 4),
		"spare_sky": round((doc.get("spare_sky") or 0) / 100, 4),
		"title_color": doc.get("title_color") or "#FFE3A3",
		"sky_color": doc.get("sky_color") or "#0C143A",
	}
