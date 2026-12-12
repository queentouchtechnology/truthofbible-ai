import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

from truth_of_bible.library import catalogue, engine

LANG_RE = re.compile(r"^[a-z]{2,3}(-[a-z0-9]{2,8})?$")


class TOBLibraryModule(Document):
	def validate(self):
		self.code = (self.code or "").strip()
		if not catalogue.CODE_RE.match(self.code):
			frappe.throw(_("Code: letters, digits and _ only, starting with a letter (it becomes a table name on phones)."))
		self.language = (self.language or "").strip().lower()
		if self.language != "und" and not LANG_RE.match(self.language):
			frappe.throw(_("Language: a code like en, hi, es, zh or pt-br."))
		if self.flags.from_engine:
			return
		before = self.get_doc_before_save()
		if self.active and not (self.file or self.upload):
			frappe.throw(_("Attach the Bible zip first."))
		if self.upload:
			self.status = "Checking"
			self.last_error = None
		was_active = bool(before.active) if before else False
		if was_active and not self.active:
			self.inactive_since = now_datetime()
		elif self.active and not was_active:
			self.inactive_since = None
			if self.status == "Inactive":
				self.status = "Checking"

	def on_update(self):
		if self.flags.from_engine:
			return
		if self.upload:
			engine.enqueue_upload(self.name)
			return
		if self.active and self.archived:
			frappe.enqueue("truth_of_bible.library.engine.unarchive", name=self.name, enqueue_after_commit=True)
			return
		engine.mark_changed()

	def on_trash(self):
		if not self.flags.allow_delete:
			frappe.throw(_("Untick Active instead: the Bible leaves both lists and its file is archived later. "
						   "Once archived, use Delete permanently."))
