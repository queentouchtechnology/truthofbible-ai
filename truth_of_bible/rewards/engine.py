"""Rewards: Faith Points and shop coupons.

Every app activity earns XP only (truth_of_bible/xp). Faith Points come from:

- Turning today's XP in (`convert_xp`): after today's check-in and all of today's missions, every
  "XP for 1 Faith Point" of today's XP makes one point. Leftover XP waits for more XP the same day.
- The streak bonus, inviting friends, and completing the profile once.

Faith Points buy percentage coupons for the shop (`redeem`). A coupon's price is its % off divided by
"% Off for 1 Faith Point", rounded up. Admins can also give percentage, fixed cart or fixed product
coupons to anyone (rewards/offers.py, TOB Coupon Offer).

Points no longer turn into wallet money: the wallet holds only real money paid in (AI credits, donations).

Every number is in TOB Rewards Settings (rewards/config.py), also editable in the app's admin screens.
Every award goes through `_award`, whose `dedupe_key` (unique per user) makes it pay once.
"""

import re
import secrets
from datetime import timedelta

import frappe
import requests
from frappe.utils import add_days, flt, get_datetime, getdate, now_datetime, nowdate
from truth_of_bible import errors

_TIMEOUT = 20

# Only these still pay points; every other activity earns XP only. daily_checkin writes a 0-point row that
# marks the day (week row and streak).
_POINT_RULES = {"daily_checkin", "complete_profile"}
_TITLES = {"daily_checkin": "Daily check-in", "complete_profile": "Completed your profile"}
# Older rows that still count toward a streak, from before Faith Points.
_STREAK_REASONS = ("daily_checkin", "read_chapter", "play_game", "plan_day")


def cfg() -> dict:
	from truth_of_bible.rewards import config

	return config.cfg()


def tiers():
	return cfg()["tiers"]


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
	"""Points for the few rules that still pay them. Activities (reading, quizzes, games, plans, Bible School,
	sharing) earn XP only, so for them this returns 0 and writes nothing; callers stay unchanged."""
	if code not in _POINT_RULES:
		return 0
	day = day or _today()
	if code == "complete_profile":
		points = cfg()["profile_points"]
		if points <= 0 or not _award(user, code, points, _TITLES[code], code):
			return 0
		return points
	# daily_checkin: one 0-point row a day.
	if not _award(user, code, 0, _TITLES[code], f"{code}:{day}:1"):
		return 0
	return 0


def _checked_in(user: str, day=None) -> bool:
	return bool(frappe.db.exists("TOB Reward Ledger", {"user": user, "dedupe_key": f"daily_checkin:{day or _today()}:1"}))


# --- streaks -----------------------------------------------------------


def _active_days(user: str) -> set:
	"""Days with a check-in or any XP earned (plus older reading/game point rows)."""
	since = add_days(_today(), -400)
	rows = frappe.db.sql(
		"""select distinct date(creation) from `tabTOB Reward Ledger`
		where user=%s and reason in %s and creation >= %s""",
		(user, _STREAK_REASONS, since),
	)
	xp_rows = frappe.db.sql(
		"""select distinct date(creation) from `tabTOB Game XP Ledger` where user=%s and xp > 0 and creation >= %s and coalesce(category, '') != 'Gate game'""",
		(user, since),
	)
	return {getdate(r[0]) for r in rows} | {getdate(r[0]) for r in xp_rows}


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
	"""Every bonus this streak has reached, once a streak. Only on a day that counts: before that, the streak is still
	yesterday's and would look like one that began a day later."""
	from truth_of_bible.xp.rules import streak_bonuses

	if _today() not in _active_days(user):
		return 0
	current, given = streak(user), 0
	start = add_days(_today(), -(current - 1))
	for length, bonus in streak_bonuses(current, cfg()["streak"]):
		code = f"streak_{length}"
		if frappe.db.exists("TOB Reward Ledger", {"user": user, "reason": code, "creation": [">=", start]}):
			continue
		if _award(user, code, bonus, f"{length}-day streak bonus", f"{code}:{start}"):
			given += bonus
	return given


