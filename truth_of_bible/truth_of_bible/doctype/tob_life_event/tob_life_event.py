import json

import frappe
from frappe.model.document import Document


class TOBLifeEvent(Document):
	def validate(self):
		for field in ("road",):
			_json(self.get(field), field)
		for m in self.moments or []:
			_json(m.film, f"film in row {m.idx}")
		n = len(self.moments or [])
		for field in ("order_list", "match_list"):
			v = (self.get(field) or "").strip()
			if v and sorted(int(x) for x in v.split(",")) != list(range(1, n + 1)):
				frappe.throw(f"{self.meta.get_label(field)}: use each moment number 1 to {n} once, like 3,5,1,4,2.")

	def on_update(self):
		from truth_of_bible.life import engine

		engine.clear_cache()


def _json(value, what):
	if not value or not value.strip():
		return
	try:
		json.loads(value)
	except ValueError as e:
		frappe.throw(f"The {what} is not valid JSON: {e}")
