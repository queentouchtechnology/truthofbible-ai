"""App Health for admins: is the app working on every phone, what goes wrong, how fast it is, who is on which
version, and the update reminder. Phones and problems come from health.api; members whose app is too old to
report are found through their push registration (User FCM Token), so no version is missing."""

import json
import re

import frappe
from frappe import _
from frappe.utils import add_days, cint, escape_html, flt, now_datetime

from truth_of_bible.communication.auth import require_admin
from truth_of_bible.health import rules
from truth_of_bible.health.api import PHONE, PROBLEM, REMINDER, REPORT, SETTINGS

PLATFORMS = {"android": "Android", "ios": "iPhone", "web": "Web"}
UPDATE, ABOUT = "App update", "App problem"  # how these campaigns are named, to find who was already told
MAX_ROWS = 20000
MAX_SEND = 500
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_FIELDS = ["name", "user", "platform", "status", "model", "os_version", "app_version", "build", "last_seen", "features"]


def _platform(value) -> str:
	return value if value in PLATFORMS else "android"


def _since(days):
	return add_days(now_datetime(), -max(1, min(cint(days) or 7, 90)))


def _json(value, default):
	try:
		out = json.loads(value or "")
	except (TypeError, ValueError):
		return default
	return out if isinstance(out, type(default)) else default


def _names(users) -> dict:
	users = list({u for u in users if u})
	if not users:
		return {}
	return dict(frappe.get_all("User", filters={"name": ["in", users]}, fields=["name", "full_name"], as_list=True))


def _phone_rows(rows: list) -> list:
	names = _names(r.user for r in rows)
	out = []
	for r in rows:
		failing = [f.get("name") for f in _json(r.features, {}).values() if rules.feature_state(f) == "Failing"]
		out.append({
			"id": r.name, "user": r.user or "", "name": names.get(r.user) or r.user or _("Guest"), "model": r.model or _("Unknown phone"),
			"os": r.os_version or "", "version": r.app_version or "", "build": r.build or "", "status": r.status, "failing": failing,
			"last_seen": r.last_seen,
		})
	return out


def _problem_rows(platform: str, since, limit: int, start: int = 0, everything: bool = False) -> list:
	return frappe.db.sql(
		f"""select p.name as id, p.title, p.kind, p.status, p.error, p.fixed_in, p.last_seen, p.last_version,
			count(distinct pp.phone) as phones
		from `tabTOB App Problem` p
		join `tabTOB App Problem Phone` pp on pp.parent = p.name
		join `tabTOB App Phone` ph on ph.name = pp.phone
		where ph.platform = %(platform)s and pp.last_seen >= %(since)s {"" if everything else "and p.status != 'Ignored'"}
		group by p.name
		order by field(p.status, 'Open', 'Fixed', 'Ignored'), field(p.kind, "Can't open", 'Feature problem'), phones desc, p.last_seen desc
		limit %(limit)s offset %(start)s""",
		{"platform": platform, "since": since, "limit": limit, "start": start}, as_dict=True)


def _installs(platform: str, since) -> list:
	"""Every app in use: phones that report, and older apps known only by their push registration."""
	rows = frappe.get_all(PHONE, filters={"platform": platform, "last_seen": [">=", since]},
		fields=_PHONE_FIELDS, order_by="last_seen desc", limit=MAX_ROWS)
	reporting = {r.user for r in rows if r.user}
	meta = frappe.get_meta("User FCM Token")
	if meta.has_field("app_version") and meta.has_field("last_seen"):
		for t in frappe.get_all("User FCM Token", filters={"device": platform, "last_seen": [">=", since]},
				fields=["user", "app_version", "last_seen"], order_by="last_seen desc", limit=MAX_ROWS):
			if t.user and t.user not in reporting:
				rows.append(frappe._dict(name="", user=t.user, platform=platform, status="", model="", os_version="",
					app_version=t.app_version or "", build="", last_seen=t.last_seen, features=""))
	return rows


def _versions(installs: list) -> list:
	found = {}
	for r in installs:
		v = found.setdefault(r.app_version or "", {"version": r.app_version or "", "builds": set(), "phones": 0, "cant_open": 0, "reporting": 0})
		v["phones"] += 1
		if r.build:
			v["builds"].add(r.build)
		if r.name:
			v["reporting"] += 1
			v["cant_open"] += r.status == rules.CANT_OPEN
	out = sorted(found.values(), key=lambda v: rules.version_key(v["version"]), reverse=True)
	return [{**v, "builds": sorted(v["builds"], key=cint, reverse=True)[:3]} for v in out]


