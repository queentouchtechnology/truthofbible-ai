from frappe.model.document import Document


class TOBLifeEra(Document):
	def on_update(self):
		from truth_of_bible.life import engine

		engine.clear_cache()
