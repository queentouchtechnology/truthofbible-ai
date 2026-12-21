"""The Analytics page (admin): one call for the whole page, one for the live card,
one for a country's card and one for who did what lately. Periods, refresh times,
what the map can glow by and friendly names come from TOB Analytics Settings.

Numbers come from Google Analytics (social/ga4.py's own sign-in); "who did what"
comes from the app's activity log. The older get_analytics_report stays for app
versions that still use it.
"""

import json
import os
import re
from concurrent.futures import ThreadPoolExecutor

import frappe
import requests
from frappe import _
from frappe.utils import getdate, now_datetime, nowdate

from truth_of_bible.communication.auth import require_admin
from truth_of_bible.games.arcade.progress import _COUNTRY
from truth_of_bible.social import app_analytics as app_mod
from truth_of_bible.social import ga4
from truth_of_bible.social import insights_rules as R

SETTINGS = "TOB Analytics Settings"
# Things that happen by themselves, not something the person chose to do.
_PASSIVE = ("app_session_ended", "notification_received", "login_success", "verse_popup_shown")
# A person's country, worked out the same way as on the leaderboard.
PEOPLE = """`tabTOB User Activity Event` a left join `tabUser` u on u.name = a.user
		left join `tabTOB Game Profile` p on p.user = a.user left join `tabCountry` c on c.name = u.country"""


def settings():
	return frappe.get_cached_doc(SETTINGS)


def names():
	out = {}
	for n in settings().names:
		match = (n.match or "").strip().lower()
		key = match if n.kind == "Event" else "/" + match.strip("/")
		out[(n.kind, key)] = {"shown": n.shown_name, "icon": n.icon or "", "hidden": n.hidden}
	return out


def bibles():
	"""{'kanirv': 'Kannada'} from the website Bible's own list."""

	def read():
		path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "bible_web", "catalogue.json")
		with open(path, encoding="utf-8") as f:
			return {v["code"].lower(): v["language"] for v in json.load(f)["versions"]}

	return cached("tob_insights_bibles", 3600, read)


def periods():
	out = [int(p) for p in re.findall(r"\d+", settings().periods or "") if 1 <= int(p) <= R.MAX_DAYS]
	return out or [7, 28, 90]


def cached(key, seconds, make):
	got = frappe.cache().get_value(key)
	if got is None:
		got = make()
		frappe.cache().set_value(key, got, expires_in_sec=max(5, seconds))
	return got


def clean_kind(kind):
	return "web" if kind == "web" else "app"


def clean_code(code):
	code = (code or "").strip().upper()
	if not re.fullmatch(r"[A-Z]{2}", code):
		frappe.throw(_("Please pick a country."))
	return code


def the_period(days, start, end):
	try:
		return R.period(getdate(nowdate()), days or settings().default_days, start, end)
	except ValueError:
		frappe.throw(_("Please pick the dates again."))


def stamp():
	"""Changes when the settings change, so a new name shows at once."""
	return re.sub(r"\D", "", str(settings().modified or ""))


def access(kind):
	"""(token, property) or None when Google Analytics isn't connected."""
	prop = ga4._property_id() if kind == "web" else app_mod._property_id()
	token = ga4.get_access_token() if prop else None
	return (token, prop) if token else None


def _post(token, prop, method, body):
	r = requests.post(f"{ga4._BASE_URL}/properties/{prop}:{method}", json=body, headers={"Authorization": f"Bearer {token}"}, timeout=25)
	r.raise_for_status()
	return r.json()


def reports(acc, bodies):
	"""Every report, asked for in groups of five (Google's limit) at the same time."""
	groups = [bodies[i:i + 5] for i in range(0, len(bodies), 5)]
	try:
		with ThreadPoolExecutor(max_workers=4) as pool:
			answers = list(pool.map(lambda g: _post(*acc, "batchRunReports", {"requests": g})["reports"], groups))
	except (requests.RequestException, KeyError):
		frappe.log_error(title="Analytics: Google didn't answer")
		frappe.throw(_("Google Analytics didn't answer. Please try again in a minute."))
	return [R.rows(r) for a in answers for r in a]


