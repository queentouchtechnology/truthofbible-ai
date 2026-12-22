"""Faith Points: fills TOB Rewards Settings with today's numbers (they used to be in code and site config), and adds
the admin guide rows. Runs once; after that every number is changed in Frappe or the app's admin screens."""

import frappe

HOW = """Earn XP | Reading, quizzes, games, memory verses, prayer, plans: everything in the app earns XP.
Check in and finish today's missions | Then today's XP can be turned in.
Turn XP into Faith Points | Every {xp_per_point} XP today makes 1 Faith Point. XP left over waits for more XP the same day; at midnight it stays as XP.
More Faith Points | A streak bonus, friends you invite, and completing your profile once.
Get coupons | 1 Faith Point = {percent_per_point}% off. {example_points}. Use the code at {shop}."""


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_reward_coupon_tier")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_reward_streak_bonus")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_reward_referral_bonus")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_rewards_settings")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_coupon_offer_user")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_coupon_offer")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_reward_ledger")
	frappe.reload_doc("truth_of_bible", "doctype", "tob_reward_coupon")

	s = frappe.get_single("TOB Rewards Settings")
	if not s.coupon_tiers:
		conf = frappe.get_site_config()
		custom = conf.get("rewards_tiers")
		tiers = custom if isinstance(custom, list) and custom else [
			{"percent": 10, "valid_days": 7}, {"percent": 20, "valid_days": 7}, {"percent": 35, "valid_days": 5}]
		s.update({
			"rewards_on": 1, "xp_per_point": 25, "needs_checkin": 1, "needs_missions": 1, "checkin_note": "Check in",
			"profile_points": 2, "percent_per_point": 0.25, "max_active_coupons": 3, "shop_name": "Edenza",
			"shop_url": "https://www.edenza.org", "shop_countries": "IN", "code_prefix": "TOB",
			"referrer_points": 5, "friend_points": 2, "referrer_monthly_cap": 20, "claim_window_days": 30,
			"referee_min_days": 2, "how_it_works": HOW,
		})
		for t in tiers:
			s.append("coupon_tiers", {"percent": t.get("percent"), "valid_days": t.get("valid_days") or 7, "enabled": 1})
		for days, points in ((3, 2), (7, 5), (14, 10), (30, 25)):
			s.append("streak_bonus", {"days": days, "points": points})
		for friends, points in ((3, 5), (10, 15), (25, 40)):
			s.append("referral_bonus", {"friends": friends, "points": points})
		s.save(ignore_permissions=True)

	if frappe.db.exists("DocType", "TOB Admin Guide"):
		for title, doctype, summary, icon, steps, order in [
			("Rewards and Faith Points", "TOB Rewards Settings",
			 "XP for 1 Faith Point, % off per point, coupons, streak bonus, invites", "gift",
			 "Faith Points from XP: XP for 1 Faith Point, and whether check-in and missions are needed.\n"
			 "Coupons: % Off for 1 Faith Point, then the rows (each % off and how many days it lasts).\n"
			 "Streak Bonus and Inviting Friends: the points for each.\n"
			 "How It Works: one step per line, title | words.\nClick Save.", 160),
			("Give coupons", "TOB Coupon Offer",
			 "Percentage, fixed cart or fixed product coupons for chosen people or everyone", "gift",
			 "Click + Add TOB Coupon Offer.\nFill Title, Kind (Percentage, Fixed cart, Fixed product) and Amount.\n"
			 "Fixed product: add the shop product IDs.\nGive To: Selected people (add them in People) or Everyone.\n"
			 "Click Save, then Send coupons.", 161),
		]:
			if not frappe.db.exists("TOB Admin Guide", {"doctype_name": doctype, "title": title}):
				frappe.get_doc({"doctype": "TOB Admin Guide", "group_name": "Rewards and coupons", "title": title,
								"doctype_name": doctype, "summary": summary, "icon": icon, "steps": steps,
								"shows": "At once, the next time Rewards opens.", "sort_order": order,
								"enabled": 1}).insert(ignore_permissions=True)
