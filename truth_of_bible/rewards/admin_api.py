"""The app's admin screens for Rewards: Rewards settings (TOB Rewards Settings) and Coupons (TOB Coupon Offer).
Field labels and instructions come from the doctypes themselves, so the app and Frappe Desk always say the same."""

import json

import frappe
from frappe.utils import cint, flt, nowdate

from truth_of_bible.communication.auth import require_admin
from truth_of_bible.rewards import config, offers

SETTINGS = "TOB Rewards Settings"
OFFER = "TOB Coupon Offer"
_SKIP = {"Section Break", "Column Break", "Tab Break", "HTML", "Button"}


def _fields(doctype: str) -> list[dict]:
	"""Fields in Desk order, with their sections, for the app to draw the same form."""
	out = []
	for f in frappe.get_meta(doctype).fields:
		if f.fieldtype in ("Column Break", "Tab Break", "Button"):
			continue
		row = {"name": f.fieldname, "type": f.fieldtype, "label": f.label or "", "help": f.description or "",
			   "options": f.options or "", "read_only": bool(f.read_only)}
		if f.fieldtype == "Table":
			row["columns"] = [{"name": c.fieldname, "type": c.fieldtype, "label": c.label, "help": c.description or ""}
							  for c in frappe.get_meta(f.options).fields if c.fieldtype not in _SKIP]
		out.append(row)
	return out


def _values(doc, fields) -> dict:
	vals = {}
	for f in fields:
		if f["type"] == "Section Break":
			continue
		if f["type"] == "Table":
			vals[f["name"]] = [{c["name"]: r.get(c["name"]) for c in f["columns"]} for r in doc.get(f["name"]) or []]
		else:
			vals[f["name"]] = doc.get(f["name"])
	return vals


def _totals() -> dict:
	q = lambda sql, *a: frappe.db.sql(sql, a)[0][0] or 0  # noqa: E731
	return {
		"points_held": int(q("select coalesce(sum(points),0) from `tabTOB Reward Ledger`")),
		"xp_turned_in_today": int(q("select coalesce(sum(xp_used),0) from `tabTOB Reward Ledger` where reason='xp_convert' and creation >= %s", nowdate())),
		"points_made_today": int(q("select coalesce(sum(points),0) from `tabTOB Reward Ledger` where reason='xp_convert' and creation >= %s", nowdate())),
		"people_today": int(q("select count(distinct user) from `tabTOB Reward Ledger` where reason='xp_convert' and creation >= %s", nowdate())),
		"coupons_active": frappe.db.count("TOB Reward Coupon", {"status": "ACTIVE", "kind": ["!=", "CASH"]}),
		"coupons_used": frappe.db.count("TOB Reward Coupon", {"status": "USED", "kind": ["!=", "CASH"]}),
	}


@frappe.whitelist(methods=["GET"])
def get_settings() -> dict:
	require_admin()
	doc = frappe.get_single(SETTINGS)
	fields = _fields(SETTINGS)
	c = config.cfg()
	return {
		"doctype": SETTINGS,
		"about": frappe.get_meta(SETTINGS).description or "",
		"fields": fields,
		"values": _values(doc, fields),
		"tier_prices": [{"percent": t["percent"], "points": t["points"]} for t in c["tiers"]],
		"how_it_works": config.how_it_works(c),
		"totals": _totals(),
	}


@frappe.whitelist(methods=["POST"])
def save_settings(values) -> dict:
	require_admin()
	values = json.loads(values) if isinstance(values, str) else (values or {})
	doc = frappe.get_single(SETTINGS)
	for f in _fields(SETTINGS):
		name = f["name"]
		if name not in values or f["read_only"] or f["type"] == "Section Break":
			continue
		if f["type"] == "Table":
			doc.set(name, [])
			for r in values[name] or []:
				doc.append(name, {c["name"]: r.get(c["name"]) for c in f["columns"]})
		else:
			doc.set(name, values[name])
	doc.save()
	return get_settings()


@frappe.whitelist(methods=["GET"])
def coupon_offers() -> dict:
	require_admin()
	rows = frappe.get_all(OFFER, fields=["name", "title", "coupon_type", "amount", "audience", "status", "sent_count",
										 "expires_on", "shared_code", "creation"], order_by="creation desc", limit_page_length=50)
	for r in rows:
		r["label"] = offers.label(r)
		r["expires_on"] = str(r.expires_on) if r.expires_on else None
		r["creation"] = str(r.creation)
	return {"doctype": OFFER, "about": frappe.get_meta(OFFER).description or "", "fields": _fields(OFFER), "offers": rows}


@frappe.whitelist(methods=["GET"])
def coupon_offer(name: str) -> dict:
	require_admin()
	doc = frappe.get_doc(OFFER, name)
	fields = _fields(OFFER)
	vals = _values(doc, fields)
	names = {r.user: r for r in frappe.get_all("User", filters={"name": ["in", [p.user for p in doc.people]]},
											   fields=["name as user", "full_name"])}
	for p in vals.get("people") or []:
		p["full_name"] = (names.get(p["user"]) or {}).get("full_name") or p["user"]
	return {"name": doc.name, "values": vals, "status": doc.status, "log": doc.log}


@frappe.whitelist(methods=["POST"])
def save_coupon_offer(values, name=None, send=0) -> dict:
	"""Creates or changes a draft offer; with send=1 also makes the coupons."""
	require_admin()
	values = json.loads(values) if isinstance(values, str) else (values or {})
	doc = frappe.get_doc(OFFER, name) if name else frappe.new_doc(OFFER)
	if doc.status == "Sent":
		frappe.throw("These coupons were already sent. Make a new offer instead.")
	for key in ("title", "coupon_type", "valid_days", "uses_per_person", "product_ids", "audience"):
		if key in values:
			doc.set(key, values[key])
	for key in ("amount", "minimum_spend"):
		if key in values:
			doc.set(key, flt(values[key]))
	if "people" in values:
		have = {p.user: p for p in doc.people}
		doc.set("people", [])
		for u in values["people"] or []:
			user = u.get("user") if isinstance(u, dict) else u
			old = have.get(user)
			doc.append("people", {"user": user, "code": old.code if old else None, "result": old.result if old else None})
	doc.save()
	result = offers.send(doc.name) if cint(send) else None
	return {"name": doc.name, "result": result, **coupon_offers()}


@frappe.whitelist(methods=["POST"])
def delete_coupon_offer(name: str) -> dict:
	require_admin()
	if frappe.db.get_value(OFFER, name, "status") == "Sent":
		frappe.throw("Sent coupons stay for the record.")
	frappe.delete_doc(OFFER, name)
	return coupon_offers()


@frappe.whitelist(methods=["GET"])
def find_people(q: str = "", limit: int = 30) -> list:
	"""Search members by name, email or mobile for the coupon people list."""
	require_admin()
	q = (q or "").strip()
	filters = {"enabled": 1, "name": ["not in", ["Guest", "Administrator"]]}
	or_filters = None
	if q:
		like = f"%{q}%"
		or_filters = {"full_name": ["like", like], "name": ["like", like], "mobile_no": ["like", like]}
	rows = frappe.get_all("User", filters=filters, or_filters=or_filters, fields=["name", "full_name", "mobile_no"],
						  order_by="creation desc", limit_page_length=min(100, cint(limit) or 30))
	return [{"user": r.name, "full_name": r.full_name or r.name, "mobile": r.mobile_no or ""} for r in rows]
