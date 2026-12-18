"""What a festival shows, and when (pure functions; no site or database needed)."""

from datetime import date, datetime, time, timedelta

STRIP_AND_DAY = "Strip, large card on the festival day"
STRIP = "Strip every day"
LARGE = "Large card every day"
DAY_ONLY = "Only on the festival day"
CARD_STYLES = [STRIP_AND_DAY, STRIP, LARGE, DAY_ONLY]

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

	def put(language, label, greeting, message):
		if greeting:
			out[(language or "").split("-")[0].lower()] = {"label": label or "", "greeting": greeting, "message": message or ""}

	put("en", doc.get("label"), doc.get("greeting"), doc.get("message"))
	put("ta", doc.get("label_ta"), doc.get("greeting_ta"), doc.get("message_ta"))
	for r in rows:
		put(r.get("language"), r.get("label"), r.get("greeting"), r.get("message"))
	return out
