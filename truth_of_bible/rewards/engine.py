"""Rewards: points earned automatically for real engagement with the Bible
app, spent on short-lived shop coupons. No manual approval anywhere — a
person can't be "approved" into points; the app's own activity earns them.

What earns points (all automatic, all capped so nothing can be farmed):

- Reading, quizzes, devotionals — awarded from the activity
  events the app already reports (analytics/activity.py calls
  `on_activity`), so there is no separate "claim" step and no way to claim
  something that didn't happen.
- Streak milestones — a daily-reading streak, celebrated at 3/7/14/30 days.
- Daily check-in, sharing the app (capped), completing the profile (once).
- Playing a Bible game or a Bible Battle (capped at 2 a day).
- Reading-plan days (capped at 2 a day) and finishing a plan.

Removed: "Placed a shop order" (20) and "Explored a prayer topic" (1) —
neither was on the Earn Points list. Points already credited for orders
are taken back by rewards.legacy.revert_points.

Deliberately NOT included: "follow on Instagram", "write a review" and
similar — they can't be verified from here, and an honour-system reward
teaches people to click through for points.

Every award goes through `_award`, whose `dedupe_key` (unique per user)
makes it idempotent: a retried request, a re-sent event or a double tap can
never pay twice.

Points can be spent two ways, both automatic:

- `redeem`: a real, global WooCommerce coupon for the Edenza shop (single
  use, short expiry, deliberately NOT tied to one email — a shopper may
  check out with a different address). Created FIRST; points are debited
  only if that succeeded, so a failure never costs anyone points.
- `convert_to_wallet`: points become wallet balance (an ERPNext Journal
  Entry crediting "User Wallet - TOB" for the user's Customer), which then
  pays for AI credits or anything else the wallet covers. The expense
  side is a configured account (`rewards_wallet_expense_account`) — never
  the Bank account the top-up flow uses, which would misstate the books.
"""

import re
import secrets
from datetime import timedelta

import frappe
import requests
from frappe.utils import add_days, flt, get_datetime, getdate, now_datetime, nowdate
from truth_of_bible import errors

_WC_BASE = "https://www.edenza.org/wp-json/wc/v3"
_TIMEOUT = 20

# code -> rule. per_day = max awards of this kind per calendar day.
RULES = {
	"daily_checkin": {"points": 1, "title": "Daily check-in", "per_day": 1},
	"read_chapter": {"points": 2, "title": "Read a Bible chapter", "per_day": 1, "event": "verse_opened"},
	"complete_quiz": {"points": 3, "title": "Completed a quiz", "per_day": 3, "event": "quiz_completed"},
	"devotional": {"points": 1, "title": "Read a devotional", "per_day": 1, "event": "devotional_viewed"},
	"share_app": {"points": 1, "title": "Shared the app", "per_day": 3},
	# Bible games + Bible Battle (games/arcade/progress.py). XP is the
	# games' own currency; these points are the small daily share.
	"play_game": {"points": 2, "title": "Played a Bible game", "per_day": 2},
	# Reading plans (api/reading_plan.py): a day ticked, a plan finished.
	"plan_day": {"points": 1, "title": "Read a reading-plan day", "per_day": 2},
	"plan_complete": {"points": 10, "title": "Finished a reading plan", "once_per_ref": True},
	"complete_profile": {"points": 2, "title": "Completed your profile", "once": True},
	# Bible School in Quiz Master Plus (bible_school/api.py webhook): a lesson, a quiz, a certificate.
	"bible_school_lesson": {"points": 1, "title": "Finished a Bible School lesson", "per_day": 3},
	"bible_school_quiz": {"points": 3, "title": "Took a Bible School quiz", "per_day": 3},
	"bible_school_certificate": {"points": 10, "title": "Earned a Bible School certificate", "once_per_ref": True},
}
_EVENT_TO_RULE = {r["event"]: code for code, r in RULES.items() if r.get("event")}

# Streak length -> bonus. A streak counts days with a check-in, a chapter
# read or a Bible game played.
STREAK_MILESTONES = ((3, 2), (7, 5), (14, 10), (30, 25))
_STREAK_REASONS = ("daily_checkin", "read_chapter", "play_game", "plan_day")

# Coupon tiers — deliberately small and short-lived. Edit here (or override
# with `rewards_tiers` in site_config.json) to change the economics.
TIERS = (
	{"id": "save10", "points": 25, "percent": 10, "valid_days": 7},
	{"id": "save20", "points": 60, "percent": 20, "valid_days": 7},
	{"id": "save35", "points": 120, "percent": 35, "valid_days": 5},
)
MAX_ACTIVE_COUPONS = 3


def tiers():
	custom = frappe.get_site_config().get("rewards_tiers")
	return custom if isinstance(custom, list) and custom else list(TIERS)


def _today():
	return getdate(nowdate())


# --- ledger ------------------------------------------------------------


