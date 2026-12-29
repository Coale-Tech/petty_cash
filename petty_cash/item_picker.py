"""Server side of the Add Multiple Items dialog (``public/js/item_picker.bundle.js``).

The dialog is opened by the ``Add Multiple Items`` button field that ``fixtures/custom_field.json``
puts above the items table of the selling, buying and stock documents. Items come back with the
stock in each leaf warehouse of the document's company that holds any, so the dialog can show a
quantity column per warehouse while the operator picks.
"""

import frappe
from frappe.model import get_permitted_fields
from frappe.query_builder.functions import Coalesce, Count, Sum
from frappe.utils import cint, cstr, flt, nowdate

# Only items flagged for the document's side of the business are offered. Anything else
# (Material Request, Stock Entry) takes every enabled item.
SELLING = {"Quotation", "Sales Order", "Delivery Note", "Sales Invoice"}
BUYING = {"Supplier Quotation", "Purchase Order", "Purchase Receipt", "Purchase Invoice"}
# Always in a result row, so never selected a second time as an operator-chosen column.
BASE_FIELDS = {"item_code", "item_name", "brand", "stock_uom", "is_stock_item", "uom", "total_qty"}


def _warehouses(company):
	"""Leaf, enabled warehouses of ``company``; queried live so a renamed, added or
	disabled warehouse shows up in the dialog without a code change."""
	if not company:
		return []
	return frappe.get_all(
		"Warehouse",
		filters={"company": company, "is_group": 0, "disabled": 0},
		pluck="name",
		order_by="name",
	)


def _prices(price_list, item_codes):
	"""Today's list price per item. Only plain rows (no customer, supplier or batch) are
	shown: a price tied to one of those is not *the* price of the item, and ERPNext's own
	``get_item_details`` fills the real rate when the row lands in the grid anyway."""
	if not (price_list and item_codes):
		return {}
	today = nowdate()
	prices = {}
	for row in frappe.get_all(
		"Item Price",
		filters={
			"price_list": price_list,
			"item_code": ("in", item_codes),
			"customer": ("is", "not set"),
			"supplier": ("is", "not set"),
			"batch_no": ("is", "not set"),
		},
		fields=["item_code", "price_list_rate", "valid_from", "valid_upto"],
		order_by="valid_from asc",
	):
		if (not row.valid_from or cstr(row.valid_from) <= today) and (
			not row.valid_upto or cstr(row.valid_upto) >= today
		):
			prices[row.item_code] = flt(row.price_list_rate)  # latest valid_from wins
	return prices


@frappe.whitelist()
def search_items(
	doctype: str,
	company: str,
	search: str | None = None,
	search_by: str = "free_text",
	in_stock_only: int = 0,
	zero_stock_only: int = 0,
	start: int = 0,
	page_length: int = 25,
	price_list: str | None = None,
	fields: str | list | None = None,
	warehouse: str | None = None,
):
	"""One page of items, the total the filters match, and the warehouse columns.

	``search_by`` narrows the match to ``item_code`` or ``item_name``; anything else
	searches what Coale POS searches (code, name, description, barcode) plus brand. Every
	word of ``search``, split on spaces and "/", must match (AND across words,
	OR across columns). ``in_stock_only`` and ``zero_stock_only`` filter on stock summed
	across the company's warehouses; a service has no Bin and never will, so "in stock"
	keeps it and "zero stock" drops it - the filters are about empty shelves, not about
	untracked items. ``fields`` are extra Item columns picked in Configure Columns; anything
	the user may not read, or that is not a column, is ignored. A Stock Reconciliation also gets
	each item's valuation rate in ``warehouse``, the one being counted.
	"""
	frappe.has_permission("Item", "read", throw=True)
	frappe.has_permission(doctype, "read", throw=True)

	warehouses = _warehouses(company)
	# An all-zero column is noise. Dropping one changes no total.
	holding = set(
		frappe.get_all(
			"Bin",
			filters={"warehouse": ("in", warehouses or [""]), "actual_qty": ("!=", 0)},
			pluck="warehouse",
			distinct=True,
			order_by="warehouse",
		)
	)
	warehouses = [w for w in warehouses if w in holding]
	item = frappe.qb.DocType("Item")
	bin_ = frappe.qb.DocType("Bin")
	# One aggregated join rather than one join per warehouse - a company can have more
	# warehouses than a single MariaDB statement may join. `[""]` matches no warehouse.
	stock = (
		frappe.qb.from_(bin_)
		.select(bin_.item_code, Sum(bin_.actual_qty).as_("qty"))
		.where(bin_.warehouse.isin(warehouses or [""]))
		.groupby(bin_.item_code)
		.as_("stock")
	)
	total_stock = Coalesce(stock.qty, 0)

	query = (
		frappe.qb.from_(item)
		.left_join(stock)
		.on(stock.item_code == item.name)
		.where((item.disabled == 0) & (item.has_variants == 0))
	)
	if doctype in SELLING:
		query = query.where(item.is_sales_item == 1)
	elif doctype in BUYING:
		query = query.where(item.is_purchase_item == 1)
	elif doctype == "Stock Reconciliation":
		query = query.where(item.is_stock_item == 1)

	columns = {
		"item_code": [item.name],
		"item_name": [item.item_name],
	}.get(search_by)
	if not columns:
		columns = [item.name, item.item_name, item.brand, item.description]
		if frappe.db.has_column("Item", "custom_barcode"):  # only where an app adds it
			columns.append(item.custom_barcode)
	for word in (search or "").replace("/", " ").split():
		clause = columns[0].like(f"%{word}%")
		for column in columns[1:]:
			clause |= column.like(f"%{word}%")
		query = query.where(clause)

	# Mutually exclusive on the client, but guarded here too. Zero wins if both arrive.
	if cint(zero_stock_only):
		query = query.where((total_stock == 0) & (item.is_stock_item == 1))
	elif cint(in_stock_only):
		query = query.where((total_stock > 0) | (item.is_stock_item == 0))

	readable = set(get_permitted_fields("Item", ignore_virtual=True)) - BASE_FIELDS
	extra = [item[f] for f in frappe.parse_json(fields or "[]") if f in readable]

	total = query.select(Count(item.name)).run()[0][0]
	items = (
		query.select(
			item.name.as_("item_code"),
			item.item_name,
			item.brand,
			item.stock_uom.as_("uom"),
			item.is_stock_item,
			total_stock.as_("total_qty"),
			*extra,
		)
		.orderby(item.name)
		.limit(cint(page_length))
		.offset(cint(start))
		.run(as_dict=True)
	)

	by_warehouse = {row.item_code: dict.fromkeys(warehouses, 0) for row in items}
	# Valuation is for the count only: selling and buying users don't get it from here.
	rates = {}
	if items and warehouses:
		for row in frappe.get_all(
			"Bin",
			filters={"item_code": ("in", list(by_warehouse)), "warehouse": ("in", warehouses)},
			fields=["item_code", "warehouse", "actual_qty", "valuation_rate"],
		):
			by_warehouse[row.item_code][row.warehouse] = row.actual_qty
			if doctype == "Stock Reconciliation" and row.warehouse == warehouse:
				rates[row.item_code] = row.valuation_rate
	prices = _prices(price_list, list(by_warehouse))
	for row in items:
		row["warehouse_qty"] = by_warehouse[row.item_code]
		row["warehouse_rate"] = rates.get(row.item_code)
		row["price"] = prices.get(row.item_code)

	return {"warehouses": warehouses, "total": total, "items": items}
