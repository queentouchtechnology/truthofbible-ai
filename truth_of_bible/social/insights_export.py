"""Export for the Analytics page: a PDF report, an Excel file or CSV files, with only
the parts that were ticked. Names of users go in only when "who" is asked for.
(The picture is made on the phone.)
"""

import base64
import csv
import io
from html import escape

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import add_days

from truth_of_bible.communication.auth import require_admin
from truth_of_bible.social import insights as S
from truth_of_bible.social import insights_rules as R

PARTS = ("sum", "ctry", "day", "top", "src", "busy", "who")
_KIND = {"app": "App", "web": "Website"}
_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_HOURS = [f"{h % 12 or 12} {'am' if h < 12 else 'pm'}" for h in range(0, 24, 2)]
_KEYS = ("people", "real", "fresh", "views", "time", "stay")
_PDF_ROWS = 60


def _values(m):
	return [m[k] for k in _KEYS]


def tables(kind, want, a, b, pa, pb, code=None):
	"""[(title, header, rows)] for the app or the website, all asked for together; for one country if given."""
	acc = S.access(kind)
	if not acc:
		return []
	now, labels, main = (a, b), R.LABELS[kind], dict(R.METRICS[kind])[R.MAIN[kind]]
	head = [labels["people"], labels["real"], labels["fresh"], labels["views"], "Average time (minutes)", "Stayed (%)"]
	count = "engagedSessions" if kind == "web" else "activeUsers"
	ask, where = {}, ("countryId", code) if code else None
	if "sum" in want:
		ask["now"], ask["before"] = R.body(kind, now, where=where), R.body(kind, (pa, pb), where=where)
	if "ctry" in want:
		ask["ctry"] = R.body(kind, now, ["countryId", "country"], where=where, limit=300, by=main)
	if "day" in want:
		ask["day"] = R.body(kind, now, ["date"], where=where, limit=400, asc="date")
	if "top" in want:
		ask["top"] = S.top_body(kind, now, 5000, where)
	if "src" in want:
		dims = [("devices", "deviceCategory"), ("languages", "language")]
		dims.append(("sources", "sessionDefaultChannelGroup") if kind == "web" else ("versions", "appVersion"))
		for title, dim in dims:
			ask["src:" + title] = R.body(kind, now, [dim], [count], where, limit=200, by=count)
	if "busy" in want:
		ask["busy"] = R.body(kind, now, ["dayOfWeek", "hour"], [count], where, limit=200)
	if not ask:
		return []
	got, name, out = dict(zip(ask, S.reports(acc, list(ask.values())))), _KIND[kind], []
	if "sum" in want:
		x, y = S.one(kind, got["now"]), S.one(kind, got["before"])
		rows = [[h, x[k], y[k], R.change(x[k], y[k]) if y[k] else ""] for h, k in zip(head, _KEYS)]
		out.append((f"{name}: summary", ["Measure", "This period", "Period before", "Change (%)"], rows))
	if "ctry" in want:
		out.append((f"{name}: countries", ["Country", "Code", *head], [[c["name"], c["code"], *_values(c)] for c in S.countries(kind, got["ctry"])]))
	if "day" in want:
		rows = [[f"{d[0][:4]}-{d[0][4:6]}-{d[0][6:]}", *_values(R.measures(kind, n))] for d, n in got["day"]]
		out.append((f"{name}: by day", ["Date", *head], rows))
	if "top" in want:
		web = kind == "web"
		rows = [[t["label"], t["key"], t["value"]] for t in S.named(kind, got["top"])]
		out.append((f"{name}: {'pages' if web else 'events'}", ["Name", "Address" if web else "Event", "Real visits" if web else "Times"], rows))
	for k, found in got.items():
		if k.startswith("src:"):
			out.append((f"{name}: {k[4:]}", ["Name", labels[R.MAIN[kind]]], [[d[0] or "Unknown", int(n[0])] for d, n in found]))
	if "busy" in want:
		rows = [[_DAYS[i], *line] for i, line in enumerate(R.heat(got["busy"], a, b))]
		out.append((f"{name}: busy times", ["Day", *_HOURS], rows))
	return out


def who(a, b, code=None):
	known, values = S.names(), [a, add_days(b, 1)]
	where = f" and {S._COUNTRY} = %s" if code else ""
	if code:
		values.append(code)
	rows = frappe.db.sql(
		f"""select u.full_name, a.event, count(*) as times, max(a.event_time) as last_time from {S.PEOPLE}
		where a.event_time >= %s and a.event_time < %s{where}
		group by a.user, a.event order by last_time desc limit 20000""", values, as_dict=True)
	return ("App: who did what", ["Name", "Action", "Times", "Last time"],
			[[r.full_name or "No name", R.event_name(r.event, known)[0], int(r.times), str(r.last_time)[:16]] for r in rows])


