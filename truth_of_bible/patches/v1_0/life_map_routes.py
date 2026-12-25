"""Walk with Jesus: side roads on the journey map (Mary to the hill country, the escape to Egypt and the return,
the boy Jesus going up to Jerusalem). Sets them only on levels where no one has chosen a way yet, and adds the
fields to the Admin Guide steps."""
import frappe

ROUTES = {6: ("trip", "hills", "right"), 13: ("out", "river", "left"), 14: ("back", "desert", "left"), 15: ("trip", "road", "right")}
STEP = "Journey map: Way on the journey map sends the road off the main road (trip, or out ... back), with the kind of side road and its side."


def execute():
	frappe.reload_doc("truth_of_bible", "doctype", "tob_life_event")
	for n, (route, way, side) in ROUTES.items():
		if not frappe.db.exists("TOB Life Event", str(n)):
			continue
		if frappe.db.get_value("TOB Life Event", str(n), "map_route"):
			continue
		frappe.db.set_value("TOB Life Event", str(n), {"map_route": route, "map_way": way, "map_side": side}, update_modified=False)
	if frappe.db.exists("DocType", "TOB Admin Guide"):
		g = frappe.db.get_value("TOB Admin Guide", {"doctype_name": "TOB Life Event"}, ["name", "steps"], as_dict=True)
		if g and STEP not in (g.steps or ""):
			steps = (g.steps or "").split("\n")
			steps.insert(max(0, len(steps) - 1), STEP)
			frappe.db.set_value("TOB Admin Guide", g.name, "steps", "\n".join(steps), update_modified=False)
	from truth_of_bible.life import engine
	engine.clear_cache()