def one(kind, rows):
	return R.measures(kind, rows[0][1] if rows else [])


def named(kind, rows, limit=None):
	"""Top pages or events with friendly names. The same name is counted once and hidden ones are left out."""
	keep, known, langs = {}, names(), bibles() if kind == "web" else {}
	for d, n in rows:
		if not n or n[0] <= 0:
			continue
		label, icon, hidden = R.page_name(d[0], known, langs) if kind == "web" else R.event_name(d[0], known)
		if not hidden:
			row = keep.setdefault(label, {"label": label, "icon": icon, "key": d[0], "value": 0})
			row["value"] += int(n[0])
	return sorted(keep.values(), key=lambda x: -x["value"])[:limit]


def top_body(kind, rng, limit, where=None):
	metric = "engagedSessions" if kind == "web" else "eventCount"
	return R.body(kind, rng, ["pagePath" if kind == "web" else "eventName"], [metric], where, limit, by=metric)


def countries(kind, rows):
	out = []
	for d, n in rows:
		code = d[0] if re.fullmatch(r"[A-Z]{2}", d[0] or "") else ""
		out.append({"code": code, "name": d[1] if code else _("Unknown"), **R.measures(kind, n)})
	return out


def _page(acc, kind, a, b, pa, pb):
	now, before, main = (a, b), (pa, pb), dict(R.METRICS[kind])[R.MAIN[kind]]
	part, count = ("sessionDefaultChannelGroup", "engagedSessions") if kind == "web" else ("appVersion", "activeUsers")
	r = reports(acc, [
		R.body(kind, now),
		R.body(kind, before),
		R.body(kind, now, ["countryId", "country"], limit=300, by=main),
		R.body(kind, now, ["date"], [main], limit=400, asc="date"),
		R.body(kind, before, ["date"], [main], limit=400, asc="date"),
		R.body(kind, now, ["dayOfWeek", "hour"], [count], limit=200),
		R.body(kind, now, [part], [count], limit=50, by=count),
		R.body(kind, now, ["deviceCategory"], [count], limit=10, by=count),
		top_body(kind, now, 200),
	])
	total, was = one(kind, r[0]), one(kind, r[1])
	return {
		"configured": True, "kind": kind, "start": str(a), "end": str(b), "days": (b - a).days + 1,
		"main": R.MAIN[kind], "labels": R.LABELS[kind],
		"total": total, "change": R.change(total[R.MAIN[kind]], was[R.MAIN[kind]]),
		"countries": countries(kind, r[2]),
		"trend": R.daily(r[3], a, b), "trend_before": R.daily(r[4], pa, pb),
		"heat": R.heat(r[5], a, b),
		"parts_title": _("Where people come from") if kind == "web" else _("App versions"),
		"parts": R.parts(r[6]), "devices": R.parts(r[7]),
		"top_title": _("Top pages") if kind == "web" else _("What people do"),
		"top": named(kind, r[8], 50),
	}


@frappe.whitelist(methods=["GET"])
def get_page(kind="app", days=None, start=None, end=None):
	"""Everything on the Analytics page except the live card."""
	require_admin()
	s, kind = settings(), clean_kind(kind)
	a, b, pa, pb = the_period(days, start, end)
	acc = access(kind)
	out = {"configured": False, "kind": kind, "labels": R.LABELS[kind]}
	if acc:
		out = cached(f"tob_insights_page_{kind}_{a}_{b}_{stamp()}", int(s.keep_minutes or 10) * 60, lambda: _page(acc, kind, a, b, pa, pb))
	glow = [g.strip() for g in ((s.web_glow if kind == "web" else s.app_glow) or "").split(",")]
	return {**out, "config": {
		"periods": periods(),
		"default_days": int(s.default_days or 28),
		"live_seconds": max(15, int(s.live_seconds or 30)),
		"glow": [g for g in glow if g in R.LABELS[kind]] or list(R.LABELS[kind]),
	}}


