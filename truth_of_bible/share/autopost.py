"""Post for Me: a person's own accounts post God's Word automatically — at their time, in their language and Bible, on
their picture and look — until they pause or stop.

  plan     TOB Auto Post Plan, one per person (status Not started / Active / Paused / Ended)
  posts    TOB Auto Post, planned `prepare_days` ahead so the app can make each picture in the person's own Bible and
           look (pictures_needed → picture_upload_url → picture_done); the server makes a simple one only if the app
           hasn't (render.py), and otherwise tells the person it needs them
  tick     every 5 minutes (hooks.py): resume pauses that ended, plan ahead, ask "Ask me first" people the evening before,
           send what's due through the posting service, then learn each account's result

Honest by design: only approved content, only the accounts the person connected, never messages to anyone; an account
that needs signing in again pauses itself there and the person is told. XP (TOB XP Rule auto_post) only for a post the
service confirms."""

import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import frappe
from frappe import _
from frappe.utils import cint, get_datetime, get_system_timezone, getdate, now_datetime

from truth_of_bible import errors
from truth_of_bible.share import engine as E
from truth_of_bible.share import postforme as S
from truth_of_bible.share import rules as R

PLAN = "TOB Auto Post Plan"
POST = "TOB Auto Post"
# Planned posts keep this where the link goes; it becomes TOB Share Settings > App Link when the post is shown or
# sent, so changing the App Link reaches posts that are already planned.
LINK = "{LINK}"


def _words(caption: str | None, s=None) -> str:
	"""A post's words with today's App Link in place of the placeholder."""
	caption = caption or ""
	if LINK not in caption:
		return caption
	s = s or E.settings()
	return R.fill(caption.replace(LINK, "{link}"), {"link": s.app_link or ""})


# --- time --------------------------------------------------------------------


def _tz(name: str | None) -> ZoneInfo:
	try:
		return ZoneInfo(name) if name else ZoneInfo(get_system_timezone())
	except Exception:
		return ZoneInfo(get_system_timezone())


def _now_local(plan) -> datetime:
	return now_datetime().replace(tzinfo=_tz(get_system_timezone())).astimezone(_tz(plan.timezone)).replace(tzinfo=None)


def _to_system(local: datetime, plan) -> datetime:
	return local.replace(tzinfo=_tz(plan.timezone)).astimezone(_tz(get_system_timezone())).replace(tzinfo=None)


def _to_local(system, plan) -> datetime:
	return get_datetime(system).replace(tzinfo=_tz(get_system_timezone())).astimezone(_tz(plan.timezone)).replace(tzinfo=None)


# --- the plan ----------------------------------------------------------------


def plan_of(user: str, create: bool = False):
	name = frappe.db.get_value(PLAN, {"user": user})
	if name:
		return frappe.get_doc(PLAN, name)
	if not create:
		return None
	s = E.settings()
	doc = frappe.get_doc({"doctype": PLAN, "user": user, "status": "Not started", "every_days": R.int_choices(s.frequencies)[0],
						  "post_time": s.default_post_time or "07:00:00",
						  "share_types": json.dumps([t["key"] for t in E.types(s, for_post_for_me=True)][:3])})
	doc.insert(ignore_permissions=True)
	return doc


def external_id(plan) -> str:
	"""The id the posting service knows this person by: random, never their email."""
	return f"tob-{plan.name}"


def _labels() -> dict:
	return {p["key"]: p["label"] for p in E.platforms()}


def _accounts(plan) -> list[dict]:
	if not S.key():
		return []
	try:
		return S.accounts(external_id(plan))
	except S.ServiceError:
		return []


def _plan_out(plan) -> dict:
	return {"status": plan.status, "pause_until": str(plan.pause_until) if plan.pause_until else None,
			"every_days": plan.every_days or 1, "post_time": str(plan.post_time or "07:00:00")[:5], "timezone": plan.timezone,
			"ask_first": bool(plan.ask_first), "share_types": R.load_list(plan.share_types), "accounts": R.load_list(plan.accounts),
			"language": plan.language, "bible_version": plan.bible_version, "personal_line": plan.personal_line or "",
			"look": json.loads(plan.look) if plan.look else None, "until": plan.until or "stop", "posts_limit": plan.posts_limit or 0,
			"until_date": str(plan.until_date) if plan.until_date else None, "needs_you": plan.needs_you or None}