def xlsx(all_tables):
	from openpyxl import Workbook
	from openpyxl.styles import Font, PatternFill

	book = Workbook()
	book.remove(book.active)
	for title, head, rows in all_tables:
		sheet = book.create_sheet(title.replace(":", " -")[:31])
		sheet.append(head)
		for r in rows:
			sheet.append([R.safe_cell(v) for v in r])
		for cell in sheet[1]:
			cell.font, cell.fill = Font(bold=True), PatternFill("solid", fgColor="FEF0E0")
		sheet.freeze_panes = "A2"
		for i, h in enumerate(head):
			wide = max([len(str(h)), *(len(str(r[i])) for r in rows[:200])])
			sheet.column_dimensions[sheet.cell(1, i + 1).column_letter].width = min(48, wide + 3)
	f = io.BytesIO()
	book.save(f)
	return f.getvalue()


def csv_file(head, rows):
	f = io.StringIO()
	w = csv.writer(f)
	w.writerow(head)
	w.writerows([[R.safe_cell(v) for v in r] for r in rows])
	return f.getvalue().encode("utf-8-sig")


def _cell(v):
	return escape(f"{v:,}" if isinstance(v, (int, float)) else str(v))


def html(all_tables, a, b, about=""):
	parts = []
	for title, head, rows in all_tables:
		more = f"<p>{len(rows) - _PDF_ROWS:,} more rows are in the Excel file.</p>" if len(rows) > _PDF_ROWS else ""
		cells = "".join("<tr>" + "".join(f"<td>{_cell(v)}</td>" for v in r) + "</tr>" for r in rows[:_PDF_ROWS])
		heads = "".join(f"<th>{escape(h)}</th>" for h in head)
		parts.append(f"<h2>{escape(title)}</h2><table><thead><tr>{heads}</tr></thead><tbody>{cells}</tbody></table>{more}")
	return f"""<html><head><meta charset="utf-8"><style>
body{{font-family:'DejaVu Sans',sans-serif;font-size:11px;color:#1E293B}}h1{{font-size:24px;margin:0}}h2{{font-size:15px;margin:26px 0 8px;color:#92400E}}
table{{width:100%;border-collapse:collapse}}th{{background:#FEF0E0;text-align:left}}th,td{{padding:6px 7px;border-bottom:1px solid #E5E7EB}}tr{{page-break-inside:avoid}}p{{color:#64748B}}
</style></head><body><h1>Truth of Bible analytics</h1><p>{a.strftime('%d %b %Y')} to {b.strftime('%d %b %Y')}{escape(about)}</p>{''.join(parts)}</body></html>"""


@frappe.whitelist(methods=["POST"])
@rate_limit(limit=20, seconds=300)
def export(file="excel", scope="both", parts=None, days=None, start=None, end=None, country=None):
	"""file: pdf, excel or csv. scope: app, web or both. parts: sum,ctry,day,top,src,busy,who.
	country: a two-letter code, to export only that country.
	Answers with the files themselves (base64); nothing is kept on the server."""
	require_admin()
	want = [p for p in (parts or "").split(",") if p in PARTS]
	if not want:
		frappe.throw(_("Choose at least one part."))
	if file not in ("pdf", "excel", "csv"):
		frappe.throw(_("Choose a file type."))
	code = S.clean_code(country) if country else None
	a, b, pa, pb = S.the_period(days, start, end)
	kinds = ["app", "web"] if scope == "both" else [S.clean_kind(scope)]
	out = [t for k in kinds for t in tables(k, want, a, b, pa, pb, code)]
	if "who" in want and "app" in kinds:
		out.append(who(a, b, code))
	if not out:
		frappe.throw(_("There is nothing to export yet."))
	place = f"-{code.lower()}" if code else ""
	base = f"truth-of-bible-analytics{place}-{a}-to-{b}"
	if file == "excel":
		files = [(base + ".xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", xlsx(out))]
	elif file == "csv":
		files = [(f"{t.lower().replace(': ', '-').replace(' ', '-')}{place}-{a}-to-{b}.csv", "text/csv", csv_file(h, r)) for t, h, r in out]
	else:
		from frappe.utils.pdf import get_pdf

		files = [(base + ".pdf", "application/pdf", get_pdf(html(out, a, b, f" · {frappe.db.get_value('Country', {'code': code.lower()}, 'name') or code}" if code else ""), {"page-size": "A4", "orientation": "Landscape"}))]
	return {"files": [{"name": n, "mime": m, "data": base64.b64encode(d).decode()} for n, m, d in files]}
