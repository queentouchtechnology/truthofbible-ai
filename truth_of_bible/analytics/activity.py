"""Lightweight custom activity log — records only a small, curated set of
in-app events (see `_ALLOWED_EVENTS`) against the real logged-in user, so
an admin can see "who did what" with their name/avatar in one place. This
is deliberately separate from Firebase/GA4 (Flutter's own
AppAnalyticsService/ActivityQueueService), which stays the aggregate,
product-analytics engine — GA4 has no per-user drill-down or avatars
surfaced anywhere reachable from inside this app. This module exists only
for that customer-level report; it is not a general-purpose event sink —
see the Flutter-side queue's own matching curated event list before adding
a new event name here.

Auth: session-cookie, the logged-in end user's own Frappe session — same
mechanism `bible.qa`/`bible.explain` already use (see
bible_ai_remote_service.dart's `_sessionOptions`), NOT the shared admin
erpToken the Social Intelligence/Communication Center screens use.
`frappe.session.user` is the sole source of truth for whose activity this
is; a client-supplied user id is never trusted, unlike some older
endpoints in this app (e.g. GetUserRequest.userId) — this module doesn't
follow that precedent on purpose, since misattributed activity data would
directly undermine the report this exists to build.
"""

import json

import frappe
from frappe.utils import get_datetime, now_datetime

from truth_of_bible.communication.auth import require_admin
from truth_of_bible import errors

# Used only until TOB Activity Settings → Events has rows (the patch
# activity_events copies this list there); after that Frappe decides. Silently rejecting anything
# else here means a stray/typo'd event name from a client never becomes a
# permanent row (or a KeyError) — it's just dropped, same "silent failure"
# principle as the queue's own upload behavior.
_ALLOWED_EVENTS = {
	"bible_search",
	"verse_opened",
	"ai_bible_qa",
	"ai_verse_explanation",
	"quiz_started",
	"quiz_completed",
	"bookmark_added",
	"course_enrolled",
	"prayer_topic_explored",
	"devotional_viewed",
	"login_success",
	"signup_success",
	"donation_completed",
	# Reported by the app against a notification's send_id — see
	# notifications/engagement.py.
	"notification_received",
	"notification_tapped",
	# Reported once a session ends (`main.dart`'s WidgetsBindingObserver),
	# with `data.duration_seconds` — see notifications/engagement.py's real
	# session-length calculation.
	"app_session_ended",
	# Bible Places module — see api/bible_places.py, api/church_finder.py.
	"bible_place_viewed",
	"bible_journey_started",
	"bible_journey_completed",
	"church_finder_searched",
	# Sunday School weekly rewards module — see api/sunday_school.py,
	# sunday_school/engine.py. Fully separate from the app-wide rewards
	# system's own event set above.
	"sunday_school_verse_submitted",
	"sunday_school_goal_completed",
	"sunday_school_points_redeemed",
	# Student-seller marketplace — see api/seller.py, marketplace/engine.py.
	"seller_apply_submitted",
	"seller_product_submitted",
	"seller_product_updated",
	"seller_product_deleted",
	# Content translation module — see api/translation.py.
	"app_language_switched",
	"translated_content_viewed",
	# Fired when daily_verse_screen.dart's whole resolution chain (reading
	# plan -> blessing-verse API -> book-id lookup) comes up empty and it
	# falls back to a hardcoded placeholder verse — not an in-app action,
	# but the only way to notice this is actually happening to real users
	# instead of being silently indistinguishable from the real thing.
	"daily_verse_fallback_used",
	# Verse of the Day popup (verse_of_day/verse_popup.dart) — ids and themes only, never verse text.
	"verse_popup_shown",
	"verse_popup_turned_off",
	"verse_wallpaper_set",
	"verse_image_saved",
	"verse_shared",
	"verse_read_chapter",
	"verse_feature_opened",
	"verse_wallpapers_opened",
	# Gate, the Bible game: one event for everything, `data.action` says what (api/gate.py).
	"gate_bible_game",
}

_MAX_BATCH_SIZE = 100


def _allowed_events() -> set:
	"""TOB Activity Settings → Events (Keep in cloud); the list above only until that table has rows."""
	try:
		from truth_of_bible.activity import rules

		chosen = rules.recorded_events(frappe.get_cached_doc("TOB Activity Settings").get("events") or [])
	except Exception:
		chosen = None
	return _ALLOWED_EVENTS if chosen is None else chosen


