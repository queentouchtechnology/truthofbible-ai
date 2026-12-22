"""Share tab: Quiz challenge offers the real LMS Quizzes, and Prayer also uses the Salvation Prayer content.

Makes the two LMS Quiz fields (also in fixtures) so the first guess of each quiz's Share Language can be filled
here; admins change it on the quiz. Only fills what is still empty, so it never undoes an edit."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

from truth_of_bible.share import rules as R


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_share_type")
	create_custom_fields({"LMS Quiz": [
		{"fieldname": "tob_language", "label": "Share Language", "fieldtype": "Data", "insert_after": "tob_private_to"},
		{"fieldname": "tob_share_off", "label": "Hide from Share", "fieldtype": "Check", "default": "0",
		 "insert_after": "tob_language"},
	]}, update=False)
	for q in frappe.get_all("LMS Quiz", filters={"tob_language": ["in", ["", None]]}, fields=["name", "title"]):
		frappe.db.set_value("LMS Quiz", q.name, "tob_language", R.guess_language(q.title), update_modified=False)

	s = frappe.get_doc("TOB Share Settings")
	changed = False
	for t in s.share_types or []:
		if t.type_key == "quiz" and t.source == "Social Content":
			t.source = "Quiz"
			if not t.item_text:
				t.item_text = "Bible quiz: {title}. Can you answer it?"
			if not t.item_texts:
				t.item_texts = "ta | பைபிள் வினாடி வினா: {title}. உங்களால் பதில் சொல்ல முடியுமா?"
			changed = True
		if t.type_key == "prayer" and (t.content_type or "").strip() == "Prayer":
			t.content_type = "Prayer, Salvation Prayer"
			changed = True
	if changed:
		s.save(ignore_permissions=True)
