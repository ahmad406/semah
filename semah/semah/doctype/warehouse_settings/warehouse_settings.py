import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import validate_email_address

ALLOWED_EXEMPT_DOCTYPES = {"Stock Entry", "Delivery Request", "Delivery Note", "Preparation Order Note"}


class WarehouseSettings(Document):
	def validate(self):
		if (self.overdue_days or 0) < 0 or (self.warning_days_before or 0) < 0:
			frappe.throw(_("Days cannot be negative."))
		if self.overdue_days and (self.warning_days_before or 0) >= self.overdue_days:
			frappe.throw(_("Warning days must be less than No of Days."))
		self.recipients = clean_emails(self.recipients)
		self.cc = clean_emails(self.cc)
		if self.warning_days_before and not (self.recipients and self.email_template):
			frappe.throw(_("Recipients and Email Template are required to send the warning mail."))
		for row in self.exempt_doctypes or []:
			if row.document_type not in ALLOWED_EXEMPT_DOCTYPES:
				frappe.throw(
					_("Row {0}: {1} is not an allowed DocType for exemption. Allowed: {2}").format(
						row.idx,
						frappe.bold(row.document_type),
						", ".join(sorted(ALLOWED_EXEMPT_DOCTYPES)),
					)
				)


def clean_emails(value):
	emails = [e.strip() for e in (value or "").replace("\n", ",").split(",") if e.strip()]
	invalid = [e for e in emails if not validate_email_address(e, throw=False)]
	if invalid:
		frappe.throw(_("Invalid email address(es): {0}").format(", ".join(invalid)))
	return ", ".join(emails)
