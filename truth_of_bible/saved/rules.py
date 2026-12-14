"""What happens when two phones changed the same saved thing (pure functions; no site or database needed).

- The newest change wins, for folders, saved verses, highlights and songs.
- Notes are never lost: if the phone had not seen the note already on the server, both texts are kept.
"""

KINDS = ("folder", "verse", "highlight", "note", "song")
MAX_KEY = 140
MAX_PAYLOAD = 20_000
MAX_NOTE = 60_000


def merge_notes(stored: str, incoming: str) -> str:
	"""Both texts, the older one first; once when one already holds the other."""
	a, b = (stored or "").strip(), (incoming or "").strip()
	if not a or a in b:
		return b
	if not b or b in a:
		return a
	return f"{a}\n\n{b}"


def clamp_ms(value, now_ms: int) -> int:
	"""A phone with a wrong clock must not win forever: never later than the server's own time."""
	try:
		ms = int(value)
	except (TypeError, ValueError):
		return now_ms
	return now_ms if ms <= 0 or ms > now_ms else ms


def decide(stored: dict | None, item: dict, seen_rev: int) -> dict | None:
	"""What to store for `item`, or None to keep what is stored.

	`stored` is {payload, deleted, changed_ms, rev}; `item` is {kind, payload, deleted, changed_ms};
	`seen_rev` is the newest revision the phone had when it sent this."""
	new = {"payload": item["payload"], "deleted": bool(item["deleted"]), "changed_ms": item["changed_ms"]}
	if stored is None:
		return None if new["deleted"] else new
	if new["deleted"] and stored["deleted"]:
		return None
	if not new["deleted"] and not stored["deleted"] and new["payload"] == stored["payload"]:
		return None

	unseen = stored["rev"] > seen_rev
	if item["kind"] == "note" and unseen:
		if new["deleted"]:
			return None  # the phone removed an older text; the newer one stays
		if not stored["deleted"]:
			newest = new if new["changed_ms"] >= stored["changed_ms"] else stored
			older = stored if newest is new else new
			text = merge_notes(older["payload"].get("note"), newest["payload"].get("note"))
			payload = {**newest["payload"], "note": text[:MAX_NOTE]}
			if payload == stored["payload"]:
				return None
			return {"payload": payload, "deleted": False, "changed_ms": newest["changed_ms"]}
	if new["changed_ms"] < stored["changed_ms"]:
		return None
	return new


def clean(raw, now_ms: int) -> dict | None:
	"""One item as the phone sent it, checked; None when it can't be used."""
	if not isinstance(raw, dict):
		return None
	kind, key = raw.get("kind"), str(raw.get("key") or "").strip()
	if kind not in KINDS or not key or len(key) > MAX_KEY:
		return None
	deleted = bool(raw.get("deleted"))
	payload = raw.get("payload")
	if not deleted and not isinstance(payload, dict):
		return None
	return {"kind": kind, "key": key, "deleted": deleted, "payload": {} if deleted else payload, "changed_ms": clamp_ms(raw.get("changed_ms"), now_ms)}
