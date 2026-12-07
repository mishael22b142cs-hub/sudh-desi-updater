import argparse
import os
import sys
import clean
import update

REQUIRED_FARMER = ["Product name", "Delivered Qnty", "Unit", "Pack Size", "Sale Price", "MRP"]
REQUIRED_PRODUCT = ["parent_product_name", "child_product_name", "price", "mrp_price", "stock", "quantity", "unit"]

def check_columns(df, required, name):
    missing = [c for c in required if c not in df.columns]
    if missing:
        sys.exit(f"ERROR: {name} is missing columns: {missing}")

def main():
    p = argparse.ArgumentParser(description="Update product catalogue from a farmer extract")
    p.add_argument("--product", default=clean.PRODUCT_FILE)
    p.add_argument("--farmer", default=clean.FARMER_FILE)
    p.add_argument("--output", default=update.OUTPUT_FILE)
    p.add_argument("--stock-column", default=update.STOCK_COLUMN,
                   choices=["Delivered Qnty", "Count of Pack"])
    args = p.parse_args()

    for path in (args.product, args.farmer):
        if not os.path.exists(path):
            sys.exit(f"ERROR: file not found: {path}")

    clean.PRODUCT_FILE, clean.FARMER_FILE = args.product, args.farmer
    update.OUTPUT_FILE, update.STOCK_COLUMN = args.output, args.stock_column

    farmer, product = clean.load_files()
    check_columns(farmer, REQUIRED_FARMER, "Farmer file")
    check_columns(product, REQUIRED_PRODUCT, "Product file")
    update.main()

if __name__ == "__main__":
    main()