def _live(kind):
	acc = access("web" if kind == "web" else "app")
	if not acc:
		return {}

	def ask(q):
		body = R.body("web" if kind == "web" else "app", None, q[0], ["activeUsers"], limit=q[1])
		if kind == "all":
			body.pop("dimensionFilter")
		return R.rows(_post(*acc, "runRealtimeReport", body))

	try:
		with ThreadPoolExecutor(max_workers=3) as pool:
			total, where, mins = pool.map(ask, [((), 1), (("countryId", "country"), 250), (("minutesAgo",), 60)])
	except requests.RequestException:
		return {}
	per = {int(d[0]): int(n[0]) for d, n in mins if d and d[0].isdigit()}
	return {
		"now": int(total[0][1][0]) if total else 0,
		"minutes": [per.get(29 - i, 0) for i in range(30)],
		"countries": [{"code": d[0], "name": d[1], "now": int(n[0])} for d, n in where if re.fullmatch(r"[A-Z]{2}", d[0] or "")],
	}


@frappe.whitelist(methods=["GET"])
def get_live(kind="all"):
	"""People here in the last 30 minutes. kind: app, web or all. Empty when Google
	doesn't answer: never a made-up 0."""
	require_admin()
	kind = kind if kind in ("app", "web") else "all"
	return cached(f"tob_insights_live_{kind}", min(int(settings().live_seconds or 30), 60), lambda: _live(kind))


@frappe.whitelist(methods=["GET"])
def get_country(code, kind="app", days=None, start=None, end=None):
	"""The country card: its own numbers, change, and most used pages or actions."""
	require_admin()
	kind, code = clean_kind(kind), clean_code(code)
	a, b, pa, pb = the_period(days, start, end)
	acc = access(kind)
	if not acc:
		return {"configured": False}

	def make():
		where = ("countryId", code)
		r = reports(acc, [R.body(kind, (a, b), where=where), R.body(kind, (pa, pb), where=where), top_body(kind, (a, b), 40, where)])
		total, was = one(kind, r[0]), one(kind, r[1])
		return {"configured": True, "code": code, "total": total, "change": R.change(total[R.MAIN[kind]], was[R.MAIN[kind]]), "top": named(kind, r[2], 5)}

	return cached(f"tob_insights_country_{kind}_{code}_{a}_{b}_{stamp()}", int(settings().keep_minutes or 10) * 60, make)


@frappe.whitelist(methods=["GET"])
def get_recent_people(limit=5, country=None):
	"""The last few people to do something in the app, each once, newest first; from one country if given."""
	require_admin()
	limit, known = max(1, min(int(limit), 50)), names()
	where, values = "", [_PASSIVE, now_datetime()]
	if country:
		where = f" and {_COUNTRY} = %s"
		values.append(clean_code(country))
	seen, out = set(), []
	for r in frappe.db.sql(
		f"""select a.user, a.event, a.event_time, a.data, u.full_name, u.user_image from {PEOPLE}
		where a.event not in %s and a.event_time <= %s{where} order by a.event_time desc limit {limit * 60}""",
		values, as_dict=True,
	):
		if r.user in seen:
			continue
		seen.add(r.user)
		try:
			data = json.loads(r.data) if r.data else {}
		except ValueError:
			data = {}
		seconds = max(0, int((now_datetime() - r.event_time).total_seconds()))
		out.append({"user": r.user, "full_name": r.full_name, "user_image": r.user_image, "event": r.event,
					"label": R.event_name(r.event, known)[0], "data": data, "seconds_ago": seconds})
		if len(out) == limit:
			break
	return {"people": out}