def _to_site_naive(value):
	"""The app sends ISO 8601 timestamps with a "Z" (UTC) suffix, which
	parse as timezone-aware. Frappe stores naive datetimes in the site's
	timezone, and MariaDB rejects an aware value outright ("Incorrect
	datetime value: '...+00:00'") — every batch containing a timestamp
	used to fail on insert. Converts to the site timezone, then drops
	tzinfo, so event_time matches every other Frappe timestamp."""
	if value.tzinfo is None:
		return value
	try:
		from zoneinfo import ZoneInfo

		from frappe.utils import get_system_timezone

		return value.astimezone(ZoneInfo(get_system_timezone())).replace(tzinfo=None)
	except Exception:
		# Never let a timezone lookup drop the event — keep the instant,
		# just without tz conversion (off by the site's UTC offset at worst).
		return value.replace(tzinfo=None)


@frappe.whitelist(methods=["POST"])
def record_batch(events, platform=None, app_version=None):
	"""Bulk-records one client-flushed batch of curated events for the
	logged-in user. A bad row (unknown event name, malformed shape, a
	single insert failing) is skipped, never raised — this must not give
	the Flutter queue a reason to retry (it doesn't retry at all, by
	design) or surface an error anywhere near a real user action."""
	user = frappe.session.user
	if user == "Guest":
		return {"recorded": 0}

	rows = events
	if isinstance(rows, str):
		try:
			rows = json.loads(rows)
		except Exception:
			return {"recorded": 0}
	if not isinstance(rows, list):
		return {"recorded": 0}

	# Which app sent the batch (android / ios / web) and its version.
	platform = (platform or "").strip().lower()[:10] or None
	app_version = (app_version or "").strip()[:20] or None

	allowed = _allowed_events()
	recorded = 0
	failed = 0
	last_traceback = ""
	for row in rows[:_MAX_BATCH_SIZE]:
		if not isinstance(row, dict):
			continue
		event_name = row.get("event")
		if event_name not in allowed:
			continue

		event_time = row.get("event_time")
		try:
			event_time = _to_site_naive(get_datetime(event_time)) if event_time else now_datetime()
		except Exception:
			event_time = now_datetime()

		try:
			frappe.get_doc({
				"doctype": "TOB User Activity Event",
				"user": user,
				"event": event_name,
				"event_time": event_time,
				"data": json.dumps(row.get("data") or {}),
				"platform": platform,
				"app_version": app_version,
			}).insert(ignore_permissions=True)
			recorded += 1
			# App-wide XP for the same event (TOB XP Rule.event).
			try:
				from truth_of_bible.xp import engine as xp_engine

				xp_engine.on_activity(user, event_name, event_time, row.get("data"))
			except Exception:
				errors.log_error(title="XP: awarding from activity failed", message=frappe.get_traceback())
			# After the XP: the streak bonus looks at whether today has any.
			try:
				from truth_of_bible.rewards import engine as rewards_engine

				rewards_engine.on_activity(user, event_name, event_time)
			except Exception:
				errors.log_error(title="Rewards: awarding from activity failed", message=frappe.get_traceback())
		except Exception:
			# One entry per BATCH, not per event — a systemic failure (like
			# the timezone bug this replaced) used to write up to 100
			# near-identical full tracebacks per request and bury every other
			# error in the log.
			failed += 1
			last_traceback = frappe.get_traceback()
			continue

	if failed:
		errors.log_error(
			title=f"analytics.record_batch: {failed} event(s) failed to insert",
			message=last_traceback,
		)

	return {"recorded": recorded}


@frappe.whitelist(methods=["GET"])
def get_activity_users(limit=50, offset=0, search=None):
	"""Admin-only — one row per user who has any recorded activity, with
	their real name/avatar (from the core User doctype) plus a total event
	count and last-active time. Powers the admin report's top-level user
	list — the actual "who did what, with avatars" view."""
	require_admin()

	conditions = ""
	values = {"limit": int(limit), "offset": int(offset)}
	if search:
		conditions = "and (u.full_name like %(search)s or a.user like %(search)s)"
		values["search"] = f"%{search}%"

	rows = frappe.db.sql(
		f"""
		select
			a.user as user,
			u.full_name as full_name,
			u.user_image as user_image,
			count(*) as event_count,
			max(a.event_time) as last_active
		from `tabTOB User Activity Event` a
		left join `tabUser` u on u.name = a.user
		where 1=1 {conditions}
		group by a.user
		order by last_active desc
		limit %(limit)s offset %(offset)s
		""",
		values,
		as_dict=True,
	)

	total_row = frappe.db.sql(
		f"""
		select count(distinct a.user) as total
		from `tabTOB User Activity Event` a
		left join `tabUser` u on u.name = a.user
		where 1=1 {conditions}
		""",
		values,
		as_dict=True,
	)

	return {"users": rows, "total_count": total_row[0]["total"] if total_row else 0}