# --- automatic earning -------------------------------------------------


def on_activity(user: str, event: str, event_time) -> None:
	"""Called for every recorded activity event (analytics/activity.py). Activities earn XP only; this just
	checks a pending friend invite and the streak bonus. Never raises into the activity logger."""
	if event not in ("verse_opened", "quiz_completed", "devotional_viewed"):
		return
	day = getdate(event_time) if event_time else _today()
	if day != _today():
		return
	# Once a day is enough: the streak and an invite only change by the day.
	key = f"tob_rewards_active:{user}:{day}"
	if frappe.cache().get_value(key) or _today() not in _active_days(user):
		return
	frappe.cache().set_value(key, 1, expires_in_sec=26 * 3600)
	_settle_referral(user)
	_award_streak_milestone(user)


def on_order_completed(user: str, order_id) -> None:
	"""Shop orders no longer earn points (the rule was removed). Kept so the
	WooCommerce webhook's call stays harmless."""
	return None


# --- explicit actions --------------------------------------------------


def check_in(user: str) -> dict:
	"""Marks today (week row + streak) and gives the check-in XP (TOB XP Rule daily_checkin). No points: the
	check-in is what lets today's XP be turned into Faith Points."""
	already = _checked_in(user)
	if not already:
		_award_rule(user, "daily_checkin")
	from truth_of_bible.xp import engine as xp_engine

	xp = xp_engine.record(user, "daily_checkin", once_key=nowdate())
	xp_engine.give_badges(user)
	bonus = _award_streak_milestone(user)
	_settle_referral(user)
	return {"granted": bonus, "xp": xp, "already": already}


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

def _wallet_config() -> dict:
	conf = frappe.get_site_config()
	return {
		"rate": float(conf.get("rewards_wallet_rate") or 0.5),
		"currency": conf.get("rewards_wallet_currency") or "INR",
		# Points never turn into wallet money any more; the wallet takes only real payments.
		"enabled": False,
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
		"min_points": 0,
		"options": [],
	}


def convert_to_wallet(user: str, points: int) -> dict:
	"""Switched off: the wallet holds only real money (AI credits, donations). Faith Points buy coupons."""
	frappe.throw(
		frappe._("Faith Points can't be turned into wallet money. Use them for coupons instead."), frappe.ValidationError
	)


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


def wc_base() -> str:
	from truth_of_bible.rewards import config

	return config.wc_base()


def new_code(prefix: str = "") -> str:
	return (prefix or "") + "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(7))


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
	"""Shop coupons only where the shop delivers (TOB Rewards Settings → Shop Countries; empty = everywhere)."""
	countries = cfg()["shop_countries"]
	return not countries or region(country, user) in countries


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
	shop = cfg()["shop_name"]
	return f"{t['percent']:g}% off" + (f" at {shop}" if shop else "")


