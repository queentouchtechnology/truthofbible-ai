frappe.ui.form.on("TOB Library Module", {
	refresh(frm) {
		if (frm.is_new()) return;
		const colour = {Published: "green", Checking: "orange", Failed: "red", Inactive: "gray", Draft: "blue"}[frm.doc.status];
		if (colour) frm.dashboard.set_headline_alert(`<span class="indicator ${colour}">${__(frm.doc.status)}</span>` +
			(frm.doc.status === "Failed" && frm.doc.last_error ? ` · ${frappe.utils.escape_html(frm.doc.last_error)}` : ""));
		frm.add_custom_button(__("Publish now"), () =>
			frappe.call("truth_of_bible.library.engine.publish_now").then(r => {
				frappe.show_alert({message: r.message.message, indicator: r.message.ok ? "green" : "red"});
				frm.reload_doc();
			}));
		if (!frm.doc.active && frm.doc.archived) {
			frm.add_custom_button(__("Delete permanently"), () =>
				frappe.confirm(__("Delete {0} and its archived file for good?", [frm.doc.code]), () =>
					frappe.call("truth_of_bible.library.engine.delete_permanently", {name: frm.doc.name})
						.then(() => frappe.set_route("List", "TOB Library Module"))), __("Actions"));
		}
		if (frm.doc.status === "Checking") setTimeout(() => frm.reload_doc(), 8000);
	},
});
