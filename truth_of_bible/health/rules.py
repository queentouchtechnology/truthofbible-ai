"""App Health: what a phone's report may contain and what it means (pure functions; no site or database needed).

Phones never send a phone number, IMEI, serial number, or the words in notes and prayers. Anything that looks
like an email address, a long number, a key or a web address's details is also taken out here, because error
messages can carry them."""

import hashlib
import re
from datetime import datetime, timedelta

KINDS = ("start", "use", "member")  # start failed | one use of the app | the member's own report
PLATFORMS = ("android", "ios", "web")
CANT_OPEN, FEATURE, WORKING = "Can't open", "Feature problem", "Working"

MAX_ERRORS, MAX_SCREENS, MAX_FEATURES, MAX_STEPS, MAX_STACK = 20, 40, 30, 20, 8
MAX_TEXT, MAX_MESSAGE = 300, 2000

_ID = re.compile(r"^[A-Za-z0-9-]{16,64}$")
_KEY = re.compile(r"^[a-z0-9_]{1,40}$")
_SCRUB = (
	(re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[email]"),
	(re.compile(r"(https?://[^\s?#]+)[?#]\S*"), r"\1"),
	(re.compile(r"(?i)\b(token|bearer|basic|sid|key|secret|password)\b(\s*[:=]\s*|\s+)\S+"), r"\1 [hidden]"),
	(re.compile(r"\+?\d[\d\s-]{7,}\d"), "[number]"),
)

STEP_NAMES = {
	"certificates": "Certificates", "notifications": "Notifications", "link": "Opening link", "version": "App version",
	"saved_data": "Opening saved data", "sign_in": "Sign-in", "settings": "Settings", "first_screen": "First screen",
}


def scrub(value, limit: int = MAX_TEXT) -> str:
	text = str(value or "").replace("\x00", "")[: limit * 4]
	for pattern, put in _SCRUB:
		text = pattern.sub(put, text)
	return text.strip()[:limit]


def _int(value, low=0, high=10**9):
	try:
		n = int(float(value))
	except (TypeError, ValueError, OverflowError):
		return None
	return n if low <= n <= high else None


def _list(value, limit):
	return [v for v in value if isinstance(v, dict)][:limit] if isinstance(value, list) else []


def _when(ms, now: datetime, now_ms: int):
	"""The phone's time as site time. A phone clock ahead of ours counts as now."""
	n = _int(ms, 1, 10**14)
	if n is None or n >= now_ms:
		return now
	return max(now - timedelta(milliseconds=now_ms - n), now - timedelta(days=60))


def clean(raw, now: datetime, now_ms: int):
	"""One report as it will be stored, or None when it can't be used."""
	if not isinstance(raw, dict):
		return None
	report_id, install = str(raw.get("id") or ""), str(raw.get("install") or "")
	kind, platform = raw.get("kind"), str(raw.get("platform") or "").lower()
	if not _ID.match(report_id) or not _ID.match(install) or kind not in KINDS or platform not in PLATFORMS:
		return None
	d = raw.get("device") if isinstance(raw.get("device"), dict) else {}
	start = raw.get("start") if isinstance(raw.get("start"), dict) else {}
	stopped = str(start.get("stopped_at") or "")
	features = {}
	for f in _list(raw.get("features"), MAX_FEATURES):
		key = str(f.get("key") or "")
		if _KEY.match(key):
			features[key] = {
				"name": scrub(f.get("name"), 40) or key, "ok": _int(f.get("ok"), 0, 10000) or 0,
				"failed": _int(f.get("failed"), 0, 10000) or 0, "why": scrub(f.get("why"), 140),
			}
	errors = []
	for e in _list(raw.get("errors"), MAX_ERRORS):
		text = scrub(e.get("text"))
		if text:
			stack = e.get("stack") if isinstance(e.get("stack"), list) else []
			errors.append({
				"text": text, "where": scrub(e.get("where"), 80), "screen": scrub(e.get("screen"), 60),
				"times": _int(e.get("times"), 1, 10000) or 1, "stack": [scrub(s, 160) for s in stack[:MAX_STACK]],
			})
	return {
		"id": report_id, "install": install, "kind": kind, "platform": platform, "at": _when(raw.get("at_ms"), now, now_ms),
		"app_version": scrub(raw.get("app_version"), 20), "build": scrub(raw.get("build"), 12),
		"device": {
			"model": scrub(d.get("model"), 80), "brand": scrub(d.get("brand"), 40), "os_version": scrub(d.get("os_version"), 40),
			"ram_mb": _int(d.get("ram_mb"), 0, 10**6), "ram_free_mb": _int(d.get("ram_free_mb"), 0, 10**6),
			"disk_mb": _int(d.get("disk_mb"), 0, 10**8), "disk_free_mb": _int(d.get("disk_free_mb"), 0, 10**8),
			"language": scrub(d.get("language"), 20), "text_size": scrub(d.get("text_size"), 20), "network": scrub(d.get("network"), 20),
			"notifications": scrub(d.get("notifications"), 20),
		},
		"start": {
			"ok": bool(start.get("ok")) if start else None, "ms": _int(start.get("ms"), 0, 600000),
			"stopped_at": stopped if _KEY.match(stopped) else "", "tries": _int(start.get("tries"), 0, 1000) or 0,
			"steps": [
				{"key": str(s.get("key")), "ms": _int(s.get("ms"), 0, 600000)}
				for s in _list(start.get("steps"), MAX_STEPS) if _KEY.match(str(s.get("key") or ""))
			],
		},
		"screens": [
			{"name": scrub(s.get("name"), 60), "ms": _int(s.get("ms"), 0, 120000), "times": _int(s.get("times"), 1, 10000) or 1}
			for s in _list(raw.get("screens"), MAX_SCREENS) if s.get("name") and _int(s.get("ms"), 0, 120000) is not None
		],
		"server_ms": _int(raw.get("server_ms"), 0, 120000), "seconds": _int(raw.get("seconds"), 0, 86400),
		"features": features, "errors": errors,
		"area": scrub(raw.get("area"), 40), "message": str(raw.get("message") or "").strip()[:MAX_MESSAGE] if kind == "member" else "",
		"ticket": scrub(raw.get("ticket"), 60) if kind == "member" else "",
	}


def merge_features(stored, new: dict, at: str) -> dict:
	"""Adds one report's feature results to what the phone had: when each last worked and last failed."""
	out = dict(stored) if isinstance(stored, dict) else {}
	for key, f in new.items():
		was = out.get(key) if isinstance(out.get(key), dict) else {}
		row = {"name": f["name"], "ok": int(was.get("ok") or 0) + f["ok"], "failed": int(was.get("failed") or 0) + f["failed"],
			"ok_at": was.get("ok_at") or "", "failed_at": was.get("failed_at") or "", "why": was.get("why") or ""}
		row["last_ok"], row["last_failed"] = f["ok"], f["failed"]
		if f["ok"]:
			row["ok_at"] = max(row["ok_at"], at)
		if f["failed"]:
			row["failed_at"], row["why"] = max(row["failed_at"], at), f["why"] or row["why"]
		out[key] = row
	return out


def feature_state(f: dict) -> str:
	"""Working, Sometimes (worked and failed the last time it was used) or Failing."""
	ok, failed = int(f.get("last_ok") or 0), int(f.get("last_failed") or 0)
	if failed and ok:
		return "Sometimes"
	return "Failing" if failed else "Working"


def phone_status(start_ok, features: dict) -> str:
	if start_ok is False:
		return CANT_OPEN
	return FEATURE if any(feature_state(f) == "Failing" for f in features.values()) else WORKING


def fingerprint(text: str, where: str = "") -> str:
	"""The same problem on different phones gets the same key: numbers and quoted words are left out."""
	plain = re.sub(r"'[^']*'|\"[^\"]*\"", "'…'", text.split("\n")[0].lower())
	plain = re.sub(r"0x[0-9a-f]+|\d+", "#", plain)
	return hashlib.sha256(f"{where}|{plain}".encode()).hexdigest()[:32]


def problems(report: dict) -> list:
	"""The problems one report tells about, worst first."""
	out, start = [], report["start"]
	if start["ok"] is False:
		step = start["stopped_at"]
		cause = report["errors"][0] if report["errors"] else None
		text = cause["text"] if cause else "No error was given"
		out.append({
			"key": fingerprint(text if cause else "", "start:" + step), "kind": CANT_OPEN, "step": step, "times": 1,
			"title": f"App doesn't open: {STEP_NAMES.get(step, step or 'starting')}", "text": text, "stack": cause["stack"] if cause else [],
		})
		return out
	for e in report["errors"]:
		where = e["screen"] or e["where"]
		out.append({"key": fingerprint(e["text"], e["where"]), "kind": FEATURE, "step": "", "times": e["times"],
			"title": (f"{where}: " if where else "") + e["text"][:100], "text": e["text"], "stack": e["stack"]})
	return out


def version_key(version) -> tuple:
	"""'1.4.10' comes after '1.4.9'."""
	return tuple(int(n) for n in re.findall(r"\d+", str(version or ""))[:4])


def opens_again(fixed_in: str, seen_in: str) -> bool:
	"""A problem marked fixed is open again when it is seen in that version or a later one."""
	return bool(fixed_in) and bool(seen_in) and version_key(seen_in) >= version_key(fixed_in)


# --- the admin screens and alerts ---


def middle(values, part: float = 0.5):
	"""The value at `part` of the way through (0.5: the usual one; 0.9: the slowest 1 in 10). None without values."""
	v = sorted(x for x in values if x is not None)
	return v[min(len(v) - 1, int(len(v) * part))] if v else None


def start_steps(steps: list, stopped_at: str, ok) -> list:
	"""Every part of opening the app, in order: done, stopped or waiting. Parts too quick to time have no ms."""
	times = {s.get("key"): s.get("ms") for s in steps if isinstance(s, dict)}
	out, reached = [], True
	for key, name in STEP_NAMES.items():
		if key == "version":  # older test builds only
			continue
		if not ok and key == stopped_at:
			out.append({"name": name, "state": "stopped", "ms": None})
			reached = False
		elif reached and (ok or stopped_at):
			out.append({"name": name, "state": "done", "ms": times.get(key)})
		else:
			out.append({"name": name, "state": "waiting", "ms": None})
	return out


def slow_reason(ram_mb, ram_free_mb, server_ms, usual_server_ms) -> str:
	"""The likeliest reason one start was slow."""
	if (ram_mb and ram_mb <= 3200) or (ram_mb and ram_free_mb and ram_free_mb * 100 < ram_mb * 12):
		return "Phone is short of memory"
	if server_ms and server_ms >= 1500:
		# Slow for this phone while others are answered quickly: its internet, not our server.
		return "Server replied late" if (usual_server_ms or 0) >= 1500 else "Slow internet"
	return "App work"


SERVICES = {
	"app": "App server", "ai": "AI answers", "voice": "Voice", "email": "Email", "push": "App notifications", "whatsapp": "WhatsApp",
	"community": "Community", "disk": "Disk space", "backup": "Backup",
}


def service_step(was: dict, ok: bool, ms, slow_times: float) -> dict:
	"""A service after one more check. Slow or stopped only when two checks in a row say so: one lost answer is nothing."""
	fails, slows, usual, status = was.get("fails") or 0, was.get("slows") or 0, was.get("usual_ms") or 0, was.get("status") or "Working"
	if status == "Switched off":
		status = "Working"
	if not ok:
		fails += 1
		return {"status": "Stopped" if fails >= 2 else status, "fails": fails, "slows": 0, "usual_ms": usual}
	slow = bool(ms and usual and ms >= max(2000, usual * max(1.5, slow_times)))
	slows = slows + 1 if slow else 0
	if ms and not slow:
		usual = round(usual * 0.95 + ms * 0.05) if usual else ms
	if slow and slows < 2:
		status = "Working" if status == "Stopped" else status
	else:
		status = "Slow" if slow else "Working"
	return {"status": status, "fails": 0, "slows": slows, "usual_ms": usual}


# --- Play Console (Play Developer Reporting) ---


def play_value(row: dict, metric: str):
	"""A rate as a percentage, or None when Google hides it."""
	for m in row.get("metrics") or []:
		if m.get("metric") == metric:
			try:
				return round(float((m.get("decimalValue") or {})["value"]) * 100, 3)
			except (KeyError, TypeError, ValueError):
				return None
	return None


def play_day(row: dict) -> tuple:
	t = row.get("startTime") or {}
	return t.get("year") or 0, t.get("month") or 0, t.get("day") or 0


def play_newest(rows: list, metric: str, dimension: str = "") -> dict:
	"""The newest day's value for each version or phone model ("" without a dimension)."""
	out, days = {}, {}
	for row in rows or []:
		value = play_value(row, metric)
		if value is None:
			continue
		key = ""
		if dimension:
			dim = next((d for d in row.get("dimensions") or [] if d.get("dimension") == dimension), None)
			if not dim:
				continue
			key = str(dim.get("valueLabel") or dim.get("stringValue") or dim.get("int64Value") or "")
		if key not in days or play_day(row) > days[key]:
			out[key], days[key] = value, play_day(row)
	return out


def play_issue(i: dict, versions: dict) -> dict:
	code = str((i.get("lastAppVersion") or {}).get("versionCode") or "")
	freeze = "NOT_RESPONDING" in (i.get("type") or "")
	return {
		"freeze": freeze, "cause": scrub(i.get("cause"), 160), "where": scrub(i.get("location"), 120), "build": code, "version": versions.get(code, ""),
		"members": _int(i.get("distinctUsers")) or 0, "times": _int(i.get("errorReportCount")) or 0,
		"last": str(i.get("lastErrorReportTime") or "")[:10], "link": i.get("issueUri") if str(i.get("issueUri") or "").startswith("https://play.google.com/") else "",
	}


def play_step(status: int, text: str) -> str:
	"""What is still missing in Google's settings: "enable" the service, "invite" the account, or something "other"."""
	if status == 403 and ("SERVICE_DISABLED" in text or "has not been used" in text):
		return "enable"
	return "invite" if status in (401, 403, 404) else "other"


def next_reminder(sent: list, today, push: bool, email: bool, email_after: int, again: int, most: int):
	"""What a member on an older version gets today: ("push" or "email", reminder number), or None.

	One reminder is an app notification, then an email when they haven't updated some days later. `sent` holds what
	they already got about this version: {automatic, way, turn, day}. `push` and `email`: can get it, and it is on."""
	if not (push or email):
		return None
	mine = [s for s in sent if s["automatic"]]
	quiet = (today - max(s["day"] for s in sent)).days if sent else None
	if quiet is not None and quiet < email_after:  # also after a reminder an admin sent by hand
		return None
	turn = max((s["turn"] for s in mine), default=0)
	this = [s for s in mine if s["turn"] == turn]
	if this and email and all(s["way"] != "email" for s in this):
		return "email", turn
	if turn >= most or (this and (today - min(s["day"] for s in this)).days < again):
		return None
	return ("push" if push else "email"), turn + 1


def in_quiet(hour: int, start: int, end: int) -> bool:
	if start == end:
		return False
	return start <= hour < end if start < end else hour >= start or hour < end


def is_worse(new_failed: int, new_all: int, old_failed: int, old_all: int, times: float) -> bool:
	"""A new version fails `times` more often than the one before. Too few phones prove nothing."""
	if new_all < 10 or old_all < 10 or new_failed < 3:
		return False
	return new_failed / new_all >= max(old_failed / old_all, 0.005) * times
