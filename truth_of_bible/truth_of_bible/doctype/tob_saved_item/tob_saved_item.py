import frappe
from frappe.model.document import Document


class TOBSavedItem(Document):
	pass


def on_doctype_update():
	frappe.db.add_index("TOB Saved Item", ["user", "rev"])


def remove_for_user(doc, method=None):
	"""A deleted member's saved verses, notes and highlights go with the account."""
	frappe.db.delete("TOB Saved Item", {"user": doc.name})
