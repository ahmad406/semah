frappe.query_reports["RTL DN Excel"] = {
	filters: [
		{
			fieldname: "from_date",
			label: __("From Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
		{
			fieldname: "to_date",
			label: __("To Date"),
			fieldtype: "Date",
			default: frappe.datetime.get_today(),
			reqd: 1,
		},
		{
			fieldname: "customer",
			label: __("Customer"),
			fieldtype: "Link",
			options: "Customer",
		},
		{
			fieldname: "item_belong_to",
			label: __("Item belong to"),
			fieldtype: "Link",
			options: "Customer",
		},
		{
			fieldname: "sub_customer",
			label: __("Sub Customer"),
			fieldtype: "Data",
		},
		{
			fieldname: "delivery_note",
			label: __("Delivery Note ID"),
			fieldtype: "Link",
			options: "Delivery Note",
		},
	],
};