def _post_out(p, plan) -> dict:
	local = _to_local(p.scheduled_for, plan) if p.scheduled_for else None
	return {"name": p.name, "status": p.status, "goes_out": local.strftime("%Y-%m-%dT%H:%M") if local else None,
			"share_type": p.share_type, "title": p.title, "reference": p.reference, "image_text": p.image_text,
			"caption": _words(p.caption), "picture": p.media_url or None, "error": p.error,
			"results": R.load_list(p.results), "accounts": R.load_list(p.accounts)}


def _next_post(plan):
	rows = frappe.get_all(POST, filters={"plan": plan.name, "status": ["in", list(R.OPEN)]},
						  fields=["*"], order_by="scheduled_for asc", limit=1)
	return rows[0] if rows else None


def _last_post(plan):
	"""The latest post that went out in the last day, for "Posted today" on the Share tab card."""
	rows = frappe.get_all(POST, filters={"plan": plan.name, "status": ["in", ["Posted", "Partly posted"]],
										 "scheduled_for": [">=", now_datetime() - timedelta(hours=24)]},
						  fields=["*"], order_by="scheduled_for desc", limit=1)
	return rows[0] if rows else None


def summary(user: str) -> dict:
	"""For the Share tab card."""
	s = E.settings()
	available = bool(s.post_for_me_enabled)
	if user == "Guest" or not available:
		return {"available": available, "signed_in": user != "Guest", "status": "Not started"}
	plan = plan_of(user)
	if not plan:
		return {"available": True, "signed_in": True, "status": "Not started"}
	nxt, last = _next_post(plan), _last_post(plan)
	return {"available": True, "signed_in": True, "status": plan.status, "plan": _plan_out(plan),
			"next": _post_out(nxt, plan) if nxt else None, "last": _post_out(last, plan) if last else None,
			"posted": frappe.db.count(POST, {"plan": plan.name, "status": ["in", ["Posted", "Partly posted"]]}),
			"accounts": len(R.load_list(plan.accounts)), "needs_you": plan.needs_you or None}


def overview(user: str, language: str = "en", can: str = "") -> dict:
	s = E.settings()
	plan = plan_of(user, create=True)
	labels = _labels()
	accounts = [S.account_out(a, labels) for a in _accounts(plan)]
	if plan.needs_you and accounts and all(a["connected"] for a in accounts if a["id"] in R.load_list(plan.accounts)):
		plan.db_set({"needs_you": None, "needs_you_sent_on": None})
	upcoming = frappe.get_all(POST, filters={"plan": plan.name, "status": ["in", list(R.OPEN)]}, fields=["*"],
							  order_by="scheduled_for asc", limit=3)
	return {
		"plan": _plan_out(plan),
		"accounts": accounts,
		"upcoming": [_post_out(p, plan) for p in upcoming],
		"choices": {
			"frequencies": R.int_choices(s.frequencies, (1, 2, 7)),
			"count_choices": R.int_choices(s.count_choices, (30,)),
			"types": E.types(s, language, for_post_for_me=True),
			"platforms": R.offered_platforms(E.platforms(s), can),
			"default_time": str(s.default_post_time or "07:00:00")[:5],
			"personal_line_max": s.personal_line_max or 120,
			"max_accounts": s.max_accounts or 5,
		},
		"posted": frappe.db.count(POST, {"plan": plan.name, "status": ["in", ["Posted", "Partly posted"]]}),
	}


def _connecting(user: str, platform: str, reconnect=0):
	"""Checks before connecting: (settings, the service, this person's plan)."""
	s = E.settings()
	if not S.ready():
		frappe.throw(_("Post for me isn't switched on yet."))
	p = next((x for x in E.platforms(s) if x["key"] == platform), None)
	if not p:
		frappe.throw(_("Choose where to post."))
	plan = plan_of(user, create=True)
	connected = [a for a in _accounts(plan) if a.get("status") == "connected"]
	if not cint(reconnect) and len(connected) >= (s.max_accounts or 5):
		frappe.throw(_("You can connect up to {0} accounts. Remove one first.").format(s.max_accounts or 5))
	return s, p, plan


