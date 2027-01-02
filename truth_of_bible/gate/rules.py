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


def worth(item: dict, cfg: dict, play_today: int) -> int:
	"""XP for one earned thing. The phone's number counts only up to what its kind may give."""
	kind, rest = item["key"].split(":", 1)
	if kind == "task":
		if rest.startswith("event_"):
			return cfg["story_xp"]
		known = cfg.get("missions", {}).get(rest.removeprefix("city_")) if rest.startswith("city_") else None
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
