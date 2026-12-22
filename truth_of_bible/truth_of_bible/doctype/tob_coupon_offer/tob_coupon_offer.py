import frappe
from frappe import _
from frappe.model.document import Document


class TOBCouponOffer(Document):
	def validate(self):
		from truth_of_bible.rewards import offers

		problem = offers.problem(self)
		if problem:
			frappe.throw(problem)


@frappe.whitelist()
def send(name: str) -> dict:
	"""The form's Send button."""
	frappe.only_for("System Manager")
	from truth_of_bible.rewards import offers

	return offers.send(name)
