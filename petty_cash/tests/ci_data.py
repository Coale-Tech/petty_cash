"""Records the server tests need on a bare CI site: ``bench execute petty_cash.tests.ci_data.make``.
Without them the tests skip and CI passes having checked nothing."""

import frappe

COMPANY = "_Test Company"


def make():
	frappe.flags.in_test = frappe.in_test = True
	# Importing it seeds ERPNext's test companies, warehouses, accounts and price lists.
	import erpnext.tests.utils

	if frappe.db.count("Petty Cash Float"):
		return
	cash = {"company": COMPANY, "account_type": "Cash", "is_group": 0}
	frappe.get_doc(
		{
			"doctype": "Petty Cash Float",
			"company": COMPANY,
			"cost_center": frappe.db.get_value("Cost Center", {"company": COMPANY, "is_group": 0}),
			"petty_cash_account": frappe.db.get_value("Account", cash),
		}
	).insert()
