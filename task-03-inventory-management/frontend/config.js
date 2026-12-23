export default {
  title: "Stockroom", label: "product", route: "/products", mark: "ST",
  description: "Check stock levels and record what comes in or goes out.",
  search: "Search product or SKU", identity: "sku",
  fields: [
    ["sku", "SKU"], ["name", "Product name"], ["category", "Category"], ["unit", "Unit"],
    ["reorder", "Reorder level", "number", 0], ["opening", "Opening stock", "number", 0],
  ],
  columns: [["sku", "SKU"], ["name", "Product"], ["category", "Category"], ["stock", "On hand"], ["level", "Stock status"]],
};
