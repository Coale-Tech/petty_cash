# Add Multiple Items

The native **Add multiple** button under the items table of Quotation, Sales Order, Sales Invoice, Delivery Note, Supplier Quotation, Purchase Order, Purchase Receipt, Purchase Invoice, Material Request, Stock Entry and Stock Reconciliation opens a **Select Items** dialog.

![Select Items](screenshots/select-items-dialog.png)

- Search by Item Code, Item Name or Free Text (every word must match).
- **Item in Stock** and **Zero Stock Only** filters.
- Columns follow the document:

  | Document | Columns besides Item Code, Item Name, Brand, Qty and UOM |
  |---|---|
  | Quotation, Sales Order, Delivery Note, Sales Invoice | Stock per warehouse, Selling Price, Total Qty |
  | Supplier Quotation, Purchase Order, Purchase Receipt, Purchase Invoice | Stock per warehouse, Buying Price, Last Purchase Rate, Total Qty |
  | Stock Entry, Material Request | Stock per warehouse, Total Qty (and a price if the document has a price list) |
  | Stock Reconciliation | Current Qty and Valuation Rate of the Default Warehouse |

- Only warehouses that hold stock get a column.
- The gear in the table header removes, adds, reorders and resizes columns, per user and document type.
- Tick rows and set quantities, then **Add Selected Items**; double-click adds one row. Selections survive new searches.
- An item already in the table gets the new quantity instead of a second row.
- Sales Invoice and Delivery Note refuse items with no stock (skipped items are listed) and pick the warehouse with the most stock.
- Selling documents list only sales items; buying documents only purchase items.
- On a Stock Reconciliation, set the **Default Warehouse** first. **Counted Qty** starts blank, which keeps the current stock; 0 is a real count.

BOM, Opportunity and Blanket Order keep the native selector.
