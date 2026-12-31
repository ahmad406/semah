import frappe
from frappe import _


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return get_columns(), get_data(filters)


def get_columns():
	columns = [
		("name", "Delivery Note ID", "Link", 180),
		("sub_customer", "Sub Customer", "Data", 150),
		("item_belong_to", "Item belong to", "Data", 160),
		("sku", "SKU", "Data", 110),
		("item_code", "Item Code", "Link", 140),
		("item_name", "Item Description", "Data", 280),
		("uom", "UNIT", "Data", 70),
		("qty", "Quantity", "Float", 100),
		("manufacture_date", "Manufacture Date", "Date", 120),
		("expiry_date", "Expiry Date", "Date", 110),
		("bin_location", "Bin Location", "Data", 120),
		("pallet", "Pallet", "Data", 120),
		("order_number", "Order Number", "Data", 160),
		("transaction_no", "Transaction No", "Data", 140),
	]
	options = {"name": "Delivery Note", "item_code": "Item"}

	return [
		{
			"fieldname": fieldname,
			"label": _(label),
			"fieldtype": fieldtype,
			"options": options.get(fieldname),
			"width": width,
		}
		for fieldname, label, fieldtype, width in columns
	]


def get_data(filters):
	conditions = ["dn.docstatus = 1", "dn.is_return = 0"]

	if filters.from_date:
		conditions.append("dn.posting_date >= %(from_date)s")
	if filters.to_date:
		conditions.append("dn.posting_date <= %(to_date)s")
	if filters.customer:
		conditions.append("dn.customer = %(customer)s")
	if filters.item_belong_to:
		conditions.append("i.customer_ = %(item_belong_to)s")
	if filters.sub_customer:
		filters.sub_customer_like = f"%{filters.sub_customer}%"
		conditions.append("coalesce(nullif(dn.sub_customer, ''), sd.sub_customer) like %(sub_customer_like)s")
	if filters.delivery_note:
		conditions.append("dn.name = %(delivery_note)s")

	return frappe.db.sql(
		f"""
		select
			dn.name,
			coalesce(nullif(dn.sub_customer, ''), sd.sub_customer) as sub_customer,
			i.customer_ as item_belong_to,
			i.sku,
			sd.item_code,
			i.item_name,
			i.stock_uom as uom,
			sd.delivery_qty as qty,
			sd.manufacture_date,
			sd.expiry_date,
			sd.bin_location_name as bin_location,
			sd.pallet,
			dn.order_number,
			dn.transaction_no
		from `tabDelivery Note` dn
		inner join `tabNote Storage detail` sd
			on sd.parent = dn.name and sd.parenttype = 'Delivery Note'
		left join `tabItem` i on i.name = sd.item_code
		where {" and ".join(conditions)}
		order by dn.posting_date desc, dn.name desc, sd.idx
		""",
		filters,
		as_dict=True,
	)
