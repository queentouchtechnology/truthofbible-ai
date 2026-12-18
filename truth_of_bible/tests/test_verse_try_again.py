"""A memory verse a teacher did not verify can be sent again (fake Frappe, no site needed).

    python -m unittest truth_of_bible.tests.test_verse_try_again
"""

import importlib
import sys
import types
import unittest
from unittest import mock


class _Row(dict):
	__getattr__ = dict.get

	def __setattr__(self, k, v):
		self[k] = v


class VerseTryAgain(unittest.TestCase):
	def setUp(self):
		self.rows = {}

		def get_value(doctype, filters, fields, as_dict=False):
			for r in self.rows.values():
				if all(r.get(k) == v for k, v in filters.items()):
					return _Row(r)

		def get_doc(arg, name=None, for_update=False):
			if arg == "TOB Sunday School Memory Verse":
				return _Row(name=name, status="Published")
			doc = self.rows[name] if name else _Row(arg)

			def write(ignore_permissions=False):
				doc.setdefault("name", f"C{len(self.rows) + 1}")
				self.rows[doc["name"]] = doc

			object.__setattr__(doc, "save", write)
			object.__setattr__(doc, "insert", write)
			return doc

		frappe = types.ModuleType("frappe")
		frappe._ = lambda s: s
		frappe.whitelist = lambda *a, **k: lambda f: f
		frappe.session = types.SimpleNamespace(user="student@example.com")
		frappe.db = types.SimpleNamespace(get_value=get_value, commit=lambda: None)
		frappe.get_doc = get_doc
		utils = types.ModuleType("frappe.utils")
		self.now = "2026-12-18 10:00:00"
		utils.now_datetime = lambda: self.now
		frappe.utils = utils
		engine = types.ModuleType("truth_of_bible.sunday_school.engine")
		package = types.ModuleType("truth_of_bible.sunday_school")
		package.engine = engine
		patcher = mock.patch.dict(sys.modules, {
			"frappe": frappe, "frappe.utils": utils,
			"truth_of_bible.sunday_school": package, "truth_of_bible.sunday_school.engine": engine,
		})
		patcher.start()
		self.addCleanup(patcher.stop)
		sys.modules.pop("truth_of_bible.api.sunday_school", None)
		self.mark = importlib.import_module("truth_of_bible.api.sunday_school").mark_memory_verse_complete

	def test_rejected_goes_back_to_the_teacher(self):
		first = self.mark("V4")
		self.assertEqual(first["status"], "Pending")
		self.rows[first["completion"]]["status"] = "Rejected"
		self.now = "2026-12-19 09:00:00"
		again = self.mark("V4")
		self.assertEqual(again, {"completion": first["completion"], "status": "Pending"})
		self.assertEqual(len(self.rows), 1)
		self.assertEqual(self.rows[first["completion"]]["status"], "Pending")
		self.assertEqual(self.rows[first["completion"]]["completed_at"], "2026-12-19 09:00:00")

	def test_waiting_and_verified_stay_as_they_are(self):
		name = self.mark("V4")["completion"]
		self.now = "2026-12-19 09:00:00"
		for status in ("Pending", "Verified"):
			self.rows[name]["status"] = status
			self.assertEqual(self.mark("V4")["status"], status)
			self.assertEqual(self.rows[name]["completed_at"], "2026-12-18 10:00:00")


if __name__ == "__main__":
	unittest.main()
