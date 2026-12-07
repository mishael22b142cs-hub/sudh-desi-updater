import pandas as pd
from clean import load_files, clean_product

pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 20)
pd.set_option("display.max_rows", 300)

_, product = load_files()
product = clean_product(product)

words = ["cauli", "gobi", "गोभी", "palak", "spinach", "पालक", "lettuce",
         "beet", "चुकंदर", "rose apple", "jamb", "papaya", "capsicum",
         "banana", "mint", "pudina", "पुदीना"]

for w in words:
    hits = product[product["parent_product_name"].str.lower().str.contains(w, na=False)]  # 🔴 rows whose name contains this word
    print(f"\n=== {w}: {len(hits)} rows ===")
    if len(hits):
        print(hits[["parent_product_name", "child_product_name", "quantity",
                    "unit", "size", "size_unit", "price", "stock"]].to_string())