"""Bible School through Quiz Master Plus (decision 0005 in the Quiz Master Plus docs): pure rules, no site needed.

    python -m unittest truth_of_bible.tests.test_bible_school_qmp
"""

import hashlib
import hmac
from datetime import datetime, timedelta

#: The Bible School's learning happens in Quiz Master Plus; Truth of Bible shows it and gives points for it.
SCOPES = "profile enrol learning.read results.read"
DEFAULT_REDIRECT = "truthofbible://qmp-connect"
WEBHOOK_TOLERANCE = timedelta(minutes=5)
REFRESH_MARGIN = timedelta(minutes=2)

#: Quiz Master Plus event -> Truth of Bible reward rule (rewards/engine.py RULES).
EVENT_REWARD = {
	"lesson.completed": "bible_school_lesson",
	"quiz.submitted": "bible_school_quiz",
	"certificate.issued": "bible_school_certificate",
}


def verify_signature(secret: str, header: str | None, body: str, now: datetime) -> bool:
	"""`X-QMP-Signature: t=<unix>,v1=<hex HMAC-SHA256 of "<t>.<body>">`, within 5 minutes. Fails closed."""
	if not secret or not header:
		return False
	parts = {}
	for p in header.split(","):
		k, _, v = p.strip().partition("=")
		if k and v:
			parts[k] = v
	try:
		t = int(parts.get("t", ""))
	except ValueError:
		return False
	v1 = parts.get("v1", "").lower()
	if not v1 or abs(now.timestamp() - t) > WEBHOOK_TOLERANCE.total_seconds():
		return False
	mac = hmac.new(secret.encode(), f"{t}.{body}".encode(), hashlib.sha256).hexdigest()
	return hmac.compare_digest(mac, v1)


def needs_refresh(expires_at: datetime | None, now: datetime) -> bool:
	return expires_at is None or expires_at - REFRESH_MARGIN <= now


def expiry(now: datetime, expires_in) -> datetime:
	try:
		seconds = int(expires_in)
	except (TypeError, ValueError):
		seconds = 3600
	return now + timedelta(seconds=max(60, seconds))


def outcome(status_code: int, code: str | None) -> str:
	"""What a Quiz Master Plus error means for the link: `ended` (show Connect again), `paused`, or `retry`."""
	if status_code == 401 or code in ("NOT_CONNECTED", "NOT_A_STUDENT"):
		return "ended"
	if code == "PARTNER_SUSPENDED":
		return "paused"
	return "retry"


def error_code(body) -> tuple[str | None, str | None]:
	"""(code, message) from a Frappe error answer (`_server_messages`: JSON list of JSON messages with a title)."""
	import json
	import re

	if not isinstance(body, dict):
		return None, None
	raw = body.get("_server_messages")
	if isinstance(raw, str):
		try:
			for one in json.loads(raw):
				m = json.loads(one) if isinstance(one, str) else one
				if isinstance(m, dict) and m.get("message"):
					title = str(m.get("title") or "")
					code = title if re.fullmatch(r"[A-Z][A-Z_]+", title) else None
					return code, re.sub(r"<[^>]+>", "", str(m["message"]))
		except (ValueError, TypeError):
			pass
	exc = body.get("exception")
	return None, (str(exc).split(": ")[-1] if exc else None)


def reward_for(event: str, data: dict) -> tuple[str, str | None] | None:
	"""(reward rule, reference for once-per-thing rules) for a Quiz Master Plus event, or None."""
	rule = EVENT_REWARD.get(event)
	if not rule:
		return None
	ref = None
	if event == "certificate.issued":
		ref = str((data or {}).get("certificate") or "") or None
		if not ref:
			return None
	return rule, ref


def same_redirect(given: str, registered: str) -> bool:
	return (given or "").strip().rstrip("/") == (registered or "").strip().rstrip("/")
