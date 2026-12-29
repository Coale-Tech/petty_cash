# Petty Cash

[![CI](https://github.com/Coale-Tech/petty_cash/actions/workflows/ci.yml/badge.svg)](https://github.com/Coale-Tech/petty_cash/actions/workflows/ci.yml)
[![Linters](https://github.com/Coale-Tech/petty_cash/actions/workflows/linters.yml/badge.svg)](https://github.com/Coale-Tech/petty_cash/actions/workflows/linters.yml)
![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue)

Available on the Frappe Cloud Marketplace. User guide: [docs/user](docs/user/index.md). Changes: [CHANGELOG.md](CHANGELOG.md).

![Petty Cash dashboard](docs/user/screenshots/dashboard.png)

## Overview

Imprest-style petty cash console for ERPNext v16, as a single Desk page (`/desk/petty-cash`).
Every money movement is a native ERPNext voucher; the balance is the GL balance of the
petty cash account (`erpnext.accounts.utils.get_balance_on`), so nothing keeps a second copy
of a number.

Each cost centre runs its own float (**Petty Cash Float**, named after the cost centre, with its own cash
account). The page header has a float selector; every voucher row it creates carries that cost centre.

| Tab | What it does |
|---|---|
| Dashboard | Balance, replenishment status (below the trigger), today's spend, quick actions, recent transactions |
| Transactions | Petty cash GL rows: date/type filters, paging (25/50/100), In/Out/Net totals, CSV export |
| Journal Entries | Create a balanced JE against petty cash; recent JEs that touch the account |
| Payments | Payment Entries paid from petty cash |
| Replenishments | Replenishment requests (draft Bank Entries for the Accounts Manager to submit) |
| Settings | The selected float: cost centre, imprest amount, trigger, accounts, expense templates, controls; **New Float** |

Multi-company and multi-cost-centre rules:

- A float belongs to one company (taken from its cost centre); its accounts must be that company's. Every voucher is posted in that company.
- One float per cost centre, each with its own cash account (the account is unique, and the balance is the GL balance of that account).
- The Journal Entries tab posts in the float's company, must include the float's petty cash account, and rejects accounts or cost centres of another company.

Quick actions:

- **Record Expense** - submits a Cash Entry Journal Entry from an expense template (debit the template's expense account, credit petty cash). The Cost Center field defaults to the float's own; pick another non-group cost centre of the same company to charge a shared cash box to a different cost centre
- **Pay Supplier** - submits a Payment Entry from petty cash, allocated against the supplier's outstanding Purchase Invoices
- **Replenish Cash** - submits a Bank Entry from the replenishment bank account back up to the imprest amount

#### Requirements

ERPNext v16.

#### Configure

1. Create a non-group **Cash** account per float (e.g. `Petty Cash - Main - ABBR` under `Cash In Hand`).
2. Open **Petty Cash -> Settings** (or `/desk/petty-cash-float/new`), pick the cost centre, petty cash account,
   replenishment bank account, imprest amount and trigger, then save. Repeat with **New Float** for each cost centre.
   Saving with a company and an empty template table seeds six expense templates (Fuel & Transport, Airtime & Data,
   Office Supplies, Cleaning & Consumables, Repairs & Maintenance, Miscellaneous) mapped to the standard
   chart's expense accounts; templates whose account is missing fall back to the default expense account.
3. Give the person who holds the float the **Petty Cash Custodian** role plus **Accounts User**
   (vouchers are submitted with the user's own permissions). To limit a custodian to their own float, add a
   **User Permission** on their Cost Center.

#### Roles

| Role | Access |
|---|---|
| System Manager | everything |
| Accounts Manager | page + floats read/write/create |
| Petty Cash Custodian | page + float read; the Settings tab is visible only if "Allow Cashiers to View Settings" is on |

#### Customer Statement

- Report **Customer Statement** (Selling sidebar; also **View -> Customer Statement**
  on the Customer form): opening balance, invoices/payments/returns with running balance, ageing.
- **Statement PDF** renders the `Customer Statement` print format (Chrome PDF generator) with the issuer's logo,
  address, tax ID and contacts from the Company and the first company Bank Account as payment details.
  Styled on Espresso tokens (`print.bundle.css` variables, Inter) with a running head and paged footer.

#### Add Multiple Items

- The native **Add multiple** button under the items table of Quotation, Sales Order/Invoice, Delivery Note,
  Supplier Quotation, Purchase Order/Receipt/Invoice, Material Request and Stock Entry (and a new one on Stock
  Reconciliation, where **Counted Qty** starts blank to keep the current stock, accepts 0, and rows go in the
  Default Warehouse) opens a **Select
  Items** dialog instead of the one-at-a-time link selector: search by Item Code / Item Name / Free Text (code,
  name, description, brand, barcode; every word must match, up to 200 rows shown), **Item in Stock** / **Zero Stock Only** filters, a resizable table whose columns follow the
  document (stock per warehouse that holds any and Total Qty; Selling or Buying Price; Last Purchase Rate
  when buying; Current Qty and Valuation Rate of the counted warehouse on a reconciliation), tick rows and
  set quantities, **Add Selected Items**,
  double-click to add one row. The gear in the table header configures columns like a child table: remove,
  reorder, set widths, add any Item field, reset to default; saved per user and doctype.
  Selections survive new searches. No second button, no Custom Field. BOM,
  Opportunity and Blanket Order keep the native selector.
- Sales Invoice and Delivery Note refuse items with no stock (skipped items are listed), and pick the warehouse
  with the most stock. Existing rows for the same item get their quantity increased.
- Selling documents list only sales items, buying documents only purchase items. Price = list rate from the
  document's price list; the row's real rate still comes from ERPNext's `get_item_details` when it lands.

#### Notes

- Assets are bundled as `petty_cash_desk.bundle.{js,css}`; bundle names are bench-wide, so another app's
  `petty_cash.bundle.*` cannot shadow them.
- Cannot be installed on a site that already defines the `Petty Cash Float` / `Petty Cash Expense Template`
  doctypes, the `petty-cash` page, or a `Customer Statement` report/print format.
- Upgrading from the single `Petty Cash Settings` doctype: `migrate` turns it into a float on the company's
  default cost centre.

#### License

gpl-3.0
