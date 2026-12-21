import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime, getdate

from truth_of_bible.festivals import rules


class TOBFestivalTheme(Document):
	def validate(self):
		if self.start and self.end:
			day = getdate(self.festival_day) if self.festival_day else None
			problem = rules.problem(get_datetime(self.start), get_datetime(self.end), self.card_style, day)
			if problem:
				frappe.throw(_(problem))
		problem = rules.scene_problem(self.as_dict())
		if problem:
			frappe.throw(_(problem))
		if self.bible_book and not (1 <= int(self.bible_book) <= 66):
			frappe.throw(_("Book Number is 1 (Genesis) to 66 (Revelation)."))
		if self.verse_start and not self.verse_end:
			self.verse_end = self.verse_start