def balance(user: str) -> int:
	return int(frappe.db.sql("select coalesce(sum(points), 0) from `tabTOB Reward Ledger` where user=%s", user)[0][0])


def lifetime(user: str) -> int:
	"""Points ever earned — minus any taken back (`*_reverted` rows, see
	rewards.legacy.revert_points), so a reversal lowers this too."""
	return int(
		frappe.db.sql(
			"""select coalesce(sum(case when points > 0 then points
				when reason like '%%\\_reverted' then points else 0 end), 0)
			from `tabTOB Reward Ledger` where user=%s""",
			user,
		)[0][0]
	)


def _lock_user(user: str) -> None:
	"""Serialises concurrent writes for one member (e.g. the app's verify call
	and Razorpay's webhook arriving together) so an idempotency check can't be
	raced past. Held until the request's transaction ends."""
	frappe.db.sql("select name from `tabUser` where name=%s for update", user)


def _ledger_has(doctype: str, user: str, dedupe_key: str) -> bool:
	"""Locking read: sees rows another request has just committed."""
	return bool(
		frappe.db.sql(
			f"select name from `tab{doctype}` where user=%s and dedupe_key=%s limit 1 for update",
			(user, dedupe_key),
		)
	)


def _insert_once(values: dict) -> bool:
	"""Inserts a ledger row; False if the unique (user, dedupe_key) index
	(patches/v1_0/unique_reward_ledger_dedupe) says it already exists — the
	last line of defence behind _lock_user + _ledger_has."""
	try:
		frappe.get_doc(values).insert(ignore_permissions=True)
	except (frappe.UniqueValidationError, frappe.DuplicateEntryError):
		frappe.clear_last_message()  # don't send "Duplicate entry" to the app
		return False
	return True


def _award(user: str, code: str, points: int, title: str, dedupe_key: str) -> bool:
	"""True if points were actually granted (False = already granted)."""
	_lock_user(user)
	if _ledger_has("TOB Reward Ledger", user, dedupe_key):
		return False
	return _insert_once(
		{
			"doctype": "TOB Reward Ledger",
			"user": user,
			"reason": code,
			"title": title,
			"points": points,
			"dedupe_key": dedupe_key,
		}
	)


def _award_rule(user: str, code: str, day=None, ref: str | None = None) -> int:
	"""Awards a rule's points subject to its cap. Returns points granted."""
	rule = RULES[code]
	day = day or _today()
	if rule.get("once"):
		key = code
	elif rule.get("once_per_ref"):
		key = f"{code}:{ref}"
	else:
		n = int(
			frappe.db.count("TOB Reward Ledger", {"user": user, "reason": code, "dedupe_key": ["like", f"{code}:{day}:%"]})
		)
		if n >= rule.get("per_day", 1):
			return 0
		key = f"{code}:{day}:{n + 1}"
	if not _award(user, code, rule["points"], rule["title"], key):
		return 0
	granted = rule["points"]
	if code in _STREAK_REASONS:
		granted += _award_streak_milestone(user)
	return granted


# --- streaks -----------------------------------------------------------


def _active_days(user: str) -> set:
	rows = frappe.db.sql(
		"""select distinct date(creation) from `tabTOB Reward Ledger`
		where user=%s and reason in %s and creation >= %s""",
		(user, _STREAK_REASONS, add_days(_today(), -400)),
	)
	return {getdate(r[0]) for r in rows}


def _checkin_days(user: str) -> set:
	"""Days the member specifically tapped "Check in" — unlike
	`_active_days`, this never counts reading a chapter, playing a game or
	a reading-plan day. Those legitimately extend the numeric streak (see
	`_STREAK_REASONS`'s own comment), but the week row in `overview()` sits
	directly under the "Check in +1" button and is titled "Daily check-in",
	so it must track that one specific action — otherwise reading a
	chapter alone ticks today's box while the check-in button stays fully
	active, since the member never actually checked in.
	"""
	rows = frappe.db.sql(
		"""select distinct date(creation) from `tabTOB Reward Ledger`
		where user=%s and reason='daily_checkin' and creation >= %s""",
		(user, add_days(_today(), -400)),
	)
	return {getdate(r[0]) for r in rows}


def streak(user: str) -> int:
	days = _active_days(user)
	today = _today()
	cursor = today if today in days else add_days(today, -1)
	count = 0
	while cursor in days:
		count += 1
		cursor = add_days(cursor, -1)
	return count


def _award_streak_milestone(user: str) -> int:
	current = streak(user)
	for length, bonus in STREAK_MILESTONES:
		if current == length:
			start = add_days(_today(), -(length - 1))
			if _award(user, f"streak_{length}", bonus, f"{length}-day streak bonus", f"streak_{length}:{start}"):
				return bonus
	return 0


# --- automatic earning -------------------------------------------------


