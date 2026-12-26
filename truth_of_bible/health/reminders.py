"""App Health: automatic update reminders. Once a day, members whose app is older than the newest version
(App Settings) get an app notification, then an email when they still haven't updated. Off until an admin
switches it on; when, how often and the words are in TOB App Health Settings.

Sent through the Communication Center, so opt-outs apply. Every reminder is also a TOB App Update Reminder
row, which is what tells who was already reminded, when to stop, and who updated after."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, get_datetime, getdate, now_datetime

from truth_of_bible import errors
from truth_of_bible.health import admin, rules
from truth_of_bible.health.api import PROBLEM, REMINDER, SETTINGS

PLATFORMS = ("android", "ios")
RAN = "tob_app_update_reminders_ran"


def newest() -> str:
	return (frappe.db.get_single_value("App Settings", "latest_version") or "").strip()


def check() -> None:
	"""Every hour; sends only in the chosen hour, once a day."""
	try:
		s, now, latest = frappe.get_single(SETTINGS), now_datetime(), newest()
		if latest and s.release_version != latest:  # noticed also while off, so the days are right later
			frappe.db.set_single_value(SETTINGS, {"release_version": latest, "release_seen_at": now}, update_modified=False)
			frappe.db.commit()
			s.release_version, s.release_seen_at = latest, now
		if not s.auto_on or now.hour != cint(s.auto_hour) or frappe.db.get_global(RAN) == str(now.date()):
			return
		frappe.db.set_global(RAN, str(now.date()))
		frappe.db.commit()  # one try a day: a failure below must not send twice
		for platform in PLATFORMS:
			if not on_hold(platform, latest, s):
				send(plan(platform, s, latest, now), platform, s)
	except Exception:
		frappe.db.rollback()
		errors.log_error(title="App Health: sending update reminders failed", message=frappe.get_traceback())


def on_hold(platform: str, latest: str, s) -> int:
	"""On how many phones the newest version itself can't open, once that is enough to alert the admins: nobody
	should be sent to it then. 0: go ahead."""
	n = frappe.db.sql(
		f"""select count(distinct pp.phone) from `tabTOB App Problem Phone` pp join `tab{PROBLEM}` p on p.name = pp.parent
		join `tabTOB App Phone` ph on ph.name = pp.phone
		where p.kind = %s and p.status = 'Open' and pp.app_version = %s and ph.platform = %s""", (rules.CANT_OPEN, latest, platform))[0][0]
	return n if n >= max(1, cint(s.alert_phones)) else 0


def _using(platform: str, since) -> dict:
	"""Each member's app: the one they used last."""
	out = {}
	for r in admin._installs(platform, since):
		if r.user and (r.user not in out or str(r.last_seen) > str(out[r.user].last_seen)):
			out[r.user] = r
	return out


def _old(platform: str, s, latest: str, now) -> dict:
	if not latest or not admin._store_url(platform):
		return {}
	using = _using(platform, add_days(now, -max(1, cint(s.auto_active_days))))
	return {u: r for u, r in using.items() if rules.version_key(r.app_version) < rules.version_key(latest)}


def _fixed(phones: list, latest: str) -> set:
	"""The phones whose problem with opening is fixed in the newest version."""
	if not phones:
		return set()
	rows = frappe.db.sql(
		f"""select pp.phone, p.fixed_in from `tabTOB App Problem Phone` pp join `tab{PROBLEM}` p on p.name = pp.parent
		where p.kind = %(kind)s and p.status = 'Fixed' and pp.phone in %(phones)s""", {"kind": rules.CANT_OPEN, "phones": phones})
	return {phone for phone, fixed_in in rows if fixed_in and rules.version_key(fixed_in) <= rules.version_key(latest)}


def plan(platform: str, s, latest: str, now) -> list:
	"""Who gets what in a check at `now`. Those whose app can't open come first."""
	old = _old(platform, s, latest, now)
	if not old:
		return []
	first = _fixed([r.name for r in old.values() if r.status == rules.CANT_OPEN], latest) if s.auto_cant_open_first else set()
	seen_at = get_datetime(s.release_seen_at) if s.release_version == latest and s.release_seen_at else now
	if (getdate(now) - getdate(seen_at)).days < cint(s.auto_wait_days):
		old = {u: r for u, r in old.items() if r.name in first}
	if not old:
		return []
	sent = {}
	for row in frappe.get_all(REMINDER, filters={"user": ["in", list(old)], "platform": platform, "to_version": latest},
			fields=["user", "automatic", "way", "turn", "sent_at"], limit=0):
		sent.setdefault(row.user, []).append({"automatic": row.automatic, "way": row.way, "turn": cint(row.turn), "day": getdate(row.sent_at)})
	out = []
	for user, can in admin._reach(list(old)).items():
		step = rules.next_reminder(sent.get(user, []), getdate(now), bool(can["push"] and s.auto_push), bool(can["email"] and s.auto_email),
			cint(s.auto_email_after), cint(s.auto_again_days), cint(s.auto_max))
		if step:
			out.append({"user": user, "from": old[user].app_version or "", "way": step[0], "turn": step[1], "first": old[user].name in first})
	return sorted(out, key=lambda x: (not x["first"], x["user"]))