def connect(user: str, platform: str, reconnect=0) -> dict:
	s, p, plan = _connecting(user, platform, reconnect)
	if p["connection_type"] == R.APP_PASSWORD:
		frappe.throw(_("Please update the app to connect {0}.").format(p["label"]))
	url = S.auth_url(platform, external_id(plan), p["connection_type"], bool(cint(reconnect)))
	return {"url": R.connect_link(url, s.get("connect_page"))}


def connect_password(user: str, platform: str, handle: str, app_password: str, reconnect=0, language: str = "en",
					 can: str = "") -> dict:
	"""{problem} to show under the form (handle, app_password, rejected, taken, service), or {overview} once connected."""
	_s, p, plan = _connecting(user, platform, reconnect)
	if p["connection_type"] != R.APP_PASSWORD:
		frappe.throw(_("Choose where to post."))
	handle, app_password = R.clean_handle(handle), R.clean_app_password(app_password)
	if not handle:
		return {"problem": "handle"}
	if not app_password:
		return {"problem": "app_password"}
	problem = S.sign_in(platform, external_id(plan), handle, app_password)
	return {"problem": problem} if problem else {"overview": overview(user, language, can)}


def disconnect(user: str, account: str, can: str = "") -> dict:
	plan = plan_of(user)
	if not plan or account not in {a.get("id") for a in _accounts(plan)}:
		frappe.throw(_("Not found."), frappe.DoesNotExistError)
	S.disconnect(account)
	plan.accounts = json.dumps([a for a in R.load_list(plan.accounts) if a != account])
	plan.save(ignore_permissions=True)
	return overview(user, plan.language or "en", can)


def _clear_open(plan) -> None:
	"""Drops posts not sent yet (a pause, a stop or new settings); they are planned again when it runs."""
	gone = frappe.get_all(POST, filters={"plan": plan.name, "status": ["in", list(R.OPEN)]}, pluck="name")
	for n in gone:
		frappe.delete_doc(POST, n, ignore_permissions=True, force=True)
	plan.made = max(0, (plan.made or 0) - len(gone))
	plan.next_on = None


def save(user: str, data: dict, start: bool = False, can: str = "") -> dict:
	"""New settings from the app (and Start). Unknown values are refused, not guessed."""
	s = E.settings()
	if not S.ready():
		frappe.throw(_("Post for me isn't switched on yet."))
	plan = plan_of(user, create=True)
	data = data if isinstance(data, dict) else {}
	every = cint(data.get("every_days") or plan.every_days or 1)
	if every not in R.int_choices(s.frequencies, (1, 2, 7)):
		frappe.throw(_("Choose how often."))
	allowed_types = {t["key"] for t in E.types(s, for_post_for_me=True)}
	chosen_types = [t for t in R.load_list(data.get("share_types")) if t in allowed_types]
	if not chosen_types:
		frappe.throw(_("Choose what to post."))
	mine = {a.get("id"): a for a in _accounts(plan)}
	chosen_accounts = [a for a in R.load_list(data.get("accounts")) if a in mine]
	if start and not any(mine[a].get("status") == "connected" for a in chosen_accounts):
		frappe.throw(_("Connect an account and choose it first."))
	until = data.get("until") or "stop"
	if until not in R.UNTIL:
		frappe.throw(_("Choose how long."))
	h, m = R._time(data.get("post_time") or plan.post_time, (7, 0))
	look = data.get("look")
	plan.update({
		"every_days": every, "post_time": f"{h:02d}:{m:02d}:00", "timezone": str(data.get("timezone") or plan.timezone or "")[:60],
		"ask_first": int(bool(cint(data.get("ask_first")))), "share_types": json.dumps(chosen_types),
		"accounts": json.dumps(chosen_accounts), "language": str(data.get("language") or plan.language or "en")[:20],
		"bible_version": str(data.get("bible_version") or plan.bible_version or "")[:40],
		"personal_line": R.clean_personal(data.get("personal_line"), s.personal_line_max or 120),
		"look": json.dumps(look) if isinstance(look, (dict, list)) else plan.look,
		"until": until, "posts_limit": cint(data.get("posts_limit")) if until == "count" else 0,
		"until_date": getdate(data.get("until_date")) if until == "date" and data.get("until_date") else None,
	})
	if until == "count" and plan.posts_limit not in R.int_choices(s.count_choices, (30,)):
		frappe.throw(_("Choose how many posts."))
	if until == "date" and (not plan.until_date or plan.until_date < getdate(_now_local(plan))):
		frappe.throw(_("Choose a day from today on."))
	_clear_open(plan)
	if start or plan.status == "Active":
		if start and plan.status != "Active":
			plan.made = 0
		plan.status, plan.pause_until = "Active", None
	plan.needs_you = None
	plan.save(ignore_permissions=True)
	if plan.status == "Active":
		prepare(plan)
	return overview(user, plan.language or "en", can)