def on_activity(user: str, event: str, event_time) -> None:
	"""Called for every recorded activity event (analytics/activity.py).
	Only today's events earn — a queue that flushes days late can't be used
	to back-fill points. Never raises into the activity logger."""
	code = _EVENT_TO_RULE.get(event)
	if not code:
		return
	day = getdate(event_time) if event_time else _today()
	if day != _today():
		return
	if _award_rule(user, code, day) and code in ("read_chapter", "complete_quiz"):
		_settle_referral(user)


def on_order_completed(user: str, order_id) -> None:
	"""Shop orders no longer earn points (the rule was removed). Kept so the
	WooCommerce webhook's call stays harmless."""
	return None


# --- explicit actions --------------------------------------------------


def check_in(user: str) -> dict:
	granted = _award_rule(user, "daily_checkin")
	from truth_of_bible.xp import engine as xp_engine

	xp_engine.record(user, "daily_checkin", once_key=nowdate())
	return {"granted": granted, "already": granted == 0}


def record_share(user: str) -> dict:
	return {"granted": _award_rule(user, "share_app")}


def claim_profile(user: str) -> dict:
	row = frappe.db.get_value("User", user, ["first_name", "mobile_no"], as_dict=True) or {}
	if not (row.get("first_name") and row.get("mobile_no")):
		frappe.throw(
			frappe._("Add your name and mobile number in your profile first."), frappe.ValidationError
		)
	return {"granted": _award_rule(user, "complete_profile")}


# --- wallet ------------------------------------------------------------
# The rewards wallet is its own ledger (TOB Reward Wallet Ledger) — it does
# not touch ERPNext accounts or the older wallet. It is kept in ONE base
# currency (`rewards_wallet_currency`, default INR — the Razorpay currency)
# and the app formats it, so it stays usable for every country.

_WALLET_MIN_POINTS = 20
_WALLET_PRESETS = (20, 50, 100)


def _wallet_config() -> dict:
	conf = frappe.get_site_config()
	return {
		"rate": float(conf.get("rewards_wallet_rate") or 0.5),
		"currency": conf.get("rewards_wallet_currency") or "INR",
		"enabled": conf.get("rewards_wallet_enabled", 1) not in (0, False, "0"),
	}


def wallet_balance(user: str) -> float:
	return round(
		float(frappe.db.sql("select coalesce(sum(amount), 0) from `tabTOB Reward Wallet Ledger` where user=%s", user)[0][0]),
		2,
	)


def _topup_options(country: str | None = None, user: str | None = None) -> dict:
	from truth_of_bible.rewards import topup

	return topup.options(region(country, user))


def wallet_options(user: str, bal: int, country: str | None = None) -> dict:
	cfg = _wallet_config()
	return {
		"enabled": cfg["enabled"],
		"currency": cfg["currency"],
		"rate": cfg["rate"],
		"balance": wallet_balance(user),
		"topup": _topup_options(country, user),
		"display": display_currency(country, user),
		"min_points": _WALLET_MIN_POINTS,
		"options": [
			{"points": p, "amount": round(p * cfg["rate"], 2), "affordable": bal >= p} for p in _WALLET_PRESETS
		],
	}


def convert_to_wallet(user: str, points: int) -> dict:
	cfg = _wallet_config()
	if not cfg["enabled"]:
		frappe.throw(frappe._("Wallet conversion isn't available yet."), frappe.ValidationError)
	points = int(points)
	if points < _WALLET_MIN_POINTS:
		frappe.throw(
			frappe._("Convert at least {0} points at a time.").format(_WALLET_MIN_POINTS), frappe.ValidationError
		)
	if balance(user) < points:
		frappe.throw(frappe._("You don't have enough points for that."), frappe.ValidationError)
	amount = round(points * cfg["rate"], 2)
	key = f"convert:{secrets.token_hex(6)}"
	# Points out and wallet in in one request — an error rolls both back.
	frappe.get_doc(
		{
			"doctype": "TOB Reward Ledger",
			"user": user,
			"reason": "wallet",
			"title": f"Converted to {cfg['currency']} {amount:g} wallet balance",
			"points": -points,
			"dedupe_key": key,
		}
	).insert(ignore_permissions=True)
	frappe.get_doc(
		{
			"doctype": "TOB Reward Wallet Ledger",
			"user": user,
			"kind": "CONVERT",
			"title": f"{points} points converted",
			"amount": amount,
			"dedupe_key": key,
		}
	).insert(ignore_permissions=True)
	return {"points": points, "amount": amount, "currency": cfg["currency"]}


def wallet_spend(user: str, amount: float, title: str, ref: str) -> bool:
	"""Debits the wallet (e.g. for AI usage). False if the balance can't
	cover it. Idempotent per `ref`."""
	key = f"spend:{ref}"
	_lock_user(user)
	if _ledger_has("TOB Reward Wallet Ledger", user, key):
		return True
	if wallet_balance(user) < amount:
		return False
	# Already-spent (duplicate key) also counts as paid — same as above.
	_insert_once(
		{
			"doctype": "TOB Reward Wallet Ledger",
			"user": user,
			"kind": "SPEND",
			"title": title,
			"amount": -abs(amount),
			"dedupe_key": key,
		}
	)
	return True


