import re
import warnings
import pandas as pd

warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")  # 🔴 hides the harmless "Unknown extension" warning

FARMER_FILE = "input/Farmer Extract XL.xls"
PRODUCT_FILE = "input/Product Details XL.xls"
SENTINEL = 9_000_000
STOP_WORDS = {"natural", "fresh", "organic"}
UNIT_ALIASES = {"pc": "piece", "pcs": "piece", "pieces": "piece",
                "gm": "g", "gms": "g", "grams": "g", "bunch": "bundle"}

def read_excel_any(path):
    try:
        return pd.read_excel(path, engine="openpyxl")
    except Exception:
        return pd.read_excel(path, engine="xlrd")

def load_files():
    farmer = read_excel_any(FARMER_FILE)
    product = read_excel_any(PRODUCT_FILE)
    farmer.columns = farmer.columns.str.strip()
    product.columns = product.columns.str.strip()
    return farmer, product

def clean_name(name):
    name = str(name).lower()
    name = re.sub(r"\(.*?\)", " ", name)
    name = re.sub(r"\b\d+(\.\d+)?\s*(pc|pcs|piece|pieces|kg|g|gm|gms|ml|ltr|l)\b", " ", name)
    name = re.sub(r"[^a-z0-9 ]", " ", name)
    return " ".join(name.split())

def name_options(name):
    main_part = re.split(r"\s+-\s+", str(name))[0]       # 🔴 "Yellow Capsicum - Natural" -> "Yellow Capsicum"
    options = []
    for part in main_part.split("/"):                    # 🔴 "Palak / Spinach" -> ["palak", "spinach"]
        words = [w for w in clean_name(part).split() if w not in STOP_WORDS]
        if words:
            options.append(" ".join(words))
    return options

def to_base_unit(qty, unit):
    unit = str(unit).strip().lower()
    unit = UNIT_ALIASES.get(unit, unit)
    if unit in ("kg", "kgs"):
        return qty * 1000, "g"
    if unit in ("ltr", "l", "liter", "litre"):
        return qty * 1000, "ml"
    return qty, unit

def size_range(text):
    m = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*(kg|gm|g)\b", str(text).lower())  # 🔴 finds "950 - 1050 gm"
    if not m:
        return None, None
    factor = 1000 if m.group(3) == "kg" else 1
    return float(m.group(1)) * factor, float(m.group(2)) * factor

def to_number(series):
    return pd.to_numeric(series.astype(str).str.replace(",", ""), errors="coerce")

def clean_farmer(df):
    df = df.copy()
    df["clean_name"] = df["Product name"].apply(lambda n: (name_options(n) or [""])[0])
    for col in ["Delivered Qnty", "Sale Price", "MRP", "Pack Size"]:
        df[col] = to_number(df[col])
    sizes = [to_base_unit(q, u) for q, u in zip(df["Pack Size"], df["Unit"])]
    df["size"] = [s[0] for s in sizes]
    df["size_unit"] = [s[1] for s in sizes]
    return df

def clean_product(df):
    df = df.copy()
    df["name_options"] = df["parent_product_name"].apply(name_options)
    for col in ["price", "mrp_price", "stock", "quantity"]:
        df[col] = to_number(df[col])
    sizes = [to_base_unit(q, u) for q, u in zip(df["quantity"], df["unit"])]
    df["size"] = [s[0] for s in sizes]
    df["size_unit"] = [s[1] for s in sizes]
    ranges = df["child_product_name"].apply(size_range)
    df["range_low"] = [r[0] for r in ranges]
    df["range_high"] = [r[1] for r in ranges]
    df["is_sentinel"] = df["stock"] > SENTINEL
    return df

if __name__ == "__main__":
    farmer, product = load_files()
    farmer, product = clean_farmer(farmer), clean_product(product)
    print(farmer[["Product name", "clean_name", "size", "size_unit"]])