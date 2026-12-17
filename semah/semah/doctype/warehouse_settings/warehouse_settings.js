frappe.ui.form.on("Warehouse Settings", {
	setup(frm) {
		frm.set_query("document_type", "exempt_doctypes", () => ({
			filters: {
				name: ["in", ["Stock Entry", "Delivery Request", "Delivery Note", "Preparation Order Note"]],
			},
		}));
	},
});
