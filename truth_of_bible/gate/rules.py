"""Gate, the Bible game: prices and XP rules that need no site or database, so they can be tested on their own.

The phone tells the server what the player did, never what it is worth: amounts and limits are decided here."""

import re

#: Ledger categories. GAME = XP earned in Gate. SHOP = bought, given back or brought in by his own shops (0 XP, only `spent`).
GAME = "Gate game"
SHOP = "Gate shop"

#: what the phone may send as the key of something earned: kind:rest
_KEY = re.compile(r"^(task|review|fun|play|before):[A-Za-z0-9_\-:. ']{1,90}$")
_REF = re.compile(r"^[A-Za-z0-9_\-]{1,60}$")
_LINE = re.compile(r"^([a-z][a-z0-9_]{0,40})\s*=\s*(\d{1,7})(?:\s*,\s*(\d{1,6}))?$")

_VERSE = re.compile(r"^([1-3]? ?[A-Za-z]+(?: [A-Za-z]+)*) \d{1,3}:(\d{1,3})(?:-(\d{1,3}))?$")
#: the names of the books that the game knows (bible_text.gd)
BOOKS = frozenset(b.strip() for b in """genesis, exodus, leviticus, numbers, deuteronomy, joshua, judges, ruth, 1 samuel, 2 samuel, 1 kings, 2 kings,
	1 chronicles, 2 chronicles, ezra, nehemiah, esther, job, psalm, psalms, proverbs, ecclesiastes, song of songs, isaiah, jeremiah,
	lamentations, ezekiel, daniel, hosea, joel, amos, obadiah, jonah, micah, nahum, habakkuk, zephaniah, haggai, zechariah, malachi,
	matthew, mark, luke, john, acts, romans, 1 corinthians, 2 corinthians, galatians, ephesians, philippians, colossians,
	1 thessalonians, 2 thessalonians, 1 timothy, 2 timothy, titus, philemon, hebrews, james, 1 peter, 2 peter, 1 john, 2 john,
	3 john, jude, revelation""".split(","))

#: XP from before the player had an account, paid once.
BEFORE_MOST = 1500


def read_prices(text: str) -> tuple[dict, dict, list]:
	"""The Prices field: one thing per line, `id = price` or `id = price, XP it brings every day`. Lines with # are
	headings. Returns (prices, daily, lines that can't be read)."""
	prices, daily, wrong = {}, {}, []
	for raw in (text or "").splitlines():
		line = raw.strip()
		if not line or line.startswith("#"):
			continue
		m = _LINE.match(line)
		if not m:
			wrong.append(line)
			continue
		prices[m[1]] = int(m[2])
		if m[3]:
			daily[m[1]] = int(m[3])
	return prices, daily, wrong


def parts(text: str) -> dict:
	"""{thing: heading it stands under} of a price text."""
	out, part = {}, ""
	for line in (text or "").splitlines():
		if line.startswith("#"):
			part = line.strip("# ")
		elif "=" in line:
			out[line.split("=")[0].strip()] = part
	return out


def good_verse(text) -> bool:
	"""One place of the Bible with its English name, as the game can read it: Matthew 25:35, 1 John 3:18, Luke 5:4-6."""
	m = _VERSE.match(text) if isinstance(text, str) else None
	return bool(m) and m[1].lower() in BOOKS and (not m[3] or int(m[2]) < int(m[3]))


def good_ref(ref) -> bool:
	return isinstance(ref, str) and bool(_REF.match(ref))


def clean_earned(raw) -> dict | None:
	"""One thing the player earned XP for, as the phone sent it. None when it can't be used."""
	if not isinstance(raw, dict):
		return None
	key = str(raw.get("key") or "")
	if not _KEY.match(key):
		return None
	try:
		xp = int(raw.get("xp") or 0)
	except (TypeError, ValueError, OverflowError):
		return None
	return {"key": key, "xp": max(0, xp), "title": str(raw.get("title") or "").strip()[:120]}


def _mission_name(task: str) -> str:
	"""The row of a task: "city_taxi" -> taxi, "patient_3" -> patient, "room_sad_girl" -> room, everything else -> no row."""
	if task.startswith("city_"):
		return task.removeprefix("city_")
	head = task.split("_", 1)[0]
	return head if "_" in task and head in ("patient", "room") else ""


def missions(rows) -> dict:
	"""What the phone gets from the rows of Gate in TOB XP Mission."""
	out = {"missions": {}, "missions_closed": [], "mission_verses": {}}
	for r in rows:
		name = r["activity"].removeprefix("gate:")
		out["missions"][name] = max(0, int(r["xp"] or 0))
		if not int(r["enabled"] or 0):
			out["missions_closed"].append(name)
		if r["verse"]:
			out["mission_verses"][name] = r["verse"]
	return out


def worth(item: dict, cfg: dict, play_today: int) -> int:
	"""XP for one earned thing. The phone's number counts only up to what its kind may give."""
	kind, rest = item["key"].split(":", 1)
	if kind == "task":
		missions = cfg.get("missions", {})
		if rest.startswith("event_"):
			return missions.get(rest, cfg["story_xp"])
		known = missions.get(_mission_name(rest))
		return known if known is not None else min(item["xp"], cfg["task_most"])
	if kind == "review":
		return cfg["review_xp"]
	if kind == "fun":
		return cfg["fun_xp"]
	if kind == "play":
		return max(0, min(item["xp"], cfg["play_day"] - play_today))
	return min(item["xp"], BEFORE_MOST)


def version_tuple(v: str) -> tuple:
	nums = [int(re.sub(r"\D", "", p) or 0) for p in str(v or "").strip().split(".")]
	return tuple((nums + [0, 0, 0])[:3])


def update_state(version: str, latest: str, oldest: str) -> str:
	""""must" = too old to play, "can" = a newer one is there, "" = fine."""
	if not version:
		return ""
	if oldest and version_tuple(version) < version_tuple(oldest):
		return "must"
	if latest and version_tuple(version) < version_tuple(latest):
		return "can"
	return ""