def set_status(user: str, status: str, pause_until=None) -> dict:
	plan = plan_of(user)
	if not plan:
		frappe.throw(_("Post for me isn't started."))
	if status == "Paused":
		plan.status, plan.pause_until = "Paused", getdate(pause_until) if pause_until else None
		_clear_open(plan)
	elif status == "Active":
		if plan.status not in ("Paused", "Active"):
			frappe.throw(_("Start Post for me first."))
		plan.status, plan.pause_until, plan.next_on = "Active", None, None
	elif status == "Ended":
		plan.status, plan.pause_until = "Ended", None
		_clear_open(plan)
	else:
		frappe.throw(_("Choose pause, carry on or stop."))
	plan.save(ignore_permissions=True)
	if plan.status == "Active":
		prepare(plan)
	return summary(user)


def history(user: str, start: int = 0, limit: int = 20, show: str = "all") -> dict:
	plan = plan_of(user)
	if not plan:
		return {"posts": [], "counts": {}}
	groups = {"posted": ["Posted", "Partly posted"], "needs_you": ["Failed"], "skipped": ["Skipped"]}
	statuses = groups.get(show) or list(R.DONE) + ["Posting"]
	rows = frappe.get_all(POST, filters={"plan": plan.name, "status": ["in", statuses]}, fields=["*"],
						  order_by="scheduled_for desc", start=cint(start), page_length=min(cint(limit) or 20, 50))
	counts = {k: frappe.db.count(POST, {"plan": plan.name, "status": ["in", v]}) for k, v in groups.items()}
	return {"posts": [_post_out(p, plan) for p in rows], "counts": counts}


def _mine(user: str, name: str):
	p = frappe.get_doc(POST, name) if frappe.db.exists(POST, name) else None
	if not p or p.user != user:
		frappe.throw(_("Not found."), frappe.DoesNotExistError)
	return p, frappe.get_doc(PLAN, p.plan)


def post_detail(user: str, name: str) -> dict:
	p, plan = _mine(user, name)
	return _post_out(p, plan)


def answer(user: str, name: str, decision: str, caption: str | None = None) -> dict:
	"""Ask me first: yes (with changed words, if they changed them) or skip."""
	p, plan = _mine(user, name)
	if p.status not in ("Waiting approval", "Planned", "Approved"):
		frappe.throw(_("This post has already gone."))
	if decision == "yes":
		if caption is not None and str(caption).strip() != _words(p.caption).strip():
			link = E.settings().app_link or ""
			changed = str(caption).strip()[:2000]
			p.caption = (changed.replace(link, LINK) if link else changed) or p.caption
		p.status = "Approved"
	elif decision == "skip":
		p.status, p.error = "Skipped", "You skipped this one"
	else:
		frappe.throw(_("Choose post it or skip."))
	p.save(ignore_permissions=True)
	return _post_out(p, plan)


# --- pictures (made by the app) ----------------------------------------------


def _background_for(p, day) -> dict | None:
	from truth_of_bible import verse_of_the_day as V

	if p.verse_of_the_day:
		bg = frappe.db.get_value("TOB Verse of the Day", p.verse_of_the_day, "background")
		img = V._image(bg)
		if img:
			return img
	active = V._active_backgrounds()
	pool = [b for b in active if not b.shows_jesus] or active
	return V._image(pool[getdate(day).toordinal() % len(pool)].name) if pool else None


def pictures_needed(user: str) -> dict:
	plan = plan_of(user)
	if not plan or plan.status != "Active":
		return {"posts": [], "look": None}
	rows = frappe.get_all(POST, filters={"plan": plan.name, "status": ["in", list(R.OPEN)],
										 "media_url": ["in", ["", None]]}, fields=["*"], order_by="scheduled_for asc", limit=14)
	out = []
	for p in rows:
		item = {"name": p.name, "goes_out": _to_local(p.scheduled_for, plan).strftime("%Y-%m-%dT%H:%M"),
				"share_type": p.share_type, "title": p.title, "reference": p.reference, "image_text": p.image_text,
				"background": _background_for(p, p.scheduled_for)}
		item.update(E._location(p.reference))
		out.append(item)
	return {"posts": out, "look": json.loads(plan.look) if plan.look else None, "language": plan.language,
			"bible_version": plan.bible_version}


