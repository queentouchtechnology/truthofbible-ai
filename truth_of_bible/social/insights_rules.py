"""Plain rules for the Analytics page (no Frappe, no network): periods, Google
Analytics request bodies, reading its answers, and friendly names for page
addresses and events. Tested in tests/test_insights_rules.py.
"""

import re
from datetime import date, timedelta

MAX_DAYS = 365

# measure key -> Google Analytics metric. "real" leaves out visits that ended in seconds.
_COMMON = [("people", "activeUsers"), ("real", "engagedSessions"), ("fresh", "newUsers"), ("time", "userEngagementDuration"), ("stay", "engagementRate"), ("visits", "sessions")]
METRICS = {
	"app": [*_COMMON, ("views", "eventCount")],
	"web": [*_COMMON, ("views", "screenPageViews")],
}
MAIN = {"app": "people", "web": "real"}
LABELS = {
	"app": {"people": "Active people", "real": "Engaged visits", "fresh": "New people", "views": "Events", "time": "Time spent", "now": "Here now"},
	"web": {"real": "Real visits", "people": "All visitors", "fresh": "New people", "views": "Page views", "time": "Time spent", "now": "Here now"},
}


def period(today: date, days=None, start=None, end=None):
	"""(first day, last day, first day before, last day before). Your own dates win over a
	number of days; they are put in order, never go past today and never cover more than a year."""
	if start and end:
		a, b = date.fromisoformat(str(start)[:10]), date.fromisoformat(str(end)[:10])
		a, b = min(a, b), max(a, b)
		b = min(b, today)
		a = max(min(a, b), b - timedelta(days=MAX_DAYS - 1))
	else:
		n = max(1, min(int(days or 28), MAX_DAYS))
		a, b = today - timedelta(days=n - 1), today
	n = (b - a).days + 1
	return a, b, a - timedelta(days=n), a - timedelta(days=1)


def change(now, before):
	"""Percent up or down, or None when there is nothing to compare with."""
	return None if not before else round((now - before) * 100 / before)


def body(kind, rng, dims=(), metrics=None, where=None, limit=None, by=None, asc=None):
	"""One Google Analytics request for the app or the website, optionally for one value of a dimension."""
	flt = {"filter": {"fieldName": "platform", "stringFilter": {"value": "web"}}} if kind == "web" else {
		"filter": {"fieldName": "platform", "inListFilter": {"values": ["android", "ios"]}}}
	if where:
		flt = {"andGroup": {"expressions": [flt, {"filter": {"fieldName": where[0], "stringFilter": {"value": where[1]}}}]}}
	out = {
		"dimensions": [{"name": d} for d in dims],
		"metrics": [{"name": m} for m in (metrics or [m for _, m in METRICS[kind]])],
		"dimensionFilter": flt,
	}
	if rng:
		out["dateRanges"] = [{"startDate": str(rng[0]), "endDate": str(rng[1])}]
	if limit:
		out["limit"] = limit
	if by:
		out["orderBys"] = [{"metric": {"metricName": by}, "desc": True}]
	if asc:
		out["orderBys"] = [{"dimension": {"dimensionName": asc}}]
	return out


def rows(report):
	"""[([dimension, ...], [number, ...]), ...]"""
	out = []
	for r in (report or {}).get("rows") or []:
		nums = []
		for m in r.get("metricValues") or []:
			try:
				nums.append(float(m.get("value") or 0))
			except (TypeError, ValueError):
				nums.append(0.0)
		out.append(([d.get("value") or "" for d in r.get("dimensionValues") or []], nums))
	return out


def measures(kind, nums):
	"""A METRICS row as {people, real, fresh, views, time (minutes), stay (percent)}."""
	d = dict(zip([k for k, _ in METRICS[kind]], nums))
	out = {k: int(d.get(k) or 0) for k in ("people", "real", "fresh", "views")}
	# Time on screen per visit: Google's own session length also counts an app left in the background.
	out["time"] = round((d.get("time") or 0) / max(1, d.get("visits") or 0) / 60, 1)
	out["stay"] = min(100, round((d.get("stay") or 0) * 100))
	return out


def daily(trend_rows, first: date, last: date):
	"""Every day of the period, with 0 for the quiet ones Google leaves out."""
	got = {d[0]: int(n[0]) for d, n in trend_rows if d and n}
	days = [first + timedelta(days=i) for i in range((last - first).days + 1)]
	return [{"date": str(d), "value": got.get(d.strftime("%Y%m%d"), 0)} for d in days]


def heat(heat_rows, first: date, last: date):
	"""7 rows (Monday first) of 12 two-hour parts, averaged over the weeks in the period."""
	grid = [[0.0] * 12 for _ in range(7)]
	for d, n in heat_rows:
		try:
			day, hour = (int(d[0]) + 6) % 7, int(d[1])
		except (ValueError, IndexError):
			continue
		if 0 <= hour < 24 and n:
			grid[day][hour // 2] += n[0]
	count = [0] * 7
	for i in range((last - first).days + 1):
		count[(first + timedelta(days=i)).weekday()] += 1
	return [[round(v / max(1, count[i]), 1) for v in line] for i, line in enumerate(grid)]


def parts(part_rows, keep=4):
	"""The biggest few and one "Other", with whole percents."""
	clean = [((d[0] if d[0] not in ("", "(not set)") else "Unknown"), int(n[0])) for d, n in part_rows if n and n[0] > 0]
	total = sum(v for _, v in clean)
	if not total:
		return []
	clean.sort(key=lambda x: -x[1])
	if len(clean) > keep:
		clean = [*clean[:keep - 1], ("Other", sum(v for _, v in clean[keep - 1:]))]
	return [{"label": k, "value": v, "percent": round(v * 100 / total)} for k, v in clean]


def words(key: str) -> str:
	t = re.sub(r"[-_]+", " ", key).strip()
	return t[:1].upper() + t[1:]


def event_name(key, names):
	"""(name, icon, hidden) from the names kept in Frappe, else the event's own words."""
	n = names.get(("Event", key.lower()))
	return (n["shown"] or words(key), n["icon"], bool(n["hidden"])) if n else (words(key), "", False)


def page_name(path, names, bibles):
	"""(name, icon, hidden). bibles: {'kanirv': 'Kannada'}. '/bible/kanirv/acts/7/' is 'Acts 7 · Kannada Bible'."""
	clean = "/" + (path or "").split("?")[0].strip("/").lower()
	n = names.get(("Page", clean))
	if n:
		return n["shown"] or words(clean.strip("/")), n["icon"], bool(n["hidden"])
	bits = [b for b in clean.split("/") if b]
	if not bits:
		return "Home page", "home", False
	if bits[0] == "bible" and len(bits) > 1 and bits[1] in bibles:
		name = f"{bibles[bits[1]]} Bible"
		if len(bits) > 2:
			book = words(bits[2]).title().replace(" Of ", " of ")
			name = f"{' '.join([book, *bits[3:4]])} · {name}"
		return name, "book", False
	return words(bits[-1]), "book" if bits[0] == "bible" else "page", False


def safe_cell(v):
	"""Page addresses and names come from outside: never let one act as a spreadsheet formula."""
	return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") else v
