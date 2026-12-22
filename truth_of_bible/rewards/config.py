"""Every Rewards number comes from TOB Rewards Settings (also editable in the app's Admin → Rewards settings)."""

import math

import frappe


def settings():
	return frappe.get_cached_doc("TOB Rewards Settings")


def cfg() -> dict:
	s = settings()
	pp = float(s.percent_per_point or 0)
	return {
		"on": bool(s.rewards_on),
		"xp_per_point": int(s.xp_per_point or 0),
		"needs_checkin": bool(s.needs_checkin),
		"needs_missions": bool(s.needs_missions),
		"checkin_note": s.checkin_note or "Check in",
		"profile_points": int(s.profile_points or 0),
		"percent_per_point": pp,
		"max_active": int(s.max_active_coupons or 0),
		"tiers": [{"id": f"save{_num(t.percent)}", "percent": float(t.percent), "valid_days": int(t.valid_days or 1),
				   "points": points_for(float(t.percent), pp)} for t in (s.coupon_tiers or []) if t.enabled and t.percent],
		"shop_name": s.shop_name or "",
		"shop_url": (s.shop_url or "").rstrip("/"),
		"shop_countries": [c.strip().upper() for c in (s.shop_countries or "").split(",") if c.strip()],
		"code_prefix": (s.code_prefix or "").strip().upper(),
		"streak": sorted([(int(b.days), int(b.points)) for b in (s.streak_bonus or []) if b.days], key=lambda x: x[0]),
		"referrer_points": int(s.referrer_points or 0),
		"friend_points": int(s.friend_points or 0),
		"referrer_monthly_cap": int(s.referrer_monthly_cap or 0),
		"claim_window_days": int(s.claim_window_days or 0),
		"referee_min_days": int(s.referee_min_days or 0),
		"referral_bonus": sorted([(int(b.friends), int(b.points)) for b in (s.referral_bonus or []) if b.friends], key=lambda x: x[0]),
		"how_it_works": s.how_it_works or "",
	}


def _num(v: float) -> str:
	return str(int(v)) if float(v).is_integer() else str(v).replace(".", "_")


def points_for(percent: float, percent_per_point: float) -> int:
	"""A percentage coupon's price in Faith Points: % ÷ % per point, rounded up to a whole point."""
	if percent_per_point <= 0:
		return 0
	return int(math.ceil(round(percent / percent_per_point, 6)))


def wc_base() -> str:
	url = cfg()["shop_url"]
	return f"{url}/wp-json/wc/v3" if url else ""


def how_it_works(c: dict | None = None) -> list[dict]:
	"""The How it works steps with the real numbers filled in."""
	c = c or cfg()
	first = c["tiers"][0] if c["tiers"] else None
	values = {
		"xp_per_point": c["xp_per_point"], "percent_per_point": f"{c['percent_per_point']:g}",
		"example_points": f"{first['points']} points = {first['percent']:g}% off" if first else "", "shop": c["shop_name"],
	}
	steps = []
	for line in (c["how_it_works"] or "").splitlines():
		if not line.strip():
			continue
		title, _, words = line.partition("|")
		for k, v in values.items():
			title, words = title.replace("{" + k + "}", str(v)), words.replace("{" + k + "}", str(v))
		steps.append({"title": title.strip(), "text": words.strip()})
	return steps
