"""What happens when two phones changed the same saved thing (pure functions; no site or database needed).

- The newest change wins, for folders, saved verses, highlights, songs, AI answers, prayer progress and
  reader preferences.
- Notes are never lost: if the phone had not seen the note already on the server, both texts are kept.
- Prayer progress from two phones is joined (prayed days, notes, private prayers), never replaced.
"""

KINDS = ("folder", "verse", "highlight", "note", "song", "ai_answer", "prayer", "pref")
# Kinds whose contents may be long (a note, an AI answer).
LONG_KINDS = ("note", "ai_answer", "prayer")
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


def merge_prayer(a: dict, b: dict) -> dict:
	"""Prayer progress from two phones, joined so no prayed day, note or prayer is lost:
	days and removed things are joined, counts take the larger, notes and prayers are joined by id
	(the one prayed more often wins), anything listed as removed stays out."""
	a, b = a or {}, b or {}
	gone = sorted(set(a.get("gone") or []) | set(b.get("gone") or []))
	gone_set = set(gone)
	days = sorted(set(a.get("days") or []) | set(b.get("days") or []))[-400:]
	done = dict(a.get("pathDone") or {})
	for k, v in (b.get("pathDone") or {}).items():
		try:
			done[k] = max(int(done.get(k) or 0), int(v or 0))
		except (TypeError, ValueError):
			pass
	notes = {}
	for n in (a.get("notes") or []) + (b.get("notes") or []):
		if isinstance(n, dict) and n.get("at") and f"note:{n['at']}" not in gone_set:
			notes[n["at"]] = n
	mine = {}
	for m in (a.get("mine") or []) + (b.get("mine") or []):
		if not isinstance(m, dict) or not m.get("id") or m["id"] in gone_set:
			continue
		old = mine.get(m["id"])
		if old is None or int(m.get("count") or 0) > int(old.get("count") or 0) or (m.get("answered") and not old.get("answered")):
			mine[m["id"]] = m
	newest = b if (b.get("changed") or 0) >= (a.get("changed") or 0) else a
	try:
		times = max(int(a.get("times") or 0), int(b.get("times") or 0))
	except (TypeError, ValueError):
		times = 0
	out = {
		"days": days,
		"times": times,
		"path": newest.get("path") or a.get("path") or b.get("path"),
		"pathDone": done,
		"amen": max(a.get("amen") or "", b.get("amen") or "") or None,
		"notes": sorted(notes.values(), key=lambda n: n["at"], reverse=True)[:200],
		"mine": list(mine.values()),
		"gone": gone[-500:],
		"changed": max(a.get("changed") or 0, b.get("changed") or 0),
	}
	return out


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

	if item["kind"] == "prayer" and not new["deleted"] and not stored["deleted"]:
		payload = merge_prayer(stored["payload"], new["payload"])
		if payload == stored["payload"]:
			return None
		return {"payload": payload, "deleted": False, "changed_ms": max(new["changed_ms"], stored["changed_ms"])}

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