def _starts(platform: str, since, until=None) -> list:
	filters = [["platform", "=", platform], ["happened_at", ">=", since], ["start_ok", "=", 1], ["start_ms", ">", 0]]
	if until:
		filters.append(["happened_at", "<", until])
	return frappe.get_all(REPORT, filters=filters, fields=["phone", "model", "app_version", "start_ms", "server_ms"],
		order_by="happened_at desc", limit=MAX_ROWS)


@frappe.whitelist(methods=["GET"])
def overview(platform="android", days=7) -> dict:
	require_admin()
	platform, since = _platform(platform), _since(days)
	installs = _installs(platform, since)
	mine = [r for r in installs if r.name]
	count = lambda status: sum(1 for r in mine if r.status == status)  # noqa: E731
	bad = [r for r in mine if r.status != rules.WORKING]
	bad.sort(key=lambda r: r.status != rules.CANT_OPEN)  # stays newest first within each
	starts = _starts(platform, since)
	slow_ms = flt(frappe.db.get_single_value(SETTINGS, "slow_start") or 4) * 1000
	from truth_of_bible.health import play as p, server as sv

	return {
		"server": sv.summary(), "play": p.summary() if platform == "android" else None,
		"cant_open": count(rules.CANT_OPEN), "feature": count(rules.FEATURE), "working": count(rules.WORKING),
		"phones": len(mine), "not_reporting": len(installs) - len(mine),
		"problems": _problem_rows(platform, since, 5), "versions": _versions(installs),
		"phones_bad": _phone_rows(bad[:5]),
		"start_ms": rules.middle(s.start_ms for s in starts),
		"slow_models": sum(1 for m in _models(starts, {}) if m["ms"] >= slow_ms),
	}


@frappe.whitelist(methods=["GET"])
def problems(platform="android", days=30, start=0) -> dict:
	require_admin()
	rows = _problem_rows(_platform(platform), _since(days), 31, max(0, cint(start)), everything=True)
	return {"rows": rows[:30], "more": len(rows) > 30}


def _top(values, total: int) -> str:
	"""'Samsung 2, Redmi 1'"""
	found = {}
	for v in values:
		found[v or _("Unknown")] = found.get(v or _("Unknown"), 0) + 1
	best = sorted(found.items(), key=lambda x: -x[1])
	if len(best) == 1:
		return f"{best[0][0]}, " + _("all {0}").format(total) if total > 1 else best[0][0]
	return ", ".join(f"{k} {n}" for k, n in best[:4])


@frappe.whitelist(methods=["GET"])
def problem(name: str) -> dict:
	require_admin()
	doc = frappe.get_doc(PROBLEM, name)
	times = {p.phone: p for p in doc.phones}
	rows = frappe.get_all(PHONE, filters={"name": ["in", list(times)]}, fields=[*_PHONE_FIELDS, "brand", "previous_version"], limit=MAX_ROWS) if times else []
	rows.sort(key=lambda r: str(times[r.name].last_seen or ""), reverse=True)
	n = len(rows)
	phones = _phone_rows(rows[:100])
	for p in phones:
		p["times"], p["last_seen"] = times[p["id"]].times, times[p["id"]].last_seen
	return {
		"id": doc.name, "title": doc.title, "kind": doc.kind, "status": doc.status, "fixed_in": doc.fixed_in or "", "error": doc.error or "",
		"stack": doc.stack or "", "stopped_at": rules.STEP_NAMES.get(doc.stopped_at, doc.stopped_at or ""), "times": doc.times,
		"first_seen": doc.first_seen, "last_seen": doc.last_seen, "phone_count": n, "phones": phones,
		"members": len({r.user for r in rows if r.user}),
		"share": [{"label": label, "value": value} for label, value in (
			(_("App version"), _top((times[r.name].app_version for r in rows), n)),
			(_("Updated from"), _top((r.previous_version for r in rows if r.previous_version), n)),
			(_("Phone makes"), _top(((r.brand or "").title() for r in rows), n)),
			(_("System"), _top((r.os_version for r in rows), n)),
		) if value] if n else [],
	}