def message(s, language) -> tuple:
	"""(title, body, button, language) in this language, or in English."""
	code = (language or "en").lower()
	words = {(m.language or "").lower(): m for m in s.update_messages}
	m = words.get(code) or words.get(code.split("-")[0])
	return (m.title, m.body, m.button or s.update_button, m.language) if m else (s.update_title, s.update_body, s.update_button, "en")


def send(rows: list, platform: str, s) -> int:
	from truth_of_bible.communication.campaign import create_campaign

	if not rows:
		return 0
	languages = dict(frappe.get_all("User", filters={"name": ["in", [r["user"] for r in rows]]}, fields=["name", "language"], as_list=True, limit=0))
	groups = {}
	for r in rows:
		groups.setdefault((r["way"], message(s, languages.get(r["user"]))), []).append(r)
	run = frappe.generate_hash(length=12)
	for (way, (title, body, button, lang)), group in groups.items():
		if not title or not body:
			continue
		channel = {"title": title, "body": body} if way == "push" else {
			"subject": title, "body_html": admin._email_html(title, body, admin._store_url(platform), button, lang), "body_text": body}
		for i in range(0, len(group), admin.MAX_SEND):
			some = group[i : i + admin.MAX_SEND]
			note(some, platform, automatic=True, run=run)  # saved together with the campaign
			create_campaign(f"{admin.UPDATE}: {admin.PLATFORMS[platform]}, automatic", "SELECTED_USERS", "send_now",
				audience_user_ids=[r["user"] for r in some], channels={way: channel})
	return len(rows)


def note(rows: list, platform: str, automatic: bool, run: str = "") -> None:
	run, now, latest = run or frappe.generate_hash(length=12), now_datetime(), newest()
	for r in rows:
		frappe.get_doc({"doctype": REMINDER, "user": r["user"], "platform": platform, "from_version": r["from"], "to_version": latest,
			"automatic": 1 if automatic else 0, "way": r["way"], "turn": r["turn"], "run": run, "sent_at": now}).insert(ignore_permissions=True)


def outlook(s) -> dict:
	"""What the next check would do, also while it is off."""
	now, latest = now_datetime(), newest()
	at = now.replace(hour=cint(s.auto_hour), minute=0, second=0, microsecond=0)
	if now >= at:
		at = add_days(at, 1)
	hold = {p: on_hold(p, latest, s) for p in PLATFORMS}
	seen_at = get_datetime(s.release_seen_at) if s.release_version == latest and s.release_seen_at else now
	return {
		"latest": latest, "next_check": at, "starts": add_days(getdate(seen_at), cint(s.auto_wait_days)), "hold": max(hold.values()),
		"old": sum(len(_old(p, s, latest, now)) for p in PLATFORMS),
		"due": sum(len(plan(p, s, latest, at)) for p in PLATFORMS if not hold[p]),
	}


def results(days: int = 30) -> dict:
	rows = frappe.get_all(REMINDER, filters={"sent_at": [">=", add_days(now_datetime(), -days)]},
		fields=["user", "platform", "to_version", "automatic", "run", "sent_at"], order_by="sent_at desc", limit=admin.MAX_ROWS)
	using = {p: _using(p, add_days(now_datetime(), -90)) for p in {r.platform for r in rows}}
	members, runs = {}, {}
	for r in rows:
		has = using[r.platform].get(r.user)
		updated = bool(has and r.to_version and rules.version_key(has.app_version) >= rules.version_key(r.to_version))
		key = (r.user, r.platform)
		members[key] = members.get(key, False) or updated
		run = runs.setdefault(r.run, {"automatic": bool(r.automatic), "at": r.sent_at, "members": {}})
		run["members"][key] = updated
	return {
		"reminded": len(members), "updated": sum(members.values()), "not_yet": len(members) - sum(members.values()),
		"runs": [{"automatic": r["automatic"], "at": r["at"], "members": len(r["members"]), "updated": sum(r["members"].values())} for r in list(runs.values())[:5]],
	}


def send_test(user: str, language="en") -> dict:
	from truth_of_bible.communication import campaign, mailer
	from truth_of_bible.notifications import delivery

	s = frappe.get_cached_doc(SETTINGS)
	title, body, button, language = message(s, language)
	if not title or not body:
		frappe.throw(_("Write a title and a message."))
	u = frappe.db.get_value("User", user, ["email", "full_name", "first_name"], as_dict=True) or {}
	done = {"push": False, "email": False}
	if s.auto_push:
		done["push"] = bool(delivery.send_push(user=user, title=title, body=body, notif_type="APP_HEALTH"))
	if s.auto_email and u.get("email"):
		html = campaign.personalize_email(admin._email_html(title, body, admin._store_url("android"), button, language), user, {"first_name": u.first_name or "", "last_name": "", "email": u.email})
		done["email"] = bool(mailer.send_email(None, None, u.email, u.full_name or "", title, html, body)[0])
	return done
