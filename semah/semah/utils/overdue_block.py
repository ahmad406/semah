import frappe
from frappe import _
from frappe.utils import add_days, date_diff, today


def get_overdue_days():
	return frappe.db.get_single_value("Warehouse Settings", "overdue_days") or 0


def get_date_field():
	based_on = frappe.db.get_single_value("Warehouse Settings", "overdue_based_on")
	return "posting_date" if based_on == "Invoice Date" else "due_date"


def get_blocking_invoices(customer, days=None):
	days = get_overdue_days() if days is None else days
	if not customer or not days:
		return []
	date_field = get_date_field()
	return frappe.get_all(
		"Sales Invoice",
		filters={
			"customer": customer,
			"docstatus": 1,
			"outstanding_amount": [">", 0],
			date_field: ["<=", add_days(today(), -days)],
		},
		fields=["name", "posting_date", "due_date", "outstanding_amount"],
		order_by=date_field,
	)


def _get_exempt_customers(settings):
	return {row.customer for row in (settings.exempt_customers or [])}


def _get_exempt_doctypes(settings):
	return {row.document_type for row in (settings.exempt_doctypes or [])}


def assert_no_overdue_invoices(customer):
	settings = frappe.get_cached_doc("Warehouse Settings")
	if customer in _get_exempt_customers(settings):
		return
	invoices = get_blocking_invoices(customer)
	if not invoices:
		return
	days = settings.overdue_days or 0
	date_field = get_date_field()
	date_label = _("invoice date") if date_field == "posting_date" else _("due date")
	rows = ", ".join(
		_("{0} ({1} {2}, {3} days)").format(
			i.name, date_label, i[date_field], date_diff(today(), i[date_field])
		)
		for i in invoices
	)
	frappe.throw(
		_("Customer {0} has Sales Invoice(s) unpaid for more than {1} days after {2}: {3}").format(
			frappe.bold(customer), days, date_label, rows
		),
		title=_("Overdue Invoices"),
	)


def validate_stock_entry(doc, method=None):
	settings = frappe.get_cached_doc("Warehouse Settings")
	if "Stock Entry" in _get_exempt_doctypes(settings):
		return
	if doc.stock_entry_type == "Material Receipt":
		assert_no_overdue_invoices(doc.get("customer_nm"))


def validate_customer_doc(doc, method=None):
	settings = frappe.get_cached_doc("Warehouse Settings")
	if doc.doctype in _get_exempt_doctypes(settings):
		return
	assert_no_overdue_invoices(doc.customer)


def send_warning_mails():
	settings = frappe.get_cached_doc("Warehouse Settings")
	days, before = settings.overdue_days or 0, settings.warning_days_before or 0
	if not (days and before and settings.recipients and settings.email_template):
		return

	exempt_customers = _get_exempt_customers(settings)
	template = frappe.get_doc("Email Template", settings.email_template)
	recipients = [e.strip() for e in settings.recipients.split(",") if e.strip()]
	cc = [e.strip() for e in (settings.cc or "").split(",") if e.strip()]
	warning_after = days - before
	date_field = get_date_field()

	invoices = frappe.get_all(
		"Sales Invoice",
		filters={
			"docstatus": 1,
			"outstanding_amount": [">", 0],
			date_field: add_days(today(), -warning_after),
		},
		fields=[
			"name",
			"customer",
			"customer_name",
			"posting_date",
			"due_date",
			"outstanding_amount",
			"currency",
		],
		order_by="customer, name",
	)
	by_customer = {}
	for invoice in invoices:
		by_customer.setdefault(invoice.customer, []).append(invoice)

	for customer, rows in by_customer.items():
		if customer in exempt_customers:
			continue
		marker = f"owm-{customer}-{today()}"
		if frappe.db.exists(
			"Email Queue",
			{"reference_doctype": "Customer", "reference_name": customer, "message": ["like", f"%{marker}%"]},
		):
			continue
		context = {
			"customer": customer,
			"customer_name": rows[0].customer_name or customer,
			"invoices": rows,
			"total_outstanding": sum(r.outstanding_amount for r in rows),
			"currency": rows[0].currency,
			"days_before_block": before,
			"overdue_days": days,
			"block_date": add_days(rows[0][date_field], days),
		}
		mail = template.get_formatted_email(context)
		try:
			frappe.sendmail(
				recipients=recipients,
				cc=cc,
				subject=mail["subject"],
				message=mail["message"] + f'<span style="display:none">{marker}</span>',
				reference_doctype="Customer",
				reference_name=customer,
			)
		except Exception:
			frappe.log_error(frappe.get_traceback(), f"Overdue warning mail failed: {customer}")
