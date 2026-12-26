"""App Health: is everything the app needs working? Every 5 minutes each service gets a free question it answers
without cost (no AI answer, email or message is made), and the disk and the backup are looked at.

If this whole server is down it can't tell anyone; only a check from outside can see that."""

import glob
import os
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import frappe
import requests
from frappe import _
from frappe.utils import add_days, cint, flt, get_datetime, get_url, now_datetime, nowdate

from truth_of_bible import errors
from truth_of_bible.health import rules
from truth_of_bible.health.api import SETTINGS

SERVICE, EVENT = "TOB Service", "TOB Service Event"
TIMEOUT = 10


def check() -> None:
	try:
		run()
	except Exception:
		frappe.db.rollback()
		errors.log_error(title="App Health: checking the services failed", message=frappe.get_traceback())


def _key(doctype: str, name: str) -> str:
	from frappe.utils.password import get_decrypted_password

	return get_decrypted_password(doctype, name, "api_key", raise_exception=False) or ""


def _questions() -> dict:
	"""{service: (address, headers, params)}. None: switched off or not set up."""
	conf, out = frappe.get_site_config(), {"app": (get_url("/api/method/ping"), {}, {})}
	used = frappe.get_all("TOB AI Usage Log", fields=["provider"], order_by="creation desc", limit=1)
	providers = frappe.get_all("TOB AI Provider", filters={"enabled": 1}, fields=["name", "provider_key", "base_url"])
	ai = next((p for p in providers if used and p.provider_key == used[0].provider), providers[0] if providers else None)
	key = ai and _key("TOB AI Provider", ai.name)
	out["ai"] = (f"{ai.base_url.rstrip('/')}/models", {"Authorization": f"Bearer {key}"}, {}) if key and ai.base_url else None
	voice = frappe.get_all("TOB TTS Provider", filters={"enabled": 1}, fields=["name", "base_url"], limit=1)
	key = voice and _key("TOB TTS Provider", voice[0].name)
	out["voice"] = ((voice[0].base_url or "https://texttospeech.googleapis.com").rstrip("/") + "/v1/voices", {}, {"languageCode": "en-US", "key": key}) if key else None
	out["email"] = ("https://api.brevo.com/v3/account", {"api-key": conf.get("brevo_api_key")}, {}) if conf.get("brevo_api_key") else None
	chat, token = (conf.get("chatwoot_base_url") or "").rstrip("/"), conf.get("chatwoot_api_token")
	out["whatsapp"] = (f"{chat}/api/v1/accounts/{conf.get('chatwoot_account_id')}/inboxes", {"api_access_token": token}, {}) if chat and token else None
	community = (conf.get("discourse_url") or "").rstrip("/")
	out["community"] = (f"{community}/srv/status", {}, {}) if community else None
	return out


def _ask(question) -> tuple:
	"""(answered, ms, why). Runs in its own thread: nothing of Frappe here. Never puts an address or key in `why`."""
	url, headers, params = question
	start = time.monotonic()
	try:
		status = requests.get(url, headers=headers, params=params, timeout=TIMEOUT).status_code
	except requests.Timeout:
		return False, None, f"No answer in {TIMEOUT} seconds"
	except requests.RequestException:
		return False, None, "Couldn't be reached"
	ms = round((time.monotonic() - start) * 1000)
	if status < 400:
		return True, ms, ""
	return False, None, "Our key was refused" if status in (401, 403) else "Too many questions, or no credit left" if status in (402, 429) else f"Answered with error {status}"


def _push() -> tuple:
	from truth_of_bible.notifications import delivery

	if not frappe.get_site_config().get("firebase_service_account"):
		return None
	start = time.monotonic()
	try:
		ok = bool(delivery._access_token()[0])
	except Exception:
		ok = False
	return ok, round((time.monotonic() - start) * 1000) if ok else None, "" if ok else "Google didn't accept our key"


def computer() -> dict:
	disk = shutil.disk_usage(frappe.get_site_path())
	memory = {}
	try:
		with open("/proc/meminfo") as f:
			for line in f:
				name, value = line.split(":", 1)
				memory[name] = int(value.split()[0]) * 1024
	except (OSError, ValueError):
		pass
	files = [os.path.getmtime(p) for p in glob.glob(frappe.get_site_path("private", "backups", "*database*"))]
	return {
		"disk_used": disk.total - disk.free, "disk_total": disk.total, "memory_total": memory.get("MemTotal"),
		"memory_used": memory["MemTotal"] - memory["MemAvailable"] if "MemTotal" in memory and "MemAvailable" in memory else None,
		# Hours, not a clock time: the computer's clock and the site can be in different time zones.
		"backup_hours": round((time.time() - max(files)) / 3600, 1) if files else None,
	}


def run() -> None:
	s, questions = frappe.get_cached_doc(SETTINGS), _questions()
	asked = {k: q for k, q in questions.items() if q}
	with ThreadPoolExecutor(max_workers=8) as pool:
		answers = dict(zip(asked, pool.map(_ask, asked.values()), strict=True))
	answers.update({k: None for k, q in questions.items() if not q})
	answers["push"] = _push()
	c = computer()
	percent = round(c["disk_used"] * 100 / c["disk_total"])
	answers["disk"] = (percent < (cint(s.disk_percent) or 90), None, f"The disk is {percent}% full")
	hours = c["backup_hours"]
	answers["backup"] = (hours is not None and hours <= (cint(s.backup_hours) or 30), None, "There is no backup" if hours is None else f"The last backup is {round(hours)} hours old")
	for key, answer in answers.items():
		_save(key, answer, flt(s.service_slow_times) or 3)
	frappe.db.commit()