@frappe.whitelist(methods=["POST"])
def set_problem(name: str, status: str, fixed_in: str = "") -> dict:
	require_admin()
	if status not in ("Open", "Fixed", "Ignored"):
		frappe.throw(_("Choose Open, Fixed or Ignored."))
	fixed_in = (fixed_in or "").strip()[:20]
	if status == "Fixed" and not rules.version_key(fixed_in):
		frappe.throw(_("Write the version that has the fix, such as 1.4.3."))
	doc = frappe.get_doc(PROBLEM, name)
	doc.status, doc.fixed_in = status, fixed_in if status == "Fixed" else ""
	doc.save(ignore_permissions=True)
	return {"status": doc.status, "fixed_in": doc.fixed_in}


@frappe.whitelist(methods=["GET"])
def phones(platform="", days=30, search="", problems_only=0, user="", start=0) -> dict:
	"""Phones newest first. With `user`: every phone of that member."""
	require_admin()
	values = {"start": max(0, cint(start)), "since": _since(days)}
	where = ["1=1"]
	if user:
		where, values["user"] = ["p.user = %(user)s"], user
	else:
		where = ["p.platform = %(platform)s", "p.last_seen >= %(since)s"]
		values["platform"] = _platform(platform)
	if cint(problems_only):
		where.append("p.status != 'Working'")
	if (search or "").strip():
		values["q"] = "%" + search.strip()[:60].replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_") + "%"
		where.append("(u.full_name like %(q)s or p.user like %(q)s or p.model like %(q)s or p.app_version like %(q)s or p.os_version like %(q)s)")
	rows = frappe.db.sql(
		f"""select {', '.join('p.' + f for f in _PHONE_FIELDS)} from `tabTOB App Phone` p left join `tabUser` u on u.name = p.user
		where {' and '.join(where)} order by field(p.status, "Can't open", 'Feature problem', 'Working'), p.last_seen desc
		limit 41 offset %(start)s""", values, as_dict=True)
	return {"rows": _phone_rows(rows[:40]), "more": len(rows) > 40}


@frappe.whitelist(methods=["GET"])
def phone(name: str) -> dict:
	require_admin()
	d = frappe.get_doc(PHONE, name)
	usual = rules.middle(s.start_ms for s in _starts(d.platform, _since(30)))
	reports = frappe.get_all(REPORT, filters={"phone": name}, order_by="happened_at desc", limit=30,
		fields=["kind", "happened_at", "start_ok", "stopped_at", "seconds", "area", "message", "ticket", "app_version", "problem"])
	happened = []
	for r in reports:
		if r.kind == "start":
			happened.append({"kind": "bad", "title": _("App did not open"), "text": rules.STEP_NAMES.get(r.stopped_at, r.stopped_at or ""), "at": r.happened_at, "problem": r.problem})
		elif r.kind == "member":
			happened.append({"kind": "message", "title": _("Reported a problem: {0}").format(r.area), "text": r.message or "", "at": r.happened_at, "problem": ""})
		else:
			minutes = cint(r.seconds) // 60
			happened.append({"kind": "warn" if r.problem else "ok", "title": _("Used the app for {0} min").format(minutes) if minutes else _("Used the app for a moment"),
				"text": _("Something went wrong") if r.problem else "", "at": r.happened_at, "problem": r.problem})
	if d.updated_at:
		happened.append({"kind": "update", "title": _("App updated to {0}").format(d.app_version), "text": _("From {0}").format(d.previous_version or "?"), "at": d.updated_at, "problem": ""})
		happened.sort(key=lambda h: str(h["at"]), reverse=True)
	features = [{
		"name": f.get("name") or k, "state": rules.feature_state(f), "ok_at": f.get("ok_at") or None, "failed_at": f.get("failed_at") or None,
		"ok": cint(f.get("last_ok")), "failed": cint(f.get("last_failed")), "why": f.get("why") or "",
	} for k, f in _json(d.features, {}).items() if isinstance(f, dict)]
	features.sort(key=lambda f: ({"Failing": 0, "Sometimes": 1}.get(f["state"], 2), f["name"]))
	push = None
	if d.user and frappe.get_meta("User FCM Token").has_field("notifications"):
		push = frappe.db.get_value("User FCM Token", {"user": d.user, "device": d.platform}, "notifications", order_by="last_seen desc") or None
	return {
		**_phone_rows([d])[0], "platform": d.platform, "first_seen": d.first_seen, "updated_at": d.updated_at, "previous_version": d.previous_version or "",
		"ram_mb": d.ram_mb, "ram_free_mb": d.ram_free_mb, "disk_mb": d.disk_mb, "disk_free_mb": d.disk_free_mb, "language": d.language or "",
		"text_size": d.text_size or "", "network": d.network or "", "notifications": push, "failed_starts": d.failed_starts,
		"steps": rules.start_steps(_json(d.start_steps, []), d.stopped_at or "", bool(d.start_ok)),
		"start_ms": d.start_ms, "usual_ms": usual, "slowest_screen": d.slowest_screen or "", "slowest_ms": d.slowest_ms, "server_ms": d.server_ms,
		"features": features, "happened": happened[:30],
	}


