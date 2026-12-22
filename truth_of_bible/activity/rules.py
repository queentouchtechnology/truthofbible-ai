"""Checks one activity row as a phone sent it (pure functions; no site or database needed).

A row is the phone's own record of something the member did. The phone gives it an id (`key`) that
never changes, so the same row can be updated later (reading on in the same chapter moves its verse)
or removed (the member deletes it from the Activity screen)."""

import json
import re

MAX_KEY = 80
MAX_TITLE = 200
MAX_TEXT = 1000
MAX_REF = 140
MAX_EXTRA = 4000
_KIND = re.compile(r"^[A-Za-z][A-Za-z0-9_ ]{0,39}$")


def clamp_ms(value, now_ms: int) -> int:
	"""A phone with a wrong clock must not write the future: never later than the server's own time."""
	try:
		ms = int(value)
	except (TypeError, ValueError):
		return now_ms
	return now_ms if ms <= 0 or ms > now_ms else ms


def _int(value):
	try:
		n = int(value)
	except (TypeError, ValueError):
		return None
	return n if 0 < n < 100_000 else None


def _text(value, limit: int) -> str:
	return str(value or "").strip()[:limit]


def clean(raw, now_ms: int) -> dict | None:
	"""One row, checked and trimmed; None when it can't be used."""
	if not isinstance(raw, dict):
		return None
	key = _text(raw.get("key"), MAX_KEY + 1)
	if not key or len(key) > MAX_KEY:
		return None
	changed = clamp_ms(raw.get("changed_ms"), now_ms)
	if raw.get("deleted"):
		return {"key": key, "deleted": True, "changed_ms": changed}
	kind = _text(raw.get("kind"), 41)
	if not _KIND.match(kind):
		return None
	extra = raw.get("extra")
	extra = json.dumps(extra, ensure_ascii=False) if isinstance(extra, dict) and extra else ""
	if len(extra) > MAX_EXTRA:
		extra = ""
	return {
		"key": key,
		"deleted": False,
		"changed_ms": changed,
		"kind": kind,
		"title": _text(raw.get("title"), MAX_TITLE),
		"description": _text(raw.get("description"), MAX_TEXT),
		"ref": _text(raw.get("ref"), MAX_REF),
		"book": _int(raw.get("book")),
		"chapter": _int(raw.get("chapter")),
		"verse": _int(raw.get("verse")),
		"at_ms": clamp_ms(raw.get("at_ms") or raw.get("changed_ms"), now_ms),
		"extra": extra,
	}


def keep(stored_ms: int | None, stored_deleted: bool, item: dict) -> bool:
	"""Store `item`? Only when it is newer than what is stored; a removed row stays removed
	unless the phone changed it after removing."""
	if stored_ms is None:
		return not item["deleted"]
	if item["deleted"] and stored_deleted:
		return False
	return item["changed_ms"] >= stored_ms