# --- coupons -----------------------------------------------------------


def _wc_auth():
	return frappe.get_site_config().get("woocommerce_api_auth")


def _tier(tier_id: str):
	return next((t for t in tiers() if t["id"] == tier_id), None)


def region(country: str | None, user: str | None = None) -> str:
	"""The member's country (ISO code). The device region the app reports
	wins; else an Indian mobile number; with no signal we assume India, where
	nearly all members are."""
	country = (country or "").strip().upper()
	if country:
		return country
	mobile = ((frappe.db.get_value("User", user, "mobile_no") or "") if user else "").strip()
	if mobile and not (mobile.startswith("+91") or mobile.startswith("91") or (len(mobile) == 10 and mobile.isdigit())):
		return "ZZ"  # a foreign number we can't map to a country
	return "IN"


def shop_available(country: str | None, user: str | None = None) -> bool:
	"""The Edenza shop ships in India only."""
	return region(country, user) == "IN"


# Country -> the currency amounts are DISPLAYED in. The wallet itself is always
# kept in the base currency; this only changes how it is shown.
_COUNTRY_CURRENCY = {
	"IN": "INR", "US": "USD", "GB": "GBP", "CA": "CAD", "AU": "AUD", "NZ": "NZD", "SG": "SGD", "MY": "MYR",
	"AE": "AED", "SA": "SAR", "QA": "QAR", "KW": "KWD", "OM": "OMR", "BH": "BHD", "NP": "NPR", "LK": "LKR",
	"BD": "BDT", "PK": "PKR", "ZA": "ZAR", "NG": "NGN", "KE": "KES", "GH": "GHS", "PH": "PHP", "ID": "IDR",
	"CH": "CHF", "JP": "JPY", "HK": "HKD", "TH": "THB",
}
for _c in ("DE", "FR", "IT", "ES", "NL", "BE", "AT", "IE", "PT", "FI", "GR", "LU", "SK", "SI", "EE", "LV", "LT", "MT", "CY"):
	_COUNTRY_CURRENCY[_c] = "EUR"


def fx_rate(currency: str) -> float | None:
	"""1 unit of the wallet's base currency in `currency`. A site_config
	`rewards_fx_rates` entry wins; otherwise a public daily rate cached for 12
	hours. None = unknown (the app then just shows the base currency)."""
	base = _wallet_config()["currency"]
	if currency == base:
		return 1.0
	override = (frappe.get_site_config().get("rewards_fx_rates") or {}).get(currency)
	if override:
		return float(override)
	cache = frappe.cache()
	key = f"tob_reward_fx_{base}"
	rates = cache.get_value(key)
	if not rates:
		try:
			r = requests.get(f"https://open.er-api.com/v6/latest/{base}", timeout=8)
			rates = (r.json() or {}).get("rates") if r.status_code == 200 else None
		except (requests.RequestException, ValueError):
			rates = None
		if rates:
			cache.set_value(key, rates, expires_in_sec=12 * 3600)
	rate = (rates or {}).get(currency)
	return float(rate) if rate else None


def display_currency(country: str | None, user: str | None = None) -> dict:
	base = _wallet_config()["currency"]
	currency = _COUNTRY_CURRENCY.get(region(country, user), base)
	rate = fx_rate(currency)
	if not rate:
		return {"currency": base, "rate": 1.0}
	return {"currency": currency, "rate": round(rate, 6)}


def _discount_label(t: dict) -> str:
	return f"{t['percent']}% off at Edenza"