@frappe.whitelist(methods=["POST"])
def ask_report(name: str) -> dict:
	"""Asks the member, by app notification, to tell what is wrong. It opens Help Desk, where Report a problem is."""
	require_admin()
	from truth_of_bible.notifications import delivery

	user = frappe.db.get_value(PHONE, name, "user")
	if not user:
		frappe.throw(_("This phone has no signed-in member to ask."))
	if not _reach([user], everyone=True)[user]["push"]:
		frappe.throw(_("This member can't get app notifications."))
	ok = delivery.send_push(user=user, title=_("Is the app working well for you?"),
		body=_("Please tell us what is not working. Tap here, then Report a problem."), route="/issueList", notif_type="APP_HEALTH")
	return {"sent": bool(ok)}


# --- speed ---


def _models(starts: list, ram: dict) -> list:
	found = {}
	for s in starts:
		if s.model:
			m = found.setdefault(s.model, {"phones": set(), "ms": [], "ram": None})
			m["phones"].add(s.phone)
			m["ms"].append(s.start_ms)
			m["ram"] = m["ram"] or ram.get(s.phone, (None,))[0]
	out = [{"model": k, "ms": rules.middle(m["ms"]), "phones": len(m["phones"]), "ram_mb": m["ram"]} for k, m in found.items()]
	return sorted(out, key=lambda m: -m["ms"])


@frappe.whitelist(methods=["GET"])
def speed(platform="android", days=7, version="") -> dict:
	require_admin()
	platform, since = _platform(platform), _since(days)
	everything = _starts(platform, since)
	versions = sorted({s.app_version for s in everything if s.app_version}, key=rules.version_key, reverse=True)
	starts = [s for s in everything if s.app_version == version] if version else everything
	ram = {p.name: (p.ram_mb, p.ram_free_mb) for p in frappe.get_all(PHONE, filters={"platform": platform, "last_seen": [">=", since]},
		fields=["name", "ram_mb", "ram_free_mb"], limit=MAX_ROWS)}
	usual_server = rules.middle(s.server_ms for s in everything if s.server_ms)
	slow_ms = flt(frappe.db.get_single_value(SETTINGS, "slow_start") or 4) * 1000
	why = {}
	for s in starts:
		if s.start_ms >= slow_ms:
			reason = rules.slow_reason(*ram.get(s.phone, (None, None)), s.server_ms, usual_server)
			why[reason] = why.get(reason, 0) + 1
	filters = {"platform": platform, "happened_at": [">=", since], "kind": "use"}
	if version:
		filters["app_version"] = version
	screens = {}
	for text in frappe.get_all(REPORT, filters=filters, pluck="screens", order_by="happened_at desc", limit=3000):
		for s in _json(text, []):
			if isinstance(s, dict) and s.get("name"):
				screens.setdefault(s["name"], []).append(cint(s.get("ms")))
	per_version = {}
	for s in everything:
		per_version.setdefault(s.app_version or "?", []).append(s.start_ms)
	total = sum(why.values())
	return {
		"starts": len(starts), "usual_ms": rules.middle(s.start_ms for s in starts), "slowest_ms": rules.middle((s.start_ms for s in starts), 0.9),
		"slow_ms": slow_ms, "server_ms": rules.middle(s.server_ms for s in starts if s.server_ms), "versions": versions[:8],
		"by_version": [{"version": v, "ms": rules.middle(per_version[v])} for v in versions[:8]],
		"models": _models(starts, ram)[:200],
		"screens": sorted(({"name": k, "ms": rules.middle(v), "times": len(v)} for k, v in screens.items()), key=lambda s: -s["ms"])[:60],
		"why": [{"label": k, "percent": round(n * 100 / total)} for k, n in sorted(why.items(), key=lambda x: -x[1])],
	}


# --- who is on a version, and telling them ---


