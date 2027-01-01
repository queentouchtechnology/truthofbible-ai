import frappe
from frappe import _
from frappe.model.document import Document


class TOBGateSettings(Document):
	def validate(self):
		from truth_of_bible.gate import rules

		prices, _daily, wrong = rules.read_prices(self.prices)
		if wrong:
			frappe.throw(_("These price lines can't be read: {0}. Write them like: villa = 600").format(", ".join(wrong[:5])))
		for field in ("latest_version", "oldest_version"):
			self.set(field, (self.get(field) or "").strip())
		if self.oldest_version and self.latest_version and rules.version_tuple(self.oldest_version) > rules.version_tuple(self.latest_version):
			frappe.throw(_("Oldest Version Allowed can't be newer than Newest Version: nobody could play."))