@frappe.whitelist(methods=["GET"])
def get_user_activity(user, limit=50, offset=0):
	"""Admin-only — one user's own event timeline, newest first, each row's
	`data` parsed back from JSON for direct display. The drill-down behind
	tapping a user in the admin report's list."""
	require_admin()

	rows = frappe.get_all(
		"TOB User Activity Event",
		filters={"user": user},
		fields=["event", "event_time", "data"],
		order_by="event_time desc",
		limit_page_length=int(limit),
		limit_start=int(offset),
	)
	for row in rows:
		try:
			row["data"] = json.loads(row["data"]) if row["data"] else {}
		except Exception:
			row["data"] = {}

	user_doc = frappe.db.get_value(
		"User", user, ["full_name", "user_image"], as_dict=True
	) or {}

	return {
		"user": user,
		"full_name": user_doc.get("full_name"),
		"user_image": user_doc.get("user_image"),
		"events": rows,
		"total_count": frappe.db.count("TOB User Activity Event", {"user": user}),
	}


@frappe.whitelist(methods=["GET"])
def get_activity_summary():
	"""Admin-only — overall counts per event type, for a small totals strip
	above the per-user list (e.g. '4,595 verse_opened this month')."""
	require_admin()

	rows = frappe.db.sql(
		"""
		select event, count(*) as count
		from `tabTOB User Activity Event`
		group by event
		order by count desc
		""",
		as_dict=True,
	)
	return {"events": rows}


# --- insights (simple analytics over the same log) --------------------------

# Events that are background noise, not something the person chose to do —
# left out of "what they use" / top-feature rankings.
_PASSIVE_EVENTS = ("app_session_ended", "notification_received", "login_success")


def _session_seconds(data) -> int:
	try:
		value = (json.loads(data) if isinstance(data, str) else (data or {})).get("duration_seconds")
		seconds = int(float(value or 0))
	except Exception:
		return 0
	# Ignore absurd values (a phone left on overnight) — cap a session at 3h.
	return max(0, min(seconds, 3 * 3600))


@frappe.whitelist(methods=["GET"])
def get_activity_overview(days=7):
	"""Admin-only — the User Activity header: who's active today / this
	period, time spent, a daily active-users chart (14 days) and the most
	used features."""
	require_admin()
	from frappe.utils import add_days, getdate, nowdate

	days = max(1, min(int(days), 90))
	today = getdate(nowdate())
	since = add_days(today, -(days - 1))
	chart_since = add_days(today, -13)

	active_today = frappe.db.sql(
		"select count(distinct user) from `tabTOB User Activity Event` where date(event_time) = %s", (today,)
	)[0][0]
	active_period = frappe.db.sql(
		"select count(distinct user) from `tabTOB User Activity Event` where date(event_time) >= %s", (since,)
	)[0][0]
	daily = frappe.db.sql(
		"""select date(event_time) as day, count(distinct user) as users
		from `tabTOB User Activity Event` where date(event_time) >= %s group by date(event_time)""",
		(chart_since,), as_dict=True,
	)
	by_day = {str(r.day): int(r.users) for r in daily}
	sessions = frappe.get_all(
		"TOB User Activity Event",
		filters={"event": "app_session_ended", "event_time": [">=", since]},
		fields=["data"],
	)
	top = frappe.db.sql(
		"""select event, count(*) as count, count(distinct user) as users
		from `tabTOB User Activity Event`
		where date(event_time) >= %s and event not in %s
		group by event order by count desc limit 6""",
		(since, _PASSIVE_EVENTS), as_dict=True,
	)
	return {
		"days": days,
		"active_today": int(active_today or 0),
		"active_period": int(active_period or 0),
		"total_users": int(frappe.db.sql("select count(distinct user) from `tabTOB User Activity Event`")[0][0] or 0),
		"sessions": len(sessions),
		"time_spent_seconds": sum(_session_seconds(s.data) for s in sessions),
		"daily_active": [
			{"day": str(add_days(chart_since, i)), "users": by_day.get(str(add_days(chart_since, i)), 0)} for i in range(14)
		],
		"top_features": [{"event": r.event, "count": int(r.count), "users": int(r.users)} for r in top],
	}