def _reach(users: list, everyone: bool = False) -> dict:
	"""Which of these members can get an app notification or an email (their own choice comes first). The
	Communication Center never writes to admin accounts, so they can't get one unless `everyone`."""
	users = list({u for u in users if u})
	if not users:
		return {}
	prefs = {p.user: p for p in frappe.get_all("TOB Notification Preference", filters={"user": ["in", users]},
		fields=["user", "communication_center_push_opt_out as push", "communication_center_email_opt_out as email"], limit=0)}
	tokens = set(frappe.get_all("User FCM Token", filters={"user": ["in", users]}, pluck="user", limit=0))
	out = {}
	who = {"name": ["in", users], "enabled": 1, **({} if everyone else {"user_type": "Website User"})}
	for u in frappe.get_all("User", filters=who, fields=["name", "email"], limit=0):
		p = prefs.get(u.name) or {}
		out[u.name] = {"push": u.name in tokens and not p.get("push"), "email": bool(_EMAIL.match(u.email or "")) and not p.get("email"),
			"has_email": bool(_EMAIL.match(u.email or ""))}
	return {u: out.get(u, {"push": False, "email": False, "has_email": False}) for u in users}


def _told(users: list, kind: str) -> dict:
	"""When each member last got an update reminder (or a message about a problem)."""
	if not users:
		return {}
	return dict(frappe.db.sql(
		"""select r.user, max(c.creation) from `tabTOB Communication Campaign Recipient` r
		join `tabTOB Communication Campaign` c on c.name = r.campaign
		where c.campaign_name like %(kind)s and c.status not in ('DRAFT', 'CANCELLED') and r.user in %(users)s
			and (r.push_status in ('QUEUED', 'SENT') or r.email_status in ('QUEUED', 'SENT'))
		group by r.user""", {"kind": kind + ":%", "users": users}))


def _group(platform: str, version, problem_name: str, days=90) -> list:
	"""The phones on a version, or with a problem. One row for each member, with how many `phones` they have there;
	guests one for each phone."""
	if problem_name:
		doc = frappe.get_doc(PROBLEM, problem_name)
		ids = [p.phone for p in doc.phones]
		rows = frappe.get_all(PHONE, filters={"name": ["in", ids]}, fields=_PHONE_FIELDS, order_by="last_seen desc", limit=MAX_ROWS) if ids else []
	else:
		rows = [r for r in _installs(platform, _since(days)) if (r.app_version or "") == (version or "")]
		rows.sort(key=lambda r: str(r.last_seen or ""), reverse=True)
	seen, out = {}, []
	for r in rows:
		if r.user and r.user in seen:
			seen[r.user].phones += 1
			continue
		r.phones = 1
		seen[r.user] = r
		out.append(r)
	return out


def _store_url(platform: str) -> str:
	return frappe.db.get_single_value(SETTINGS, "ios_url" if platform == "ios" else "android_url") or ""


@frappe.whitelist(methods=["GET"])
def members(platform="android", version="", problem="", days=90) -> dict:
	"""`total` counts phones, like the overview does for the same days; `rows` has one for each member."""
	require_admin()
	platform = _platform(platform)
	group = _group(platform, version, problem, days)
	shown = group[:MAX_SEND]
	users = [r.user for r in shown if r.user]
	reach, told, names = _reach(users), _told(users, ABOUT if problem else UPDATE), _names(users)
	s = frappe.get_cached_doc(SETTINGS)
	return {
		"total": sum(r.phones for r in group), "members": len(group),
		"rows": [{
			"id": r.name or f"user:{r.user}", "phone": r.name, "user": r.user or "", "name": names.get(r.user) or r.user or _("Guest"), "model": r.model or "",
			"phones": r.phones, "last_seen": r.last_seen, "told_at": told.get(r.user), **reach.get(r.user, {"push": False, "email": False, "has_email": False}),
		} for r in shown],
		"latest": "" if platform == "web" else (frappe.db.get_single_value("App Settings", "latest_version") or ""),
		"title": "" if problem else s.update_title or "", "body": "" if problem else s.update_body or "",
		"button": s.update_button or "" if _store_url(platform) else "",
	}


