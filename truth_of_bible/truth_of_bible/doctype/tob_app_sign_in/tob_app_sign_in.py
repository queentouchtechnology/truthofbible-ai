import frappe
from frappe.model.document import Document


class TOBAppSignin(Document):
	pass


def remove_for_user(doc, method=None):
	"""A deleted member's sign-ins go with the account."""
	frappe.db.delete("TOB App Sign-in", {"user": doc.name})