def picture_upload_url(user: str, name: str) -> dict:
	p, _plan = _mine(user, name)
	if p.status not in R.OPEN:
		frappe.throw(_("This post has already gone."))
	try:
		u = S.upload_url()
	except S.ServiceError:
		frappe.throw(_("Couldn't reach the posting service. Try again in a minute."))
	frappe.cache().set_value(f"tob_pfm_media:{p.name}", u["media_url"], expires_in_sec=3600)
	return u


def picture_done(user: str, name: str, media_url: str) -> dict:
	p, plan = _mine(user, name)
	if frappe.cache().get_value(f"tob_pfm_media:{p.name}") != media_url:
		frappe.throw(_("Upload the picture again."))
	p.db_set({"media_url": media_url, "picture_by": "App"})
	return _post_out(p, plan)


# --- the scheduler -----------------------------------------------------------


def tick() -> None:
	"""Every 5 minutes. Each step is on its own, so one failing never stops the others."""
	if not frappe.db.get_single_value(E.SETTINGS, "post_for_me_enabled"):
		return
	for step in (_resume, _prepare_all, _ask, _send, _sync, _end):
		try:
			step()
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			errors.log_error(title=f"Post for Me: {step.__name__} failed", message=frappe.get_traceback())


def _resume() -> None:
	for name in frappe.get_all(PLAN, filters={"status": "Paused", "pause_until": ["is", "set"]}, pluck="name"):
		plan = frappe.get_doc(PLAN, name)
		if plan.pause_until and getdate(_now_local(plan)) >= getdate(plan.pause_until):
			plan.status, plan.pause_until, plan.next_on = "Active", None, None
			plan.save(ignore_permissions=True)


def _prepare_all() -> None:
	for name in frappe.get_all(PLAN, filters={"status": "Active"}, pluck="name"):
		try:
			prepare(frappe.get_doc(PLAN, name))
		except Exception:
			errors.log_error(title="Post for Me: planning failed", message=frappe.get_traceback())


def prepare(plan) -> int:
	"""Plans the person's posts up to `prepare_days` ahead. Returns how many it added."""
	s = E.settings()
	now = _now_local(plan)
	today = getdate(now)
	start = max(getdate(plan.next_on), today) if plan.next_on else today
	if start == today and R.local_moment(today, plan.post_time) <= now:
		start = today + timedelta(days=1)
	left = None
	if plan.until == "count":
		left = max(0, (plan.posts_limit or 0) - (plan.made or 0))
	dates = R.next_dates(start, plan.every_days, today + timedelta(days=s.prepare_days or 7), until=plan.until or "stop",
						 left=left, until_date=getdate(plan.until_date) if plan.until_date else None)
	types = R.load_list(plan.share_types)
	n = plan.made or 0
	for d in dates:
		_plan_post(plan, d, R.type_for(n, types), s)
		n += 1
	plan.db_set({"made": n, "next_on": R.after(dates, start, plan.every_days)}, update_modified=False)
	return len(dates)


def _pick_content(plan, content_type: str):
	"""The approved item of this type this plan used least recently (never used first)."""
	rows = frappe.get_all(E.CONTENT, filters={"content_type": ["in", R.content_types(content_type)], "social_approved": 1},
						  fields=["name", "title", "reference", "image_text", "caption", "image_footer"], order_by="title asc")
	if not rows:
		return None
	used = {r.content: r.last for r in frappe.db.sql(
		f"select content, max(scheduled_for) as last from `tab{POST}` where plan=%s and content is not null group by content",
		(plan.name,), as_dict=True)}
	rows.sort(key=lambda r: (r.name in used, used.get(r.name) or datetime.min))
	return rows[0]


