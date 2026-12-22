frappe.ui.form.on("TOB Coupon Offer", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.status === "Sent" || frm.doc.status === "Sending") return;
		frm.add_custom_button(__("Send coupons"), () => {
			const who = frm.doc.audience === "Everyone" ? __("everyone (one shared code)") : __("{0} people", [(frm.doc.people || []).length]);
			frappe.confirm(__("Make the coupons in the shop and give them to {0}?", [who]), () => {
				frm.call({ method: "truth_of_bible.truth_of_bible.doctype.tob_coupon_offer.tob_coupon_offer.send", args: { name: frm.doc.name }, freeze: true })
					.then(() => frm.reload_doc());
			});
		}).addClass("btn-primary");
	},
});
