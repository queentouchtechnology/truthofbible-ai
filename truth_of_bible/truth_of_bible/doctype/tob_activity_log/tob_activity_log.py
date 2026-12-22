import frappe
from frappe.model.document import Document


class TOBActivityLog(Document):
	pass


def on_doctype_update():
	frappe.db.add_index("TOB Activity Log", ["user", "rev"])
	frappe.db.add_index("TOB Activity Log", ["happened_at"])


def remove_for_user(doc, method=None):
	"""A deleted member's activity goes with the account."""
	frappe.db.delete("TOB Activity Log", {"user": doc.name})
