"""App Health alerts: tells the admins (System Manager) when the app can't open on several phones, a new version
is worse, or the app gets slow. Runs every 10 minutes; what may be sent and when is in TOB App Health Settings."""

import frappe
from frappe import _
from frappe.utils import add_days, add_to_date, cint, escape_html, flt, get_datetime, now_datetime

from truth_of_bible import errors
from truth_of_bible.health import rules
from truth_of_bible.health.api import PROBLEM, REPORT, SETTINGS


def check() -> None:
	try:
		s = frappe.get_cached_doc(SETTINGS)
		if not s.enabled or not (s.alert_push or s.alert_email) or rules.in_quiet(now_datetime().hour, cint(s.quiet_from), cint(s.quiet_to)):
			return
		if s.alert_cant_open:
			_cant_open(s)
		if s.alert_worse:
			_worse(s)
		if s.alert_slow:
			_slow(s)
		if s.alert_service:
			_services(s)
		if s.alert_play:
			_play(s)
	except Exception:
		frappe.db.rollback()
		errors.log_error(title="App Health: checking for alerts failed", message=frappe.get_traceback())


def _due(last, s) -> bool:
	return not last or get_datetime(last) <= add_to_date(now_datetime(), hours=-max(1, cint(s.again_hours)))


def _once(key: str, s, title: str, text: str) -> None:
	"""Sends unless the same alert went out in the last `again_hours`."""
	key = f"tob_app_health_{key}"
	if _due(frappe.db.get_global(key), s):
		frappe.db.set_global(key, str(now_datetime()))
		frappe.db.commit()  # told is told, even when one of the sends below fails
		send(title, text)


def _cant_open(s) -> None:
	for p in frappe.get_all(PROBLEM, filters={"status": "Open", "kind": rules.CANT_OPEN, "last_seen": [">=", add_days(now_datetime(), -1)]},
			fields=["name", "title", "last_seen", "last_version", "alerted_at", "fixed_in"]):
		if not _due(p.alerted_at, s) or (p.alerted_at and get_datetime(p.last_seen) <= get_datetime(p.alerted_at)):
			continue
		phones = frappe.db.count("TOB App Problem Phone", {"parent": p.name, "last_seen": [">=", add_days(now_datetime(), -7)]})
		came_back = bool(p.fixed_in) and not p.alerted_at
		if phones < max(1, cint(s.alert_phones)) and not came_back:
			continue
		frappe.db.set_value(PROBLEM, p.name, "alerted_at", now_datetime(), update_modified=False)
		frappe.db.commit()
		title = _("A fixed problem is back") if came_back else _("The app can't open on {0} phones").format(phones)
		send(title, f"{p.title}. " + _("Version {0}.").format(p.last_version or "?"))


def _worse(s) -> None:
	for platform in ("android", "ios"):
		found = {}
		for v, status, n in frappe.db.sql("""select app_version, status, count(*) from `tabTOB App Phone`
				where platform = %s and last_seen >= %s and ifnull(app_version, '') != '' group by app_version, status""",
				(platform, add_days(now_datetime(), -7))):
			row = found.setdefault(v, [0, 0])
			row[0] += n if status == rules.CANT_OPEN else 0
			row[1] += n
		order = sorted(found, key=rules.version_key, reverse=True)
		if len(order) > 1 and rules.is_worse(*found[order[0]], *found[order[1]], flt(s.worse_times) or 2):
			new, old = found[order[0]], found[order[1]]
			_once(f"worse_{platform}", s, _("Version {0} is worse than {1}").format(order[0], order[1]),
				_("It can't open on {0} of {1} phones. Before: {2} of {3}.").format(new[0], new[1], old[0], old[1]))


