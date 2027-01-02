import frappe
from frappe import _
from frappe.model.document import Document


class TOBGateSettings(Document):
	def validate(self):
		from truth_of_bible.gate import rules

		for field in ("latest_version", "oldest_version"):
			self.set(field, (self.get(field) or "").strip())
		if self.oldest_version and self.latest_version and rules.version_tuple(self.oldest_version) > rules.version_tuple(self.latest_version):
			frappe.throw(_("Oldest Version Allowed can't be newer than Newest Version: nobody could play."))
		self.check_lines()
		self.check_rows()

	def check_lines(self):
		"""Closes gaps between the stops and writes them as one line to read."""
		from truth_of_bible.gate import city

		lists = [f"stop_{i}" for i in range(1, city.MOST_STOPS + 1)]
		for row in self.get("city_lines") or []:
			stops, wrong = city.line_stops(row.kind, [row.get(f) for f in lists])
			if wrong:
				frappe.throw(_("Line {0}: a {1} can't stop at {2}. It can stop at: {3}").format(
					row.line_name, row.kind.lower(), ", ".join(wrong), ", ".join(city.TRAM_STOPS if row.kind == "Tram" else city.BUS_STOPS)))
			if len(stops) < 2:
				frappe.throw(_("Line {0} needs at least two stops.").format(row.line_name))
			for i, f in enumerate(lists):
				row.set(f, stops[i] if i < len(stops) else "")
			row.way = " > ".join(stops)

	def check_rows(self):
		"""A row that was taken away or added by hand would be a price or mission that the game does not know."""
		for table, name in (("price_list", "thing"), ("missions", "mission")):
			names = [r.get(name) for r in self.get(table) or []]
			if not all(names) or len(set(names)) != len(names):
				frappe.throw(_("{0}: please change only the numbers, don't add rows.").format(_(self.meta.get_label(table))))
