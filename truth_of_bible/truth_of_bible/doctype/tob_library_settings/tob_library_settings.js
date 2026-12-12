frappe.ui.form.on("TOB Library Settings", {
	refresh(frm) {
		const call = (method, args, confirmText) => {
			const go = () => frappe.call({method: `truth_of_bible.library.engine.${method}`, args, freeze: true})
				.then(r => {
					const m = r.message;
					if (m && typeof m === "object" && "bibles" in m) {
						frappe.msgprint({title: __("Dry run"), message:
							`${m.bibles} Bibles · ${m.modules} modules<br>library.json: ${m.library_json_changes ? __("would change") : __("no change")}` +
							`<br>databases.json: ${m.databases_json_changes ? __("would change") : __("no change")}` +
							(m.problems && m.problems.length ? `<br><b>${__("Problems")}:</b> ${m.problems.map(frappe.utils.escape_html).join("<br>")}` : "")});
					} else {
						frappe.msgprint(typeof m === "object" ? m.message : m);
					}
					frm.reload_doc();
				});
			confirmText ? frappe.confirm(confirmText, go) : go();
		};
		frm.add_custom_button(__("Dry run"), () => call("dry_run"), __("Lists"));
		frm.add_custom_button(__("Publish now"), () => call("publish_now"), __("Lists"));
		frm.add_custom_button(__("Import current lists"), () =>
			call("import_current", {}, __("Create one row per Bible from today's library.json and databases.json? Runs once.")), __("Lists"));
		frm.add_custom_button(__("Bibles"), () => frappe.set_route("List", "TOB Library Module"));
		frm.add_custom_button(__("Published versions"), () => frappe.set_route("List", "TOB Library Publish"));
	},
});