def _save(key: str, answer, slow_times: float) -> None:
	now = now_datetime()
	if not frappe.db.exists(SERVICE, key):
		try:
			frappe.get_doc({"doctype": SERVICE, "service_key": key, "status": "Working", "since": now}).insert(ignore_permissions=True)
		except frappe.DuplicateEntryError:
			frappe.clear_last_message()
	row = frappe.get_doc(SERVICE, key, for_update=True)
	before = row.status
	if answer is None:
		new = {"status": "Switched off", "fails": 0, "slows": 0, "usual_ms": row.usual_ms}
		ms, why = None, ""
	else:
		ok, ms, why = answer
		new = rules.service_step(row.as_dict(), ok, ms, slow_times)
		why = "" if ok else why
	row.update({**new, "ms": ms, "why": why, "checked_at": now})
	if new["status"] != before:
		row.since = now
		for name in frappe.get_all(EVENT, filters={"service_key": key, "ended_at": ["is", "not set"]}, pluck="name"):
			frappe.db.set_value(EVENT, name, "ended_at", now, update_modified=False)
		if new["status"] in ("Slow", "Stopped"):
			frappe.get_doc({"doctype": EVENT, "service_key": key, "status": new["status"], "started_at": now,
				"why": why or _("It took {0} s, usually {1} s").format(round((ms or 0) / 1000, 1), round((new["usual_ms"] or 0) / 1000, 1))}).insert(ignore_permissions=True)
	row.save(ignore_permissions=True)


def _rows() -> dict:
	return {r.service_key: r for r in frappe.get_all(SERVICE, fields=["service_key", "status", "since", "checked_at", "ms", "usual_ms", "why"], limit=0)}


def summary() -> dict:
	rows = _rows()
	return {
		"known": bool(rows), "stopped": [rules.SERVICES[k] for k, r in rows.items() if k in rules.SERVICES and r.status == "Stopped"],
		"slow": [rules.SERVICES[k] for k, r in rows.items() if k in rules.SERVICES and r.status == "Slow"],
	}


def _today() -> dict:
	"""What each service did today, in words' numbers."""
	log = {r[0]: r for r in frappe.db.sql(
		"""select channel, count(*), coalesce(sum(devices_reached), 0), coalesce(sum(devices_failed), 0)
		from `tabTOB Notification Send Log` where sent_at >= %s group by channel""", nowdate())}
	returned = frappe.db.count("TOB Communication Campaign Recipient", {"email_status": "BOUNCED", "modified": [">=", nowdate()]})
	ai = frappe.get_all("TOB AI Usage Log", filters={"status": "success"}, fields=["creation", "duration_ms"], order_by="creation desc", limit=1)
	return {
		"email": {"sent": log["EMAIL"][1] if "EMAIL" in log else 0, "failed": returned},
		"push": {"sent": int(log["PUSH"][2]) if "PUSH" in log else 0, "failed": int(log["PUSH"][3]) if "PUSH" in log else 0},
		"whatsapp": {"sent": frappe.db.count("TOB WhatsApp Message", {"direction": "OUTBOUND", "creation": [">=", nowdate()]}),
			"failed": frappe.db.count("TOB WhatsApp Message", {"direction": "OUTBOUND", "status": "FAILED", "creation": [">=", nowdate()]})},
		"ai": {"last_at": ai[0].creation, "last_ms": ai[0].duration_ms} if ai else {},
	}


def _waiting() -> int | None:
	from frappe.utils.background_jobs import get_queues

	try:
		return sum(q.count for q in get_queues())
	except Exception:
		return None


def page() -> dict:
	rows, today = _rows(), _today()
	c = computer()
	now = now_datetime()
	events = frappe.get_all(EVENT, filters={"started_at": [">=", add_days(now, -7)]}, fields=["service_key", "status", "started_at", "ended_at", "why"],
		order_by="started_at desc", limit=30)
	checked = [r.checked_at for r in rows.values() if r.checked_at]
	return {
		"checked_at": max(checked) if checked else None,
		"services": [{"key": k, "name": name, **{f: rows[k].get(f) for f in ("status", "since", "ms", "usual_ms", "why")}, **today.get(k, {})}
			for k, name in rules.SERVICES.items() if k in rows and k not in ("disk", "backup")],
		"computer": {**c, "disk_ok": "disk" not in rows or rows["disk"].status != "Stopped", "backup_ok": "backup" not in rows or rows["backup"].status != "Stopped",
			"backup_at": datetime.fromtimestamp(now.timestamp() - c["backup_hours"] * 3600) if c["backup_hours"] is not None else None, "waiting_jobs": _waiting()},
		"events": [{"name": rules.SERVICES.get(e.service_key, e.service_key), "status": e.status, "at": e.started_at, "why": e.why or "", "going_on": not e.ended_at,
			"minutes": max(1, round(((get_datetime(e.ended_at) if e.ended_at else now) - get_datetime(e.started_at)).total_seconds() / 60))} for e in events],
	}