@frappe.whitelist(methods=["POST"])
def send_message(users, title: str, body: str, push=0, email=0, platform="android", version="", problem="", days=90) -> dict:
	"""An update reminder to members on `version`, or a message to members with `problem`. Goes through the
	Communication Center, so opt-outs, its send log and its results all apply."""
	require_admin()
	from truth_of_bible.communication.campaign import create_campaign

	platform = _platform(platform)
	title, body, push, email = (title or "").strip()[:120], (body or "").strip()[:1500], cint(push), cint(email)
	if not title or not body:
		frappe.throw(_("Write a title and a message."))
	if not (push or email):
		frappe.throw(_("Choose app notification, email or both."))
	wanted = set(users if isinstance(users, list) else _json(users, []))
	allowed = {r.user for r in _group(platform, version, problem, days) if r.user}
	reach = _reach([u for u in wanted if u in allowed])
	chosen = sorted(u for u, r in reach.items() if (push and r["push"]) or (email and r["email"]))
	if not chosen:
		frappe.throw(_("None of these members can get this message."))
	if len(chosen) > MAX_SEND:
		frappe.throw(_("Please choose {0} members or fewer.").format(MAX_SEND))
	label = f"{ABOUT}: {frappe.db.get_value(PROBLEM, problem, 'title')}" if problem else f"{UPDATE}: {PLATFORMS[platform]} {version or _('unknown version')}"
	channels = {}
	if push:
		channels["push"] = {"title": title, "body": body}
	if email:
		channels["email"] = {"subject": title, "body_html": _email_html(title, body, "" if problem else _store_url(platform)), "body_text": body}
	made = create_campaign(label[:140], "SELECTED_USERS", "send_now", audience_user_ids=chosen, channels=channels)
	if not problem:
		from truth_of_bible.health import reminders as r

		r.note([{"user": u, "from": version or "", "way": "both" if push and email else "push" if push else "email", "turn": 0} for u in chosen], platform, automatic=False)
	return {"members": len(chosen), "push": made["channel_recipient_counts"]["push"], "email": made["channel_recipient_counts"]["email"]}


def _email_html(title: str, body: str, url: str, button: str = "", lang: str | None = None) -> str:
	button = button or frappe.db.get_single_value(SETTINGS, "update_button") or _("Update now")
	link = (f'<p style="margin:24px 0"><a href="{escape_html(url)}" style="background:#F5B52E;color:#241A04;text-decoration:none;font-weight:600;'
		f'padding:14px 28px;border-radius:24px;display:inline-block">{escape_html(button)}</a></p>') if url else ""
	text = escape_html(body).replace("\n", "<br>")
	return (
		'<div style="font-family:Arial,sans-serif;max-width:520px;margin:0 auto;padding:24px;color:#1F1B14;font-size:16px;line-height:1.5">'
		f'<h1 style="font-size:20px;margin:0 0 12px">{escape_html(title)}</h1><p>{escape_html(_("Hello", lang))} {{{{first_name}}}},</p><p>{text}</p>{link}'
		'<p style="font-size:12px;color:#6E6656;margin-top:32px">Truth Of Bible · '
		f'<a href="{{{{unsubscribe_url}}}}" style="color:#6E6656">{escape_html(_("Stop these emails", lang))}</a></p></div>')


# --- automatic update reminders ---

_AUTO_CHECKS = ("auto_on", "auto_cant_open_first", "auto_push", "auto_email")
_AUTO_NUMBERS = {"auto_hour": (0, 23), "auto_wait_days": (0, 60), "auto_active_days": (1, 90), "auto_email_after": (1, 30),
	"auto_again_days": (2, 90), "auto_max": (1, 10)}


@frappe.whitelist(methods=["GET"])
def reminders() -> dict:
	"""The settings, what the next check would send, and how many updated after a reminder."""
	require_admin()
	from truth_of_bible.health import reminders as r

	s = frappe.get_single(SETTINGS)
	used = dict(frappe.db.sql("select language, count(*) from `tabUser` where enabled = 1 and user_type = 'Website User' group by language"))
	languages = frappe.get_all("Language", filters={"enabled": 1}, fields=["name as code", "language_name as name"], order_by="language_name asc", limit=0)
	languages.sort(key=lambda x: -used.get(x.code, 0))  # the members' own languages first
	return {
		**{k: bool(s.get(k)) for k in _AUTO_CHECKS}, **{k: cint(s.get(k)) for k in _AUTO_NUMBERS}, **r.outlook(s),
		"messages": [{"code": "en", "name": "English", "title": s.update_title or "", "body": s.update_body or "", "button": s.update_button or ""}]
			+ [{"code": m.language, "name": frappe.db.get_value("Language", m.language, "language_name") or m.language, "title": m.title, "body": m.body,
				"button": m.button or ""} for m in s.update_messages],
		"languages": [x for x in languages if x.code != "en"], "results": r.results(),
	}