def redeem(user: str, tier_id: str, country: str | None = None) -> dict:
	if not shop_available(country, user):
		frappe.throw(
			frappe._("Shop coupons are for members in India. Convert your points to wallet balance instead."),
			frappe.ValidationError,
		)
	tier = _tier(tier_id)
	if not tier:
		frappe.throw(frappe._("That reward isn't available."), frappe.ValidationError)
	# A double tap sends two redeems at once; without the lock both pass the
	# balance and active-coupon checks below and each creates a shop coupon.
	# The second request now waits, then sees the first one's spend.
	_lock_user(user)
	if balance(user) < tier["points"]:
		frappe.throw(
			frappe._("You need {0} more points for this.").format(tier["points"] - balance(user)),
			frappe.ValidationError,
		)
	_expire_stale(user)
	active = frappe.db.count("TOB Reward Coupon", {"user": user, "status": "ACTIVE", "kind": ["!=", "CASH"]})
	if active >= MAX_ACTIVE_COUPONS:
		frappe.throw(
			frappe._("You already have {0} unused coupons — use one before getting another.").format(active),
			frappe.ValidationError,
		)
	auth = _wc_auth()
	if not auth:
		frappe.throw(
			frappe._("Coupons aren't available right now. Please try again later."), frappe.ValidationError
		)

	code = "TOB" + "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(7))
	expires = (now_datetime() + timedelta(days=tier["valid_days"])).replace(hour=23, minute=59, second=0, microsecond=0)
	try:
		response = requests.post(
			f"{_WC_BASE}/coupons",
			headers={"Authorization": auth},
			json={
				"code": code,
				"discount_type": "percent",
				"amount": str(tier["percent"]),
				"date_expires": expires.strftime("%Y-%m-%dT%H:%M:%S"),
				"individual_use": True,
				"usage_limit": 1,
				"usage_limit_per_user": 1,
				"description": f"Truth of Bible rewards — {tier['points']} points ({user})",
			},
			timeout=_TIMEOUT,
		)
	except requests.RequestException:
		errors.log_error(title="Rewards: coupon request failed", message=frappe.get_traceback())
		frappe.throw(frappe._("Couldn't create your coupon right now. No points were spent."), frappe.ValidationError)
	if response.status_code not in (200, 201):
		errors.log_error(
			title="Rewards: coupon rejected by the shop",
			message=f"HTTP {response.status_code}: {response.text[:1500]}",
		)
		frappe.throw(frappe._("Couldn't create your coupon right now. No points were spent."), frappe.ValidationError)

	# The coupon exists — now, and only now, take the points.
	frappe.get_doc(
		{
			"doctype": "TOB Reward Ledger",
			"user": user,
			"reason": "redeem",
			"title": f"Redeemed for {tier['percent']}% off coupon",
			"points": -tier["points"],
			"dedupe_key": f"redeem:{code}",
		}
	).insert(ignore_permissions=True)
	doc = frappe.get_doc(
		{
			"doctype": "TOB Reward Coupon",
			"user": user,
			"code": code,
			"tier": tier["id"],
			"title": f"{tier['percent']}% off",
			"discount_label": _discount_label(tier),
			"points_spent": tier["points"],
			"expires_on": expires,
			"status": "ACTIVE",
			"wc_coupon_id": str((response.json() or {}).get("id") or ""),
		}
	)
	doc.insert(ignore_permissions=True)
	return _coupon_row(doc.as_dict())


def _expire_stale(user: str) -> None:
	frappe.db.sql(
		"update `tabTOB Reward Coupon` set status='EXPIRED' where user=%s and status='ACTIVE' and expires_on < %s",
		(user, now_datetime()),
	)


def _sync_used(user: str) -> None:
	"""Marks coupons the shop reports as used. Cached 10 minutes per coupon —
	this runs when the screen opens, and WooCommerce shouldn't be hit on
	every visit."""
	auth = _wc_auth()
	if not auth:
		return
	for c in frappe.get_all(
		"TOB Reward Coupon",
		filters={"user": user, "status": "ACTIVE", "kind": ["!=", "CASH"]},
		fields=["name", "code"],
	):
		key = f"tob_reward_coupon_checked_{c.code}"
		if frappe.cache().get_value(key):
			continue
		try:
			r = requests.get(
				f"{_WC_BASE}/coupons", headers={"Authorization": auth}, params={"code": c.code}, timeout=_TIMEOUT
			)
			if r.status_code == 200 and r.json() and int(r.json()[0].get("usage_count") or 0) > 0:
				frappe.db.set_value("TOB Reward Coupon", c.name, "status", "USED")
			frappe.cache().set_value(key, 1, expires_in_sec=600)
		except requests.RequestException:
			continue


_COUPON_FIELDS = ["code", "title", "discount_label", "status", "expires_on", "kind", "amount", "used_on", "creation", "points_spent"]


def _coupon_row(c) -> dict:
	expires = get_datetime(c.get("expires_on")) if c.get("expires_on") else None
	days_left = max(0, (expires - now_datetime()).days) if expires else 0
	return {
		"code": c.get("code"),
		"title": c.get("title"),
		"discount_label": c.get("discount_label"),
		"status": c.get("status"),
		"expires_on": str(expires) if expires else None,
		"days_left": days_left,
		# SHOP = Edenza discount coupon; CASH = old-system cash reward.
		"kind": c.get("kind") or "SHOP",
		"amount": flt(c.get("amount")),
		"used_on": str(c.get("used_on")) if c.get("used_on") else None,
		"points": int(c.get("points_spent") or 0),
		"created_on": str(c.get("creation")) if c.get("creation") else None,
	}


def all_coupons(user: str) -> list:
	"""Every coupon the member has — Edenza coupons and copied old cash
	rewards — for the My Coupons screen (the overview only carries the
	latest Edenza ones)."""
	_expire_stale(user)
	_sync_used(user)
	rows = frappe.get_all(
		"TOB Reward Coupon", filters={"user": user}, fields=_COUPON_FIELDS, order_by="creation desc", limit_page_length=0
	)
	coupons = [_coupon_row(c) for c in rows]
	# Unredeemed Sunday School points, as a card the member can redeem.
	from truth_of_bible.sunday_school import engine as sunday_school

	ss_card = sunday_school.available_points_card(user)
	return ([ss_card] if ss_card else []) + coupons