def _pick_quiz(plan, t, share_type: str) -> dict | None:
	"""The quiz this plan posted least recently (never posted first), as an item."""
	qs = E.quizzes(plan.language or "en")
	if not qs:
		return None
	used = {r.title: r.last for r in frappe.db.sql(
		f"select title, max(scheduled_for) as last from `tab{POST}` where plan=%s and share_type=%s group by title",
		(plan.name, share_type), as_dict=True)}
	qs.sort(key=lambda q: (q.title in used, used.get(q.title) or datetime.min))
	return dict(E.quiz_item(qs[0], t, plan.language or "en"), type=share_type)


def _plan_post(plan, day, share_type: str | None, s) -> None:
	t = E.type_row(share_type, s) if share_type else None
	item, content, vod = None, None, None
	if t and t.source == "Social Content":
		row = _pick_content(plan, t.content_type)
		if row:
			item = dict(E.content_item(row, plan.language), type=share_type)
			content = row.name
	elif t and t.source == "Quiz":
		item = _pick_quiz(plan, t, share_type)
	if not item:  # the verse of that day (also when a type has nothing approved yet)
		item = E.verse_item(day)
		if not item:
			return
		share_type = "verse"
		vod = frappe.db.get_value("TOB Verse of the Day", {"date": getdate(day)})
	frappe.get_doc({
		"doctype": POST, "plan": plan.name, "user": plan.user, "status": "Planned", "share_type": share_type,
		"scheduled_for": _to_system(R.local_moment(day, plan.post_time), plan), "content": content, "verse_of_the_day": vod,
		"reference": item.get("reference") or "", "title": item.get("title") or "", "image_text": item.get("image_text") or "",
		"caption": E.caption_for(item, plan.language or "en", plan.personal_line or "", s=s, link=LINK),
	}).insert(ignore_permissions=True)


def _ask() -> None:
	s = E.settings()
	rows = [r[0] for r in frappe.db.sql(
		f"""select p.name from `tab{POST}` p join `tab{PLAN}` l on l.name = p.plan
		where p.status = 'Planned' and p.asked = 0 and l.ask_first = 1 and l.status = 'Active'
		and p.scheduled_for > %s and p.scheduled_for < %s""",
		(now_datetime(), now_datetime() + timedelta(days=2)))]
	from truth_of_bible.notifications.delivery import send_push

	for name in rows:
		p = frappe.get_doc(POST, name)
		plan = frappe.get_doc(PLAN, p.plan)
		local = _to_local(p.scheduled_for, plan)
		if _now_local(plan) < R.ask_moment(getdate(local), s.ask_time):
			continue
		values = {"title": p.title or "", "reference": p.reference or ""}
		send_push(plan.user, R.fill(s.ask_title or "", values), R.fill(s.ask_body or "", values),
				  route="/postForMeAsk", ref_id=p.name, notif_type="post_for_me")
		p.db_set({"asked": 1, "status": "Waiting approval"})


def _needs_you(plan, text: str) -> None:
	"""Tells the person once a day that something needs them, and shows it on the Share tab."""
	s = E.settings()
	today = getdate(_now_local(plan))
	plan.db_set("needs_you", text[:300])
	if plan.needs_you_sent_on and getdate(plan.needs_you_sent_on) == today:
		return
	from truth_of_bible.notifications.delivery import send_push

	send_push(plan.user, s.needs_you_title or "Post for me needs you", text, route="/postForMe", notif_type="post_for_me")
	plan.db_set("needs_you_sent_on", today)


