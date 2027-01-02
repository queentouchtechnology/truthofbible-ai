// Easy editing: rows of prices and missions can't be added or deleted, and a line offers only the stops of its kind.
const GATE_TRAM_STOPS = ["Jaffa Gate", "Market", "Train station"]; // the same as TRAM_STOPS in gate/city.py
const GATE_STOP_LISTS = Array.from({ length: 10 }, (_, i) => `stop_${i + 1}`);

frappe.ui.form.on("TOB Gate Settings", {
	setup(frm) {
		for (const table of ["price_list", "missions"]) {
			frm.set_df_property(table, "cannot_add_rows", true);
			frm.set_df_property(table, "cannot_delete_rows", true);
		}
	},
});

frappe.ui.form.on("TOB Gate Line", {
	form_render(frm, cdt, cdn) {
		gate_stop_lists(frm, cdt, cdn);
	},
	kind(frm, cdt, cdn) {
		gate_stop_lists(frm, cdt, cdn);
	},
});

function gate_stop_lists(frm, cdt, cdn) {
	const row = frm.fields_dict.city_lines.grid.grid_rows_by_docname[cdn];
	if (!row || !row.grid_form) return;
	const tram = locals[cdt][cdn].kind === "Tram";
	const all = frappe.meta.get_docfield("TOB Gate Line", "stop_1").options.split("\n").filter(Boolean);
	const gate_only = GATE_TRAM_STOPS.filter((s) => s !== "Train station"); // no street for a bus there
	const list = ["", ...all.filter((s) => (tram ? GATE_TRAM_STOPS.includes(s) : !gate_only.includes(s)))];
	for (const name of GATE_STOP_LISTS) {
		const field = row.grid_form.fields_dict[name];
		if (!field) continue;
		field.df = { ...field.df, options: list.join("\n") };
		field.refresh();
	}
}