@frappe.whitelist(methods=["POST"])
def save_reminders(values) -> dict:
	"""Any of the settings, and `messages`: {language: {title, body, button}}. Empty words take a language away."""
	require_admin()
	values = values if isinstance(values, dict) else _json(values, {})
	s = frappe.get_single(SETTINGS)
	_put(s, values, _AUTO_CHECKS, _AUTO_NUMBERS)
	if s.auto_on and not (s.auto_push or s.auto_email):
		frappe.throw(_("Choose app notification, email or both."))
	if s.auto_push and s.auto_email and s.auto_again_days <= s.auto_email_after:
		frappe.throw(_("Remind again must be later than the email."))
	for code, m in (values.get("messages") or {}).items():
		title, body, button = ((m.get(k) or "").strip()[:n] for k, n in (("title", 120), ("body", 1500), ("button", 40)))
		if bool(title) != bool(body) or (code == "en" and not title):
			frappe.throw(_("Write a title and a message."))
		if code == "en":
			s.update_title, s.update_body, s.update_button = title, body, button or s.update_button
			continue
		row = next((x for x in s.update_messages if x.language == code), None)
		if not title:
			if row:
				s.remove(row)
		elif row:
			row.title, row.body, row.button = title, body, button
		else:
			s.append("update_messages", {"language": code, "title": title, "body": body, "button": button})
	s.save(ignore_permissions=True)
	return {"saved": True}


@frappe.whitelist(methods=["POST"])
def send_test_reminder(language="en") -> dict:
	"""The saved reminder, only to the admin who asks."""
	require_admin()
	from truth_of_bible.health import reminders as r

	return r.send_test(frappe.session.user, language)


# --- the server, and Play Console ---


@frappe.whitelist(methods=["GET"])
def server() -> dict:
	require_admin()
	from truth_of_bible.health import server as sv

	return sv.page()


@frappe.whitelist(methods=["POST"])
def check_server() -> dict:
	require_admin()
	from truth_of_bible.health import server as sv

	sv.run()
	return sv.page()


@frappe.whitelist(methods=["GET"])
def play(days=28) -> dict:
	require_admin()
	from truth_of_bible.health import play as p

	return p.page(7 if cint(days) == 7 else 28)


@frappe.whitelist(methods=["POST"])
def check_play() -> dict:
	require_admin()
	from truth_of_bible.health import play as p

	p.refresh()
	return p.page(28)


# --- alerts and privacy ---

_CHECKS = ("alert_cant_open", "alert_worse", "alert_slow", "alert_service", "alert_play", "alert_push", "alert_email")
_NUMBERS = {"alert_phones": (1, 1000), "worse_times": (1.1, 100), "slow_percent": (5, 1000), "quiet_from": (0, 23), "quiet_to": (0, 23),
	"again_hours": (1, 720), "keep_days": (0, 730)}


@frappe.whitelist(methods=["GET"])
def alert_settings() -> dict:
	require_admin()
	s = frappe.get_single(SETTINGS)
	return {**{k: bool(s.get(k)) for k in _CHECKS}, **{k: s.get(k) or 0 for k in _NUMBERS}}


@frappe.whitelist(methods=["POST"])
def save_alert_settings(values) -> dict:
	require_admin()
	s = frappe.get_single(SETTINGS)
	_put(s, values if isinstance(values, dict) else _json(values, {}), _CHECKS, _NUMBERS)
	s.save(ignore_permissions=True)
	return alert_settings()


def _put(s, values: dict, checks, numbers: dict) -> None:
	for k in checks:
		if k in values:
			s.set(k, 1 if values[k] in (True, 1, "1", "true") else 0)
	for k, (low, high) in numbers.items():
		if k in values:
			n = flt(values[k])
			if not low <= n <= high:
				frappe.throw(_("{0} must be from {1} to {2}.").format(s.meta.get_label(k), low, high))
			s.set(k, n if k == "worse_times" else int(n))


@frappe.whitelist(methods=["POST"])
def send_test_alert() -> dict:
	"""Only to the admin who asks."""
	require_admin()
	from truth_of_bible.health import alerts

	return alerts.send(_("App Health test"), _("Alerts work. You will get one like this when the app has a problem."), [frappe.session.user])
