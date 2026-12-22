"""TOB Coupon Offer: coupons admins give (Frappe Desk or the app's Admin → Coupons).

Three kinds, the same as WooCommerce: Percentage (% off the order), Fixed cart (an amount off the order), Fixed
product (an amount off each chosen product). Given to selected people (each their own code, saved as a TOB Reward
Coupon so it shows in their My coupons) or to everyone (one shared code, shown in everyone's coupons until it ends).

The coupons people get with Faith Points stay percentage only (engine.redeem)."""

from datetime import timedelta

import frappe
import requests
from frappe.utils import cint, flt, now_datetime

from truth_of_bible import errors
from truth_of_bible.rewards import engine

KINDS = {"Percentage": "percent", "Fixed cart": "fixed_cart", "Fixed product": "fixed_product"}


def _products(doc) -> list[int]:
	return [int(x) for x in (doc.get("product_ids") or "").replace(" ", "").split(",") if x.strip().isdigit()]


def label(doc) -> str:
	amount = flt(doc.get("amount"))
	kind = doc.get("coupon_type")
	shop = engine.cfg()["shop_name"]
	at = f" at {shop}" if shop else ""
	if kind == "Percentage":
		return f"{amount:g}% off{at}"
	if kind == "Fixed product":
		return f"{amount:g} off chosen products{at}"
	return f"{amount:g} off your order{at}"


def problem(doc) -> str | None:
	"""What's wrong with an offer, in plain words, or None."""
	if doc.get("coupon_type") not in KINDS:
		return "Pick the kind: Percentage, Fixed cart or Fixed product."
	amount = flt(doc.get("amount"))
	if amount <= 0:
		return "The amount must be more than 0."
	if doc.get("coupon_type") == "Percentage" and amount > 100:
		return "A percentage can't be more than 100."
	if doc.get("coupon_type") == "Fixed product" and not _products(doc):
		return "Fixed product needs at least one shop product ID."
	if cint(doc.get("valid_days")) < 1:
		return "Valid for must be at least 1 day."
	if doc.get("audience") == "Selected people" and not (doc.get("people") or []):
		return "Tick at least one person, or choose Everyone."
	return None


def _payload(doc, code: str, expires, shared: bool) -> dict:
	body = {
		"code": code,
		"discount_type": KINDS[doc.coupon_type],
		"amount": f"{flt(doc.amount):g}",
		"date_expires": expires.strftime("%Y-%m-%dT%H:%M:%S"),
		"usage_limit_per_user": max(1, cint(doc.uses_per_person) or 1),
		"description": f"Truth of Bible gift — {doc.title}",
	}
	if not shared:
		body["usage_limit"] = max(1, cint(doc.uses_per_person) or 1)
	if _products(doc):
		body["product_ids"] = _products(doc)
	if flt(doc.minimum_spend) > 0:
		body["minimum_amount"] = f"{flt(doc.minimum_spend):g}"
	return body


def _make(doc, code: str, expires, shared: bool) -> tuple[bool, str]:
	auth = engine._wc_auth()
	base = engine.wc_base()
	if not auth or not base:
		return False, "The shop isn't connected (Shop Address in TOB Rewards Settings, key in site config)."
	try:
		r = requests.post(f"{base}/coupons", headers={"Authorization": auth}, json=_payload(doc, code, expires, shared),
						  timeout=engine._TIMEOUT)
	except requests.RequestException:
		errors.log_error(title="Coupon offer: request failed", message=frappe.get_traceback())
		return False, "Couldn't reach the shop."
	if r.status_code not in (200, 201):
		errors.log_error(title="Coupon offer: shop said no", message=f"HTTP {r.status_code}: {r.text[:1500]}")
		return False, f"The shop said no ({r.status_code})."
	return True, str((r.json() or {}).get("id") or "")


def send(name: str) -> dict:
	"""Makes the coupons in the shop and gives them out. Safe to press again after a failure: people who already
	got a code are skipped."""
	doc = frappe.get_doc("TOB Coupon Offer", name, for_update=True)
	if doc.status == "Sent":
		frappe.throw("These coupons were already sent.")
	msg = problem(doc)
	if msg:
		frappe.throw(msg)
	expires = (now_datetime() + timedelta(days=cint(doc.valid_days))).replace(hour=23, minute=59, second=0, microsecond=0)
	prefix = engine.cfg()["code_prefix"]
	made, failed, log = 0, 0, []
	doc.db_set("status", "Sending", update_modified=False)
	if doc.audience == "Everyone":
		code = doc.shared_code or engine.new_code(prefix)
		ok, info = _make(doc, code, expires, shared=True)
		if ok:
			doc.shared_code, made = code, 1
		else:
			failed, log = 1, [info]
	else:
		for row in doc.people:
			if row.code:
				continue
			code = engine.new_code(prefix)
			ok, info = _make(doc, code, expires, shared=False)
			if not ok:
				failed += 1
				row.result = info
				log.append(f"{row.user}: {info}")
				continue
			frappe.get_doc({
				"doctype": "TOB Reward Coupon", "user": row.user, "code": code, "tier": "gift", "title": doc.title,
				"discount_label": label(doc), "points_spent": 0, "expires_on": expires, "status": "ACTIVE",
				"wc_coupon_id": info, "kind": "SHOP", "offer": doc.name, "discount_type": doc.coupon_type,
			}).insert(ignore_permissions=True)
			row.code, row.result = code, "Sent"
			made += 1
		made = sum(1 for r in doc.people if r.code)
	doc.sent_count = made
	doc.expires_on = expires
	doc.status = "Failed" if failed and not made else ("Sent" if not failed else "Draft")
	doc.log = "\n".join(log) if log else f"{made} coupon{'' if made == 1 else 's'} made."
	doc.save(ignore_permissions=True)
	return {"status": doc.status, "made": made, "failed": failed, "log": doc.log}
