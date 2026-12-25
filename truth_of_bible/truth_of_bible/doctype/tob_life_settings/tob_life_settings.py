from frappe.model.document import Document


class TOBLifeSettings(Document):
	def on_update(self):
		from truth_of_bible.life import engine

		engine.clear_cache()