def redeem_cash_coupon(user: str, code: str) -> dict:
	"""Adds a still-available old cash reward to the rewards wallet, once.
	Also marks the original Customer Coupon redeemed so the old flow can't
	pay it out a second time."""
	_lock_user(user)
	c = frappe.db.get_value(
		"TOB Reward Coupon",
		{"user": user, "code": code, "kind": "CASH"},
		["name", "status", "amount", "expires_on", "legacy_coupon", "title"],
		as_dict=True,
		for_update=True,
	)
	if not c:
		frappe.throw(frappe._("That reward isn't yours."), frappe.ValidationError)
	if c.status != "ACTIVE":
		frappe.throw(frappe._("That reward has already been used or has expired."), frappe.ValidationError)
	if c.expires_on and get_datetime(c.expires_on) < now_datetime():
		frappe.db.set_value("TOB Reward Coupon", c.name, "status", "EXPIRED")
		frappe.throw(frappe._("That reward has expired."), frappe.ValidationError)
	if c.legacy_coupon and frappe.db.get_value("Customer Coupon", c.legacy_coupon, "status") != "Available":
		frappe.db.set_value("TOB Reward Coupon", c.name, "status", "USED")
		frappe.throw(frappe._("That reward has already been redeemed."), frappe.ValidationError)

	amount = flt(c.amount)
	_insert_once(
		{
			"doctype": "TOB Reward Wallet Ledger",
			"user": user,
			"kind": "ADJUST",
			"title": f"Cash reward {code}",
			"amount": amount,
			"dedupe_key": f"cash:{code}",
		}
	)
	now = now_datetime()
	frappe.db.set_value("TOB Reward Coupon", c.name, {"status": "USED", "used_on": now})
	if c.legacy_coupon:
		frappe.db.set_value("Customer Coupon", c.legacy_coupon, {"status": "Redeemed", "redeemed_on": now})
	return {"amount": amount, "balance": wallet_balance(user)}


# --- referrals ----------------------------------------------------------
# Self-contained (TOB Reward Profile / TOB Reward Referral); the older
# Referral Profile data is left untouched. Entering a code earns nothing by
# itself — the referral stays PENDING until the friend really starts reading,
# so throwaway accounts can't farm points.

REFERRER_POINTS = 5
FRIEND_POINTS = 2
REFERRER_MONTHLY_CAP = 20  # rewarded friends per calendar month
REFERRAL_MILESTONES = ((3, 5), (10, 15), (25, 40))  # rewarded friends -> bonus
_CLAIM_WINDOW_DAYS = 30  # only fairly new accounts can enter a code
_REFEREE_MIN_DAYS = 2  # a friend must be genuinely active on this many different days
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def referral_code(user: str) -> str:
	code = frappe.db.get_value("TOB Reward Profile", {"user": user}, "referral_code")
	if code:
		return code
	for _ in range(8):
		code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(6))
		if not frappe.db.exists("TOB Reward Profile", {"referral_code": code}):
			frappe.get_doc({"doctype": "TOB Reward Profile", "user": user, "referral_code": code}).insert(
				ignore_permissions=True
			)
			return code
	frappe.throw(frappe._("Couldn't create your invite code. Please try again."), frappe.ValidationError)


def claim_referral(user: str, code: str) -> dict:
	code = (code or "").strip().upper()
	if not code:
		frappe.throw(frappe._("Enter your friend's invite code."), frappe.ValidationError)
	if frappe.db.exists("TOB Reward Referral", {"referee": user}):
		frappe.throw(frappe._("You've already used an invite code."), frappe.ValidationError)
	referrer = frappe.db.get_value("TOB Reward Profile", {"referral_code": code}, "user")
	if not referrer:
		frappe.throw(frappe._("That invite code isn't valid."), frappe.ValidationError)
	if referrer == user:
		frappe.throw(frappe._("You can't use your own code."), frappe.ValidationError)
	created = frappe.db.get_value("User", user, "creation")
	if created and (now_datetime() - get_datetime(created)).days > _CLAIM_WINDOW_DAYS:
		frappe.throw(frappe._("Invite codes are for new members (first 30 days)."), frappe.ValidationError)
	frappe.get_doc(
		{"doctype": "TOB Reward Referral", "referrer": referrer, "referee": user, "code": code, "status": "PENDING"}
	).insert(ignore_permissions=True)
	# If they've already been reading, pay out right away.
	return {"accepted": True, "friend_points": _settle_referral(user)}