def redeem(user: str, tier_id: str, country: str | None = None) -> dict:
	c = cfg()
	if not c["on"]:
		frappe.throw(frappe._("Coupons are paused right now."), frappe.ValidationError)
	if not shop_available(country, user):
		frappe.throw(frappe._("Shop coupons aren't available in your country yet."), frappe.ValidationError)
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
	if c["max_active"] and active >= c["max_active"]:
		frappe.throw(
			frappe._("You already have {0} unused coupons — use one before getting another.").format(active),
			frappe.ValidationError,
		)
	auth = _wc_auth()
	if not auth or not wc_base():
		frappe.throw(
			frappe._("Coupons aren't available right now. Please try again later."), frappe.ValidationError
		)

	code = new_code(c["code_prefix"])
	expires = (now_datetime() + timedelta(days=tier["valid_days"])).replace(hour=23, minute=59, second=0, microsecond=0)
	try:
		response = requests.post(
			f"{wc_base()}/coupons",
			headers={"Authorization": auth},
			json={
				"code": code,
				"discount_type": "percent",
				"amount": f"{tier['percent']:g}",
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
			"title": f"Redeemed for {tier['percent']:g}% off coupon",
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
			"title": f"{tier['percent']:g}% off",
			"discount_type": "Percentage",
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
	if not auth or not wc_base():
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
				f"{wc_base()}/coupons", headers={"Authorization": auth}, params={"code": c.code}, timeout=_TIMEOUT
			)
			if r.status_code == 200 and r.json() and int(r.json()[0].get("usage_count") or 0) > 0:
				frappe.db.set_value("TOB Reward Coupon", c.name, "status", "USED")
				frappe.local.flags.commit = True  # also when asked with GET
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
	coupons = offer_coupons(user) + [_coupon_row(c) for c in rows]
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

# The numbers (points, monthly cap, code window, active days, extra bonuses) are in TOB Rewards Settings.
_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def referral_code(user: str) -> str:
	code = frappe.db.get_value("TOB Reward Profile", {"user": user}, "referral_code")
	if code:
		return code
	_lock_user(user)
	found = frappe.db.sql("select referral_code from `tabTOB Reward Profile` where user=%s for update", user)
	if found and found[0][0]:
		return found[0][0]
	for _ in range(8):
		code = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(6))
		if not frappe.db.exists("TOB Reward Profile", {"referral_code": code}):
			frappe.get_doc({"doctype": "TOB Reward Profile", "user": user, "referral_code": code}).insert(
				ignore_permissions=True
			)
			# The screens ask with GET, which otherwise saves nothing: the member would share a code nobody can use.
			frappe.local.flags.commit = True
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
	window = cfg()["claim_window_days"]
	if window and created and (now_datetime() - get_datetime(created)).days > window:
		frappe.throw(frappe._("Invite codes are for new members (first {0} days).").format(window), frappe.ValidationError)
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
	c = cfg()
	# Real activity = XP earned from something other than the check-in tap, on enough different days, so
	# throwaway accounts can't farm invites.
	active_days = frappe.db.sql(
		"""select count(distinct date(creation)) from `tabTOB Game XP Ledger`
		where user=%s and xp > 0 and coalesce(source, '') != 'daily_checkin' and coalesce(category, '') != 'Gate game'""",
		user,
	)[0][0]
	if int(active_days or 0) < max(1, c["referee_min_days"]):
		return 0
	month_start = getdate(nowdate()).replace(day=1)
	rewarded_this_month = frappe.db.count(
		"TOB Reward Referral", {"referrer": row.referrer, "status": "REWARDED", "rewarded_at": [">=", month_start]}
	)
	if c["referrer_monthly_cap"] and rewarded_this_month >= c["referrer_monthly_cap"]:
		frappe.db.set_value("TOB Reward Referral", row.name, "status", "CAPPED")
	else:
		frappe.db.set_value("TOB Reward Referral", row.name, {"status": "REWARDED", "rewarded_at": now_datetime()})
		if c["referrer_points"]:
			_award(row.referrer, "referral", c["referrer_points"], "A friend you invited started reading", f"referral:{user}")
		from truth_of_bible.xp import engine as xp_engine

		xp_engine.record(row.referrer, "friend_joined", once_key=f"friend:{user}")
		total = frappe.db.count("TOB Reward Referral", {"referrer": row.referrer, "status": "REWARDED"})
		for friends, bonus in c["referral_bonus"]:
			if total == friends and bonus:
				_award(row.referrer, f"referral_{friends}", bonus, f"{friends} friends joined — bonus", f"referral_ms:{friends}")
	if not c["friend_points"]:
		return 0
	granted = _award(user, "referral_welcome", c["friend_points"], "Welcome bonus — invited by a friend", "referral_welcome")
	return c["friend_points"] if granted else 0


def referral_code_exists(code) -> bool:
	code = str(code or "").strip().upper()
	if not re.fullmatch(r"[A-Z0-9]{4,20}", code):
		return False
	return bool(frappe.db.exists("TOB Reward Profile", {"referral_code": code}))