@frappe.whitelist(methods=["GET"])
def get_activity_user_stats(users):
	"""Admin-only — per-user extras for the list cards: which of the last 7
	days they were active, time spent in those 7 days, and their most used
	feature. `users` is a JSON list (the page of users being shown)."""
	require_admin()
	from frappe.utils import add_days, getdate, nowdate

	if isinstance(users, str):
		users = json.loads(users)
	users = [u for u in (users or []) if u][:100]
	if not users:
		return {}
	today = getdate(nowdate())
	since = add_days(today, -6)
	rows = frappe.db.sql(
		"""select user, event, date(event_time) as day, data from `tabTOB User Activity Event`
		where user in %s and date(event_time) >= %s""",
		(tuple(users), since), as_dict=True,
	)
	out = {u: {"days": [0] * 7, "time_spent_seconds": 0, "top_event": None, "_counts": {}} for u in users}
	for r in rows:
		s = out[r.user]
		idx = (getdate(r.day) - since).days
		if 0 <= idx < 7:
			s["days"][idx] = 1
		if r.event == "app_session_ended":
			s["time_spent_seconds"] += _session_seconds(r.data)
		elif r.event not in _PASSIVE_EVENTS:
			s["_counts"][r.event] = s["_counts"].get(r.event, 0) + 1
	for s in out.values():
		counts = s.pop("_counts")
		s["top_event"] = max(counts, key=counts.get) if counts else None
	return out


@frappe.whitelist(methods=["GET"])
def get_user_activity_insights(user, days=30):
	"""Admin-only — one user's activity, summarised for the Overview tab:
	time spent, sessions, active days, streak, first / last seen, a 14-day
	chart (events and minutes per day), what they use (per event), and when
	in the day they're active."""
	require_admin()
	from frappe.utils import add_days, getdate, nowdate

	days = max(7, min(int(days), 180))
	today = getdate(nowdate())
	since = add_days(today, -(days - 1))
	rows = frappe.get_all(
		"TOB User Activity Event",
		filters={"user": user, "event_time": [">=", since]},
		fields=["event", "event_time", "data"],
		order_by="event_time asc",
		limit_page_length=20000,
	)

	per_day_events, per_day_seconds, counts = {}, {}, {}
	parts = {"morning": 0, "afternoon": 0, "evening": 0, "night": 0}
	sessions, seconds = 0, 0
	for r in rows:
		day = str(getdate(r.event_time))
		per_day_events[day] = per_day_events.get(day, 0) + 1
		if r.event == "app_session_ended":
			sec = _session_seconds(r.data)
			sessions += 1
			seconds += sec
			per_day_seconds[day] = per_day_seconds.get(day, 0) + sec
			continue
		if r.event in _PASSIVE_EVENTS:
			continue
		counts[r.event] = counts.get(r.event, 0) + 1
		hour = get_datetime(r.event_time).hour
		key = "morning" if 5 <= hour < 12 else "afternoon" if 12 <= hour < 17 else "evening" if 17 <= hour < 21 else "night"
		parts[key] += 1

	# Streak: consecutive active days ending today (or yesterday).
	active_days = set(per_day_events)
	streak, cursor = 0, today
	if str(cursor) not in active_days:
		cursor = add_days(cursor, -1)
	while str(cursor) in active_days:
		streak += 1
		cursor = add_days(cursor, -1)

	first_last = frappe.db.sql(
		"select min(event_time), max(event_time), count(*) from `tabTOB User Activity Event` where user=%s", (user,)
	)[0]
	user_doc = frappe.db.get_value("User", user, ["full_name", "user_image", "creation"], as_dict=True) or {}
	chart_since = add_days(today, -13)
	return {
		"user": user,
		"full_name": user_doc.get("full_name"),
		"user_image": user_doc.get("user_image"),
		"joined": str(user_doc.get("creation") or "") or None,
		"days": days,
		"first_seen": str(first_last[0]) if first_last[0] else None,
		"last_seen": str(first_last[1]) if first_last[1] else None,
		"total_events": int(first_last[2] or 0),
		"period_events": len(rows),
		"sessions": sessions,
		"time_spent_seconds": seconds,
		"active_days": len(active_days),
		"streak": streak,
		"daily": [
			{
				"day": str(add_days(chart_since, i)),
				"events": per_day_events.get(str(add_days(chart_since, i)), 0),
				"seconds": per_day_seconds.get(str(add_days(chart_since, i)), 0),
			}
			for i in range(14)
		],
		"features": [{"event": e, "count": c} for e, c in sorted(counts.items(), key=lambda x: -x[1])],
		"day_parts": parts,
	}


@frappe.whitelist(methods=["GET"])
def get_event_users(event, limit=50):
	"""Admin-only — which users performed one event, with how many times
	and when last (real names/avatars from the core User doctype). The
	"which user did which event" view: the summary strip lists event
	types, tapping one lands here."""
	require_admin()

	rows = frappe.db.sql(
		"""
		select
			a.user as user,
			u.full_name as full_name,
			u.user_image as user_image,
			count(*) as event_count,
			max(a.event_time) as last_active
		from `tabTOB User Activity Event` a
		left join `tabUser` u on u.name = a.user
		where a.event = %(event)s
		group by a.user
		order by event_count desc, last_active desc
		limit %(limit)s
		""",
		{"event": event, "limit": int(limit)},
		as_dict=True,
	)
	return {"event": event, "users": rows}