def _settle_referral(user: str) -> int:
	"""Pays out a PENDING referral once the friend shows real activity.
	Returns the points the friend received (0 if nothing settled)."""
	row = frappe.db.get_value(
		"TOB Reward Referral", {"referee": user, "status": "PENDING"}, ["name", "referrer"], as_dict=True
	)
	if not row:
		return 0
	# Real activity = a chapter read or quiz done (not just a check-in tap).
	if not frappe.db.exists("TOB Reward Ledger", {"user": user, "reason": ["in", ["read_chapter", "complete_quiz"]]}):
		return 0
	# One quick session isn't enough — several throwaway accounts would each
	# do that. The friend has to come back on a second day.
	active_days = frappe.db.sql(
		"""select count(distinct date(creation)) from `tabTOB Reward Ledger`
		where user=%s and reason in ('daily_checkin', 'read_chapter', 'complete_quiz')""",
		user,
	)[0][0]
	if int(active_days or 0) < _REFEREE_MIN_DAYS:
		return 0
	month_start = getdate(nowdate()).replace(day=1)
	rewarded_this_month = frappe.db.count(
		"TOB Reward Referral", {"referrer": row.referrer, "status": "REWARDED", "rewarded_at": [">=", month_start]}
	)
	if rewarded_this_month >= REFERRER_MONTHLY_CAP:
		frappe.db.set_value("TOB Reward Referral", row.name, "status", "CAPPED")
	else:
		frappe.db.set_value("TOB Reward Referral", row.name, {"status": "REWARDED", "rewarded_at": now_datetime()})
		_award(row.referrer, "referral", REFERRER_POINTS, "A friend you invited started reading", f"referral:{user}")
		from truth_of_bible.xp import engine as xp_engine

		xp_engine.record(row.referrer, "friend_joined", once_key=f"friend:{user}")
		total = frappe.db.count("TOB Reward Referral", {"referrer": row.referrer, "status": "REWARDED"})
		for friends, bonus in REFERRAL_MILESTONES:
			if total == friends:
				_award(row.referrer, f"referral_{friends}", bonus, f"{friends} friends joined — bonus", f"referral_ms:{friends}")
	granted = _award(user, "referral_welcome", FRIEND_POINTS, "Welcome bonus — invited by a friend", "referral_welcome")
	return FRIEND_POINTS if granted else 0


def referral_code_exists(code) -> bool:
	code = str(code or "").strip().upper()
	if not re.fullmatch(r"[A-Z0-9]{4,20}", code):
		return False
	return bool(frappe.db.exists("TOB Reward Profile", {"referral_code": code}))


def referral_overview(user: str) -> dict:
	code = referral_code(user)
	rewarded = frappe.db.count("TOB Reward Referral", {"referrer": user, "status": ["in", ["REWARDED", "CAPPED"]]})
	pending = frappe.db.count("TOB Reward Referral", {"referrer": user, "status": "PENDING"})
	earned = int(
		frappe.db.sql(
			"select coalesce(sum(points),0) from `tabTOB Reward Ledger` where user=%s and reason like 'referral%%'",
			user,
		)[0][0]
	)
	upcoming = next(((f, b) for f, b in REFERRAL_MILESTONES if f > rewarded), None)
	used_code = bool(frappe.db.exists("TOB Reward Referral", {"referee": user}))
	package = frappe.get_site_config().get("play_package") or "in.bizzui.truthofbible"
	invite_link = f"https://play.google.com/store/apps/details?id={package}&referrer=ref_{code}"
	tiers = [
		{"kind": "referrer", "title": f"+{REFERRER_POINTS} points per friend",
		 "subtitle": "Each friend who joins with your code and starts reading.", "reached": False},
		{"kind": "friend", "title": f"+{FRIEND_POINTS} points for your friend",
		 "subtitle": "A welcome bonus once they start reading.", "reached": False},
	] + [
		{"kind": "milestone", "title": f"{f} friends → +{b} bonus",
		 "subtitle": "Unlocked" if rewarded >= f else "Keep inviting to unlock", "reached": rewarded >= f}
		for f, b in REFERRAL_MILESTONES
	]
	rules = [
		f"A friend counts once they read or take a quiz on {_REFEREE_MIN_DAYS} different days — signing up alone earns nothing.",
		f"Codes can be entered in the first {_CLAIM_WINDOW_DAYS} days of a new account.",
		f"Up to {REFERRER_MONTHLY_CAP} rewarded friends per month.",
	]
	return {
		"invite_link": invite_link,
		"share_message": (
			"Join me on the Truth of Bible app — daily verses, quizzes and a community that grows in faith "
			f"together. Install with my link and my code {code} is applied automatically:\n{invite_link}"
		),
		"summary": (
			f"You get {REFERRER_POINTS} points, they get {FRIEND_POINTS} — once they start reading. "
			"Your code is applied automatically when they install from your link."
		),
		"headline": f"{rewarded} friend{'' if rewarded == 1 else 's'} joined",
		"progress_text": (
			f"{upcoming[0] - rewarded} more for +{upcoming[1]} bonus points at {upcoming[0]} friends."
			if upcoming else "You've unlocked every milestone. Thank you for spreading the word!"
		),
		"tiers": tiers,
		"rules": rules,
		"code": code,
		"friends_rewarded": rewarded,
		"friends_pending": pending,
		"points_earned": earned,
		"per_friend": REFERRER_POINTS,
		"friend_gets": FRIEND_POINTS,
		"can_enter_code": not used_code,
		"next_milestone": (
			{"friends": upcoming[0], "bonus": upcoming[1], "remaining": upcoming[0] - rewarded} if upcoming else None
		),
		"milestones": [{"friends": f, "bonus": b, "reached": rewarded >= f} for f, b in REFERRAL_MILESTONES],
	}