def referral_overview(user: str) -> dict:
	c = cfg()
	REFERRER_POINTS, FRIEND_POINTS, REFERRAL_MILESTONES = c["referrer_points"], c["friend_points"], c["referral_bonus"]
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
		{"kind": "referrer", "title": f"+{REFERRER_POINTS} Faith Points per friend",
		 "subtitle": "Each friend who joins with your code and starts reading.", "reached": False},
		{"kind": "friend", "title": f"+{FRIEND_POINTS} Faith Points for your friend",
		 "subtitle": "A welcome bonus once they start reading.", "reached": False},
	] + [
		{"kind": "milestone", "title": f"{f} friends → +{b} bonus",
		 "subtitle": "Unlocked" if rewarded >= f else "Keep inviting to unlock", "reached": rewarded >= f}
		for f, b in REFERRAL_MILESTONES
	]
	rules = [
		f"A friend counts once they earn XP on {max(1, c['referee_min_days'])} different days — signing up alone earns nothing.",
		f"Codes can be entered in the first {c['claim_window_days']} days of a new account.",
		f"Up to {c['referrer_monthly_cap']} rewarded friends per month.",
	]
	return {
		"invite_link": invite_link,
		"share_message": (
			"Join me on the Truth of Bible app — daily verses, quizzes and a community that grows in faith "
			f"together. Install with my link and my code {code} is applied automatically:\n{invite_link}"
		),
		"summary": (
			f"You get {REFERRER_POINTS} Faith Points, they get {FRIEND_POINTS} — once they start using the app. "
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


# --- Faith Points from XP ------------------------------------------------


def _xp_today(user: str) -> int:
	return int(frappe.db.sql(
		"""select coalesce(sum(xp), 0) from `tabTOB Game XP Ledger` where user=%s and creation >= %s
		and coalesce(category, '') != 'Gate game'""", (user, _today())
	)[0][0] or 0)


def _xp_turned_in(user: str) -> tuple:
	"""(XP already turned in today, points made from it, times)."""
	row = frappe.db.sql(
		"""select coalesce(sum(xp_used), 0), coalesce(sum(points), 0), count(*) from `tabTOB Reward Ledger`
		where user=%s and reason='xp_convert' and dedupe_key like %s""",
		(user, f"xp_convert:{_today()}:%"),
	)[0]
	return int(row[0] or 0), int(row[1] or 0), int(row[2] or 0)


def today_xp(user: str, language: str = "en") -> dict:
	"""The Rewards screen's "Today's XP" card: what can be turned into Faith Points now, and what is still needed."""
	from truth_of_bible.xp import engine as xp_engine

	c = cfg()
	per = c["xp_per_point"]
	earned = _xp_today(user)
	used, made, _ = _xp_turned_in(user)
	left = max(0, earned - used)
	checked = _checked_in(user)
	rows = (xp_engine.missions(user, language, award=False) or {}).get("missions") or []
	done = sum(1 for r in rows if r["done"])
	missions_ok = not rows or done == len(rows)
	held = user in xp_engine.held_users()
	ready = left // per if per > 0 else 0
	needs = []
	if c["needs_checkin"] and not checked:
		needs.append("checkin")
	if c["needs_missions"] and not missions_ok:
		needs.append("missions")
	if not c["on"] or per <= 0:
		state, note = "off", "Turning XP into Faith Points is paused right now."
	elif held:
		state, note = "held", "Your XP is being checked. You can turn it in once that's done."
	elif needs == ["checkin"]:
		state, note = "locked", "Check in today to turn today's XP into Faith Points."
	elif needs == ["missions"]:
		state, note = "locked", "Finish today's missions to turn today's XP into Faith Points."
	elif needs:
		state, note = "locked", "Check in and finish today's missions to turn today's XP into Faith Points."
	elif ready:
		state, note = "ready", f"{ready * per} XP makes {ready} Faith Point{'' if ready == 1 else 's'}."
	else:
		state, note = "wait", f"Earn {per - left % per} more XP for the next Faith Point."
	return {
		"state": state, "note": note, "xp_today": earned, "xp_turned_in": used, "points_today": made,
		"xp_left": left, "xp_per_point": per, "points_ready": int(ready) if state == "ready" else 0,
		"xp_to_next": (per - left % per) if per > 0 else 0,
		"checked_in": checked, "needs": needs, "needs_checkin": c["needs_checkin"], "needs_missions": c["needs_missions"],
		"missions_done": done, "missions_total": len(rows),
		"missions_left": [r["title"] for r in rows if not r["done"]],
	}


def convert_xp(user: str, language: str = "en") -> dict:
	"""Turns today's XP into Faith Points: every "XP for 1 Faith Point" makes one point, the rest waits. Locked
	per person and written once, so a double tap can't pay twice."""
	_lock_user(user)
	t = today_xp(user, language)
	if t["state"] != "ready":
		frappe.throw(frappe._(t["note"]), frappe.ValidationError)
	points = t["points_ready"]
	xp = points * t["xp_per_point"]
	_, _, times = _xp_turned_in(user)
	inserted = _insert_once({
		"doctype": "TOB Reward Ledger", "user": user, "reason": "xp_convert",
		"title": f"{xp} XP turned into Faith Points", "points": points, "xp_used": xp,
		"dedupe_key": f"xp_convert:{_today()}:{times + 1}",
	})
	if not inserted:
		frappe.throw(frappe._("That was already done. Pull down to refresh."), frappe.ValidationError)
	return {"points": points, "xp": xp}


def how_it_works() -> list:
	from truth_of_bible.rewards import config

	return config.how_it_works(cfg())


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

	profile_done = bool(frappe.db.exists("TOB Reward Ledger", {"user": user, "dedupe_key": "complete_profile"}))
	c = cfg()
	current = streak(user)
	milestones = [{"days": d, "points": p, "reached": current >= d} for d, p in c["streak"]]

	tier_rows = []
	for t in tiers():
		tier_rows.append({
			"id": t["id"],
			"points": t["points"],
			"discount_label": _discount_label(t),
			"title": f"{t['percent']:g}% off",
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
			"checked_in_today": _checked_in(user),
			"week": week,
		},
		"goals": [],
		"faith": {
			"name": "Faith Points",
			"today": today_xp(user),
			"checkin_label": c["checkin_note"],
			"checkin_xp": _checkin_xp(),
			"percent_per_point": c["percent_per_point"],
			"max_active_coupons": c["max_active"],
			"shop_name": c["shop_name"],
			"rewards_on": c["on"],
			"how_it_works": how_it_works(),
			"profile_points": c["profile_points"],
			"profile_done": profile_done,
		},
		"milestones": milestones,
		"shop_available": shop_available(country, user),
		"tiers": tier_rows,
		"next_tier": next_tier,
		"wallet": wallet_options(user, bal, country),
		"referral": referral_overview(user),
		"coupons": offer_coupons(user) + [_coupon_row(row) for row in coupons],
		"history": [{"title": h.title, "points": h.points, "when": str(h.creation)} for h in history if h.points],
	}


def _checkin_xp() -> int:
	rule = frappe.db.get_value("TOB XP Rule", "daily_checkin", ["enabled", "xp"], as_dict=True)
	return int(rule.xp or 0) if rule and rule.enabled else 0


def offer_coupons(user: str) -> list:
	"""Coupons an admin gave to everyone (one shared code), in everyone's coupons while they last."""
	rows = frappe.get_all(
		"TOB Coupon Offer",
		filters={"audience": "Everyone", "status": "Sent", "expires_on": [">", now_datetime()]},
		fields=["name", "title", "shared_code", "coupon_type", "amount", "expires_on", "creation"],
		order_by="creation desc",
	)
	from truth_of_bible.rewards import offers

	return [
		{**_coupon_row({"code": r.shared_code, "title": r.title, "discount_label": offers.label(r), "status": "ACTIVE",
						"expires_on": r.expires_on, "kind": "SHOP", "creation": r.creation}), "gift": True}
		for r in rows if r.shared_code
	]
