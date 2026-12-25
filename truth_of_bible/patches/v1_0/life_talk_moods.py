"""Walk with Jesus: map conversations get moods ([wow], [joy], [think], [doubt], [sad], [praise], [tell]), and new kinds
of lines: back: (a group remembering the stop before) and ret: (Jesus coming again). Groups at the same stop no longer
repeat each other. The lines move to the new set only if the admin never changed the first set."""
import frappe

OLD = 'first: My friend was there. This is what happened:\nfirst: Yesterday my wife was telling me about this:\nfirst: Everyone in town is talking about it:\nfirst: I heard it from someone who saw it:\nfirst: Many people here keep thinking about this:\nfirst: Have you heard? People are saying:\nnext: And then:\nnext: Yes, and after that:\nnext: Listen, there is more:\nnext: My neighbour told me the rest:\nnext: That is not all:\nnext: Then, they say:\nreply: Really? Then what happened?\nreply: I never heard that! Go on.\nreply: Is that true?\nreply: Amazing! Tell me more.\nreply: And what did he say?\nreply: I want to hear the rest.\nend: Who is this man?\nend: We must go and see him ourselves.\nend: Surely God is doing something new.\nend: I will tell my family tonight.\nend: Praise God!'
STEP = ("Moods in What people say around the verses: put [wow], [joy], [think], [doubt], [sad], [praise] or [tell] after the colon "
		"(reply: [wow] Really?) to set the face and the body. back: lines start a group that remembers the stop before; ret: lines start "
		"a group that talks about Jesus coming again.")


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_settings")
	S = "TOB Life Settings"
	cur = (frappe.db.get_single_value(S, "talk_lines") or "").strip()
	if not cur or cur == OLD.strip():
		new = next((f.default for f in frappe.get_meta(S).fields if f.fieldname == "talk_lines"), "")
		frappe.db.set_single_value(S, "talk_lines", new or "")
	if frappe.db.exists("DocType", "TOB Admin Guide"):
		g = frappe.db.get_value("TOB Admin Guide", {"doctype_name": S}, ["name", "steps"], as_dict=True)
		if g and STEP not in (g.steps or ""):
			steps = (g.steps or "").split("\n")
			steps.insert(max(0, len(steps) - 1), STEP)
			frappe.db.set_value("TOB Admin Guide", g.name, "steps", "\n".join(steps), update_modified=False)
	from truth_of_bible.life import engine
	engine.clear_cache()