def _slow(s) -> None:
	now, week = now_datetime(), add_days(now_datetime(), -7)
	for platform in ("android", "ios"):
		def usual(since, until):
			ms = frappe.get_all(REPORT, filters=[["platform", "=", platform], ["start_ok", "=", 1], ["start_ms", ">", 0],
				["happened_at", ">=", since], ["happened_at", "<", until]], pluck="start_ms", order_by="happened_at desc", limit=5000)
			return rules.middle(ms) if len(ms) >= 30 else None  # a few starts prove nothing

		new, old = usual(week, now), usual(add_days(week, -7), week)
		if new and old and new >= old * (1 + cint(s.slow_percent) / 100):
			_once(f"slow_{platform}", s, _("The app opens slower"), _("It takes {0} s now. The week before it was {1} s.").format(round(new / 1000, 1), round(old / 1000, 1)))


def _services(s) -> None:
	"""One message when a service stops, and one when it works again (only if the first was sent)."""
	E = "TOB Service Event"
	for e in frappe.get_all(E, filters={"status": "Stopped", "alerted_at": ["is", "not set"], "ended_at": ["is", "not set"]}, fields=["name", "service_key", "started_at", "why"]):
		key = f"tob_app_health_service_{e.service_key}"
		if not _due(frappe.db.get_global(key), s):
			continue  # one that keeps stopping and coming back is told once
		frappe.db.set_global(key, str(now_datetime()))
		frappe.db.set_value(E, e.name, "alerted_at", now_datetime(), update_modified=False)
		frappe.db.commit()
		if e.service_key in ("disk", "backup"):
			send(_("Please look at the server"), e.why or "")
		else:
			send(_("{0} stopped").format(rules.SERVICES.get(e.service_key, e.service_key)), _("Since {0}. {1}").format(get_datetime(e.started_at).strftime("%H:%M"), e.why or ""))
	for e in frappe.get_all(E, filters={"status": "Stopped", "alerted_at": ["is", "set"], "ended_at": [">=", add_to_date(now_datetime(), hours=-24)]}, fields=["name", "service_key", "started_at", "ended_at"]):
		key = f"tob_service_back_{e.name}"
		if frappe.cache().get_value(key):
			continue
		frappe.cache().set_value(key, 1, expires_in_sec=48 * 3600)
		minutes = max(1, round((get_datetime(e.ended_at) - get_datetime(e.started_at)).total_seconds() / 60))
		send(_("{0} works again").format(rules.SERVICES.get(e.service_key, e.service_key)), _("It took {0} minutes.").format(minutes))


def _play(s) -> None:
	from truth_of_bible.health import play

	d = play.stored(s)
	for key, limit, title in (("crash_28", s.play_crash_limit, _("Too many crashes")), ("freeze_28", s.play_freeze_limit, _("Too many freezes"))):
		if d.get(key) is not None and limit and d[key] >= flt(limit):
			_once(f"play_{key}", s, title, _("{0}% of members in 28 days. Google's limit is {1}%, and above it Google may show the app less.").format(d[key], limit))


def admins() -> list:
	users = frappe.get_all("Has Role", filters={"role": "System Manager", "parenttype": "User"}, pluck="parent")
	return frappe.get_all("User", filters={"name": ["in", [u for u in set(users) if u not in ("Administrator", "Guest")] or [""]], "enabled": 1}, pluck="name")


def send(title: str, text: str, users: list | None = None) -> dict:
	from truth_of_bible.communication import mailer
	from truth_of_bible.notifications import delivery

	s = frappe.get_cached_doc(SETTINGS)
	done = {"push": 0, "email": 0}
	for user in admins() if users is None else users:
		if s.alert_push:
			done["push"] += bool(delivery.send_push(user=user, title=title, body=text, notif_type="APP_HEALTH"))
		if s.alert_email:
			to, name = frappe.db.get_value("User", user, ["email", "full_name"]) or ("", "")
			if to:
				html = f"<p>{escape_html(text)}</p><p>{escape_html(_('Open the app: Admin, App Health.'))}</p>"
				done["email"] += bool(mailer.send_email(None, None, to, name or "", f"App Health: {title}", html, text)[0])
	return done