def _send() -> None:
	s = E.settings()
	labels = _labels()
	limits = {p["key"]: p["limit"] for p in E.platforms(s)}
	due = frappe.get_all(POST, filters={"status": ["in", list(R.OPEN)], "scheduled_for": ["<=", now_datetime()]},
						 pluck="name", order_by="scheduled_for asc", limit=s.batch_size or 100)
	for name in due:
		p = frappe.get_doc(POST, name)
		plan = frappe.get_doc(PLAN, p.plan)
		if plan.status != "Active":
			p.db_set({"status": "Skipped", "error": "Post for me was paused or stopped"})
			continue
		if p.status == "Waiting approval" or (plan.ask_first and p.status == "Planned"):
			p.db_set({"status": "Skipped", "error": "Not posted: no answer"})
			continue
		today_start = datetime.combine(getdate(now_datetime()), datetime.min.time())
		sent_today = frappe.db.count(POST, {"user": plan.user, "status": ["in", ["Posting", "Posted", "Partly posted"]],
											"scheduled_for": [">=", today_start]})
		if sent_today >= (s.max_posts_per_day or 1):
			p.db_set({"status": "Skipped", "error": "Daily limit reached"})
			continue
		try:
			mine = {a.get("id"): a for a in S.accounts(external_id(plan))}
		except S.ServiceError:
			continue  # the service is down: try again next run
		chosen = [a for a in R.load_list(plan.accounts) if mine.get(a, {}).get("status") == "connected"]
		for a in R.load_list(plan.accounts):
			if a in mine and mine[a].get("status") != "connected":
				label = labels.get(mine[a].get("platform"), mine[a].get("platform") or "")
				_needs_you(plan, R.fill(s.needs_you_body or "", {"account": label}))
		if not chosen:
			p.db_set({"status": "Failed", "error": "No connected account"})
			continue
		if not p.media_url:
			from truth_of_bible.share import render

			url = render.server_picture(p, plan)
			if url:
				p.db_set({"media_url": url, "picture_by": "Server"})
			else:
				p.db_set({"status": "Failed", "error": "No picture: the app didn't make it"})
				_needs_you(plan, s.no_picture_body or "")
				continue
		base = (p.caption or "").replace(LINK, "{link}")
		captions = {a: R.fill(base, {"link": s.app_link or ""}, limits.get(mine[a].get("platform")) or None) for a in chosen}
		try:
			provider = S.post(R.fill(base, {"link": s.app_link or ""}), chosen, p.media_url, p.name, captions)
		except S.ServiceError as e:
			if get_datetime(p.scheduled_for) > now_datetime() - timedelta(hours=1):
				continue  # try again next run, for up to an hour
			p.db_set({"status": "Failed", "error": f"The posting service said no ({e})"})
			continue
		p.db_set({"status": "Posting", "provider_post": provider, "accounts": json.dumps(chosen), "error": None})
		if p.content:
			frappe.db.set_value(E.CONTENT, p.content, "last_posted_on", getdate(now_datetime()), update_modified=False)


def _sync() -> None:
	from truth_of_bible.xp import engine as xp

	s = E.settings()
	labels = _labels()
	for name in frappe.get_all(POST, filters={"status": "Posting"}, pluck="name", limit=s.batch_size or 100):
		p = frappe.get_doc(POST, name)
		if not p.provider_post:
			continue
		try:
			results = S.results(p.provider_post)
		except S.ServiceError:
			continue
		chosen = R.load_list(p.accounts)
		status = R.outcome(results, len(chosen))
		if not status:
			if get_datetime(p.scheduled_for) < now_datetime() - timedelta(hours=6):
				p.db_set({"status": "Failed", "error": "No answer from the posting service", "results": json.dumps(results)})
			continue
		p.db_set({"status": status, "results": json.dumps(results), "error": R.error_text(results)})
		plan = frappe.get_doc(PLAN, p.plan)
		if status != "Failed" and not p.xp_awarded:
			xp.record(p.user, "auto_post", reference=p.reference or None, once_key=p.name)
			p.db_set("xp_awarded", 1)
		failed = [r for r in results if not r.get("success") and R.needs_sign_in(r.get("error"))]
		if failed:
			try:
				mine = {a.get("id"): a for a in S.accounts(external_id(plan))}
			except S.ServiceError:
				mine = {}
			for r in failed:
				platform = (mine.get(r.get("account")) or {}).get("platform") or ""
				_needs_you(plan, R.fill(s.needs_you_body or "", {"account": labels.get(platform, platform)}))


def _end() -> None:
	"""Plans whose number of posts or last day has come, with nothing left to send, end."""
	for plan in frappe.get_all(PLAN, filters={"status": "Active", "until": ["in", ["count", "date"]]},
							   fields=["name", "until", "posts_limit", "made", "until_date", "next_on", "timezone"]):
		if frappe.db.exists(POST, {"plan": plan.name, "status": ["in", list(R.OPEN) + ["Posting"]]}):
			continue
		done = (plan.until == "count" and (plan.made or 0) >= (plan.posts_limit or 0)) or \
			(plan.until == "date" and plan.until_date and plan.next_on and getdate(plan.next_on) > getdate(plan.until_date))
		if done:
			frappe.db.set_value(PLAN, plan.name, "status", "Ended")
