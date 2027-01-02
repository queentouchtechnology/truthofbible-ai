"""Gate XP History: what players spent in Gate, the Bible game, what came back and how much XP was left. Read only."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, nowdate

from truth_of_bible.gate import history, rules

MOST = 1000  # lines on the page; the sums at the top always count all of them


def execute(filters=None):
	filters = frappe._dict(filters or {})
	first = getdate(filters.from_date or add_days(nowdate(), -30))
	last = getdate(filters.to_date or nowdate())
	if first > last:
		frappe.throw(_("From Date must be before To Date."))

	where = "l.category = %(shop)s and l.source in %(sources)s and l.creation >= %(first)s and l.creation < %(after)s"
	args = {"shop": rules.SHOP, "sources": tuple(history.sources(filters.kind)), "first": first, "after": add_days(last, 1), "most": MOST}
	if filters.user:
		where += " and l.user = %(user)s"
		args["user"] = filters.user

	rows = frappe.db.sql(
		f"""select l.name, l.user, u.full_name, l.title, l.source, l.spent, l.creation
		from `tabTOB Game XP Ledger` l left join `tabUser` u on u.name = l.user
		where {where} order by l.creation desc, l.name desc limit %(most)s""", args, as_dict=True)
	out, back, count = frappe.db.sql(
		f"""select coalesce(sum(greatest(l.spent, 0)), 0), coalesce(sum(greatest(-l.spent, 0)), 0), count(*)
		from `tabTOB Game XP Ledger` l where {where}""", args)[0]

	left = _left(rows)
	data = [history.line(r, left.get(r.name)) for r in rows]
	message = _("The newest {0} of {1} entries. Choose a user or fewer days to see the others.").format(MOST, count) if count > MOST else None
	summary = [
		{"label": _("XP spent"), "value": cint(out), "datatype": "Int", "indicator": "Red"},
		{"label": _("XP returned"), "value": cint(back), "datatype": "Int", "indicator": "Green"},
		{"label": _("Entries"), "value": cint(count), "datatype": "Int", "indicator": "Blue"},
	]
	return _columns(), data, message, None, summary


def _left(rows) -> dict:
	if not rows:
		return {}
	users = tuple({r.user for r in rows})
	now = {p.user: cint(p.total_xp) - cint(p.spent_xp) for p in frappe.db.sql(
		"select user, total_xp, spent_xp from `tabTOB Game Profile` where user in %(users)s", {"users": users}, as_dict=True)}
	moves = frappe.db.sql(
		"""select name, user, xp, spent from `tabTOB Game XP Ledger`
		where user in %(users)s and creation >= %(oldest)s order by creation desc, name desc""",
		{"users": users, "oldest": rows[-1].creation}, as_dict=True)
	return history.left_after(moves, now)


def _columns() -> list[dict]:
	return [
		{"fieldname": "creation", "label": _("Date and Time"), "fieldtype": "Datetime", "width": 170},
		{"fieldname": "user", "label": _("User"), "fieldtype": "Link", "options": "User", "width": 220},
		{"fieldname": "full_name", "label": _("Name"), "fieldtype": "Data", "width": 150},
		{"fieldname": "title", "label": _("What For"), "fieldtype": "Data", "width": 190},
		{"fieldname": "kind", "label": _("Kind"), "fieldtype": "Data", "width": 140},
		{"fieldname": "xp_spent", "label": _("XP Spent"), "fieldtype": "Int", "width": 100},
		{"fieldname": "xp_back", "label": _("XP Returned"), "fieldtype": "Int", "width": 110},
		{"fieldname": "xp_left", "label": _("XP Left"), "fieldtype": "Int", "width": 100},
		{"fieldname": "entry", "label": _("Entry"), "fieldtype": "Link", "options": "TOB Game XP Ledger", "width": 120},
	]
