import os
import pandas as pd
from clean import load_files, clean_farmer, clean_product, to_number
from match import match_all

OUTPUT_FILE = "output/Updated_Product.xlsx"
STOCK_COLUMN = "Delivered Qnty"   # 🔴 change to "Count of Pack" to add packs instead

def apply_updates(product_raw, product, farmer, matches):
    updated = product_raw.copy()                                  # 🔴 copy of original: every other column stays untouched
    updated[["price", "mrp_price", "stock"]] = product[["price", "mrp_price", "stock"]]  # numbers, not text
    log, sentinel = [], []

    for i, m in matches.iterrows():
        if m["status"] != "matched":
            continue                                              # 🔴 only auto-update confident matches
        f = farmer.iloc[i]
        idx = int(m["product_index"])
        old_price, old_mrp, old_stock = product.at[idx, "price"], product.at[idx, "mrp_price"], product.at[idx, "stock"]

        new_price = f["Sale Price"] if pd.notna(f["Sale Price"]) else old_price   # 🔴 blank farmer value -> keep old
        new_mrp = f["MRP"] if pd.notna(f["MRP"]) else old_mrp
        delivered = f[STOCK_COLUMN] if pd.notna(f[STOCK_COLUMN]) else 0

        if product.at[idx, "is_sentinel"]:
            new_stock = old_stock                                 # 🔴 fake stock: don't touch, just report
            sentinel.append({"product": m["catalogue_name"], "variant": m["variant"],
                             "stock": old_stock, "delivered_not_added": delivered})
        else:
            new_stock = old_stock + delivered                     # 🔴 add delivery to existing stock

        updated.at[idx, "price"] = new_price
        updated.at[idx, "mrp_price"] = new_mrp
        updated.at[idx, "stock"] = new_stock

        log.append({"farmer_name": m["farmer_name"], "catalogue_name": m["catalogue_name"],
                    "variant": m["variant"], "old_price": old_price, "new_price": new_price,
                    "old_mrp": old_mrp, "new_mrp": new_mrp, "old_stock": old_stock,
                    "delivered": delivered, "new_stock": new_stock,
                    "warning": "sale price is higher than MRP" if new_price > new_mrp else ""})
    return updated, pd.DataFrame(log), pd.DataFrame(sentinel)

def main():
    farmer_raw, product_raw = load_files()
    farmer, product = clean_farmer(farmer_raw), clean_product(product_raw)
    farmer["Count of Pack"] = to_number(farmer["Count of Pack"])
    matches = match_all(farmer, product)

    updated, change_log, sentinel = apply_updates(product_raw, product, farmer, matches)

    report = pd.concat([matches.drop(columns=["product_index"]),
                        farmer[["Delivered Qnty", "Sale Price", "MRP"]]], axis=1)
    unmatched = report[report["status"] == "unmatched"]
    review = report[report["status"] == "review"]

    os.makedirs("output", exist_ok=True)
    with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as w:    # 🔴 one Excel file, several sheets
        updated.to_excel(w, sheet_name="Updated Products", index=False)
        change_log.to_excel(w, sheet_name="Change Log", index=False)
        unmatched.to_excel(w, sheet_name="Unmatched", index=False)
        review.to_excel(w, sheet_name="Needs Review", index=False)
        sentinel.to_excel(w, sheet_name="Sentinel Stock Skipped", index=False)

    print(change_log[["farmer_name", "old_price", "new_price", "old_mrp", "new_mrp", "old_stock", "new_stock"]])
    print(f"\nMatched: {len(change_log)} | Review: {len(review)} | Unmatched: {len(unmatched)}")
    print(f"Saved: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()