# --- the screen's data -------------------------------------------------


def overview(user: str, country: str | None = None) -> dict:
	_expire_stale(user)
	_sync_used(user)
	bal = balance(user)
	checkin_days = _checkin_days(user)
	today = _today()
	# Monday-anchored calendar week containing `today` — NOT a rolling
	# trailing 7-day window. A rolling window straddles two different
	# calendar weeks on every day except Sunday, so an early slot in the
	# row (e.g. "Saturday") could actually be LAST week's Saturday — a day
	# that genuinely happened and was checked in — rendered in a row that
	# otherwise reads as "this week, in progress so far". With no date
	# shown next to the letter, that's indistinguishable from "a day later
	# this week is already marked done before it happened". Anchoring to
	# Monday instead guarantees every day after `today` in the row is a
	# real future date, which can never be in `days` (nobody can check in
	# before the day arrives) — so it's always correctly empty, and the
	# row cleanly resets at the start of each new week.
	monday = add_days(today, -today.weekday())
	week = []
	for i in range(7):
		d = add_days(monday, i)
		week.append({"date": str(d), "label": d.strftime("%a")[0], "done": d in checkin_days, "today": d == today})

	def count_today(code):
		return int(
			frappe.db.count("TOB Reward Ledger", {"user": user, "reason": code, "dedupe_key": ["like", f"{code}:{today}:%"]})
		)

	profile_done = bool(frappe.db.exists("TOB Reward Ledger", {"user": user, "dedupe_key": "complete_profile"}))
	goals = [
		{"key": "daily_checkin", "title": "Daily check-in", "subtitle": "Tap to check in", "points": 1,
		 "done": count_today("daily_checkin") >= 1, "kind": "action", "progress": None},
		{"key": "read_chapter", "title": "Read a Bible chapter", "subtitle": "Counts automatically", "points": 2,
		 "done": count_today("read_chapter") >= 1, "kind": "auto", "progress": None},
		{"key": "complete_quiz", "title": "Complete a quiz", "subtitle": "Up to 3 a day", "points": 3,
		 "done": count_today("complete_quiz") >= 3, "kind": "auto", "progress": f"{count_today('complete_quiz')}/3"},
		{"key": "devotional", "title": "Read a devotional", "subtitle": "Counts automatically", "points": 1,
		 "done": count_today("devotional") >= 1, "kind": "auto", "progress": None},
		{"key": "play_game", "title": "Play a Bible game", "subtitle": "Up to 2 a day", "points": 2,
		 "done": count_today("play_game") >= 2, "kind": "auto", "progress": f"{count_today('play_game')}/2"},
		{"key": "share_app", "title": "Share the app", "subtitle": "Up to 3 a day", "points": 1,
		 "done": count_today("share_app") >= 3, "kind": "action", "progress": f"{count_today('share_app')}/3"},
	]
	if not profile_done:
		goals.append({"key": "complete_profile", "title": "Complete your profile", "subtitle": "One time",
			"points": 2, "done": False, "kind": "action", "progress": None})

	current = streak(user)
	milestones = [{"days": d, "points": p, "reached": current >= d} for d, p in STREAK_MILESTONES]

	tier_rows = []
	for t in tiers():
		tier_rows.append({
			"id": t["id"],
			"points": t["points"],
			"discount_label": _discount_label(t),
			"percent": t["percent"],
			"valid_days": t["valid_days"],
			"affordable": bal >= t["points"],
			"points_needed": max(0, t["points"] - bal),
		})
	next_tier = next((t for t in tier_rows if not t["affordable"]), None)

	coupons = frappe.get_all(
		"TOB Reward Coupon",
		filters={"user": user, "kind": ["!=", "CASH"]},
		fields=_COUPON_FIELDS,
		order_by="creation desc",
		limit_page_length=10,
	)
	history = frappe.get_all(
		"TOB Reward Ledger",
		filters={"user": user},
		fields=["title", "points", "creation"],
		order_by="creation desc",
		limit_page_length=15,
	)
	return {
		"balance": bal,
		"lifetime": lifetime(user),
		"streak": {
			"current": current,
			"checked_in_today": count_today("daily_checkin") >= 1,
			"week": week,
		},
		"goals": goals,
		"milestones": milestones,
		"shop_available": shop_available(country, user),
		"tiers": tier_rows,
		"next_tier": next_tier,
		"wallet": wallet_options(user, bal, country),
		"referral": referral_overview(user),
		"coupons": [_coupon_row(c) for c in coupons],
		"history": [{"title": h.title, "points": h.points, "when": str(h.creation)} for h in history],
	}
