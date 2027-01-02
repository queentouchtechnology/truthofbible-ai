frappe.query_reports["Gate XP History"] = {
	filters: [
		{ fieldname: "user", label: __("User"), fieldtype: "Link", options: "User" },
		{ fieldname: "from_date", label: __("From Date"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), -30), reqd: 1 },
		{ fieldname: "to_date", label: __("To Date"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		// the same names as KINDS in gate/history.py
		{ fieldname: "kind", label: __("Kind"), fieldtype: "Select", options: ["", "Ride or gift", "Bought", "Given back", "From properties"] },
	],
	formatter(value, row, column, data, default_formatter) {
		if (data && ["xp_spent", "xp_back"].includes(column.fieldname) && !data[column.fieldname]) return "";
		const shown = default_formatter(value, row, column, data);
		if (column.fieldname === "xp_spent") return `<span class="text-danger">${shown}</span>`;
		if (column.fieldname === "xp_back") return `<span class="text-success">${shown}</span>`;
		return shown;
	},
};
