frappe.ui.form.on("TOB Library Publish", {
	refresh(frm) {
		frm.add_custom_button(__("Restore this version"), () =>
			frappe.confirm(__("Put these lists back on the server now? Auto-publish will pause so they stay."), () =>
				frappe.call({method: "truth_of_bible.library.engine.restore", args: {log_name: frm.doc.name}, freeze: true})
					.then(r => frappe.msgprint(r.message))));
	},
});
