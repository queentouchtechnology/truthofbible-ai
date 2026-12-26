"""App Health: crashes and freezes from Play Console (Google Play Developer Reporting), asked once a day. These also
come from phones where our own app never got far enough to report. Google shares totals only, and hides small ones.

Uses the site's own Google service account; it must be invited in Play Console with "View app information"."""

import json
from datetime import date, timedelta

import frappe
import requests
from frappe.utils import cint, flt, now_datetime

from truth_of_bible import errors
from truth_of_bible.health import rules
from truth_of_bible.health.api import PHONE, SETTINGS

BASE = "https://playdeveloperreporting.googleapis.com/v1beta1"
SCOPE = "https://www.googleapis.com/auth/playdeveloperreporting"
SETS = {"crash": ("crashRateMetricSet", "userPerceivedCrashRate"), "freeze": ("anrRateMetricSet", "userPerceivedAnrRate")}
ZONE = {"id": "America/Los_Angeles"}  # the only one Google has for whole days


class PlayError(Exception):
	def __init__(self, step: str, text: str):
		super().__init__(text)
		self.step = step


def _account() -> dict:
	conf = frappe.get_site_config()
	return conf.get("play_service_account") or conf.get("ga4_service_account") or {}


def _app() -> str:
	return "apps/" + (frappe.get_site_config().get("play_package") or "in.bizzui.truthofbible")


def _token() -> str:
	from google.auth.transport.requests import Request
	from google.oauth2 import service_account

	if not _account():
		raise PlayError("account", "No Google service account is set up")
	c = service_account.Credentials.from_service_account_info(_account(), scopes=[SCOPE])
	try:
		c.refresh(Request())
	except Exception as e:
		raise PlayError("other", "Google didn't accept our key") from e
	return c.token


def _call(token: str, path: str, body: dict | None = None, params: dict | None = None) -> dict:
	try:
		r = requests.request("POST" if body is not None else "GET", f"{BASE}/{path}", headers={"Authorization": f"Bearer {token}"}, json=body, params=params, timeout=30)
	except requests.RequestException as e:
		raise PlayError("other", "Google couldn't be reached") from e
	if r.status_code != 200:
		raise PlayError(rules.play_step(r.status_code, r.text), f"HTTP {r.status_code}: {rules.scrub(r.text, 400)}")
	return r.json() or {}


def _versions() -> dict:
	"""{build: version}, as phones have reported them."""
	return {str(b): v for b, v in frappe.db.sql(f"select distinct build, app_version from `tab{PHONE}` where platform = 'android' and ifnull(build, '') != ''") if v}


def fetch() -> dict:
	token, app, versions, out = _token(), _app(), _versions(), {}
	day = None
	for key, (name, metric) in SETS.items():
		about = _call(token, f"{app}/{name}")
		fresh = next((f["latestEndTime"] for f in (about.get("freshnessInfo") or {}).get("freshnesses") or [] if f.get("aggregationPeriod") == "DAILY"), None)
		if not fresh:
			continue  # Google has no numbers for this app yet
		end = date(fresh["year"], fresh["month"], fresh["day"])
		day = max(day or end, end)
		as_day = lambda d: {"year": d.year, "month": d.month, "day": d.day, "timeZone": ZONE}  # noqa: E731
		spec = {"aggregationPeriod": "DAILY", "startTime": as_day(end - timedelta(days=7)), "endTime": as_day(end)}
		for part in ("", "versionCode", "deviceModel"):
			rows = _call(token, f"{app}/{name}:query", {"timelineSpec": spec, "metrics": [f"{metric}7dUserWeighted", f"{metric}28dUserWeighted"], "dimensions": [part] if part else [], "pageSize": 5000}).get("rows")
			for days in (7, 28):
				found = rules.play_newest(rows, f"{metric}{days}dUserWeighted", part)
				if part:
					out[f"{key}_{days}_{part}"] = found
				else:
					out[f"{key}_{days}"] = found.get("")
	today = date.today()
	for days in (7, 28):
		first = today - timedelta(days=days)
		params = {"pageSize": 50, "orderBy": "distinctUsers desc", "interval.startTime.year": first.year, "interval.startTime.month": first.month, "interval.startTime.day": first.day,
			"interval.endTime.year": today.year, "interval.endTime.month": today.month, "interval.endTime.day": today.day}
		issues = _call(token, f"{app}/errorIssues:search", params=params).get("errorIssues") or []
		out[f"issues_{days}"] = [rules.play_issue(i, versions) for i in issues if i.get("type") in ("CRASH", "APPLICATION_NOT_RESPONDING")][:30]
	out["versions"], out["day"] = versions, str(day or "")
	return out


def refresh() -> None:
	"""Once a day, and when an admin asks. The last good answer stays when Google can't be asked."""
	values = {"play_checked_at": now_datetime(), "play_problem": ""}
	try:
		values["play_data"] = json.dumps(fetch())
	except PlayError as e:
		values["play_problem"] = f"{e.step}|{e}"
	except Exception:
		errors.log_error(title="App Health: Play Console failed", message=frappe.get_traceback())
		values["play_problem"] = "other|Something went wrong on our side"
	frappe.db.set_single_value(SETTINGS, values, update_modified=False)
	frappe.db.commit()


def stored(s=None) -> dict:
	try:
		return json.loads((s or frappe.get_cached_doc(SETTINGS)).play_data or "{}")
	except ValueError:
		return {}


def summary() -> dict:
	s, d = frappe.get_cached_doc(SETTINGS), stored()
	return {"connected": bool(d), "crash": d.get("crash_28"), "freeze": d.get("freeze_28"), "problems": len(d.get("issues_28") or []),
		"bad": bool((d.get("crash_28") or 0) >= flt(s.play_crash_limit) or (d.get("freeze_28") or 0) >= flt(s.play_freeze_limit)) if d else False}


def page(days: int) -> dict:
	s = frappe.get_single(SETTINGS)
	d = stored(s)
	step = (s.play_problem or "").split("|", 1)[0]
	crash_v, freeze_v = d.get(f"crash_{days}_versionCode") or {}, d.get(f"freeze_{days}_versionCode") or {}
	crash_m, freeze_m = d.get(f"crash_{days}_deviceModel") or {}, d.get(f"freeze_{days}_deviceModel") or {}
	names = d.get("versions") or {}
	models = [{"model": m, "crash": crash_m.get(m), "freeze": freeze_m.get(m)} for m in {*crash_m, *freeze_m} if (crash_m.get(m) or 0) + (freeze_m.get(m) or 0) > 0]
	return {
		"connected": bool(d), "step": step if step else "" if d else "ask", "account": _account().get("client_email") or "", "project": _account().get("project_id") or "",
		"checked_at": s.play_checked_at, "day": d.get("day") or None, "crash": d.get(f"crash_{days}"), "freeze": d.get(f"freeze_{days}"),
		"crash_limit": flt(s.play_crash_limit), "freeze_limit": flt(s.play_freeze_limit), "issues": d.get(f"issues_{days}") or [],
		"versions": [{"build": b, "version": names.get(b, ""), "crash": crash_v.get(b), "freeze": freeze_v.get(b)} for b in sorted({*crash_v, *freeze_v}, key=cint, reverse=True)[:6]],
		"models": sorted(models, key=lambda m: -((m["crash"] or 0) + (m["freeze"] or 0)))[:8],
	}
