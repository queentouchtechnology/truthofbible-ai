import frappe
from frappe import _
from frappe.model.document import Document

from truth_of_bible.gate import rules


class TOBXPMission(Document):
	def validate(self):
		self.verse = " ".join((self.verse or "").split())
		if self.verse and not rules.good_verse(self.verse):
			frappe.throw(_("Write the Bible verse like this: Matthew 25:35 or Luke 5:4-6"))
