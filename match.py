import pandas as pd
from rapidfuzz import fuzz
from clean import load_files, clean_farmer, clean_product

AUTO = 90
REVIEW = 70

def name_score(farmer_name, options):
    return max((fuzz.token_sort_ratio(farmer_name, o) for o in options), default=0)  # 🔴 best score among "palak", "spinach"

def find_match(f, product):
    scores = product["name_options"].apply(lambda opts: name_score(f["clean_name"], opts))
    candidates = product[scores >= REVIEW].copy()
    candidates["score"] = scores[scores >= REVIEW]
    if candidates.empty:
        return None, 0, "unmatched", "no similar product name"

    exact = (candidates["size"] == f["size"]) & (candidates["size_unit"] == f["size_unit"])
    in_range = (candidates["range_low"] <= f["size"]) & (candidates["range_high"] >= f["size"]) & (f["size_unit"] == "g")  # 🔴 1000 g inside 950-1050
    same_size = candidates[exact | in_range]
    if same_size.empty:
        best = candidates.sort_values("score", ascending=False).iloc[0]
        return best.name, best["score"], "review", "name found, but no variant of this size"

    same_size = same_size.sort_values("score", ascending=False)
    best = same_size.iloc[0]
    if len(same_size) > 1 and same_size.iloc[1]["score"] >= best["score"] - 5:
        return best.name, best["score"], "review", "two or more close matches"
    if best["score"] >= AUTO:
        return best.name, best["score"], "matched", ""
    return best.name, best["score"], "review", "name similarity is low"

def match_all(farmer, product):
    rows = []
    for _, f in farmer.iterrows():
        idx, score, status, reason = find_match(f, product)
        rows.append({
            "farmer_name": f["Product name"],
            "farmer_size": f"{f['size']:g} {f['size_unit']}",
            "product_index": idx,
            "catalogue_name": "" if idx is None else product.at[idx, "parent_product_name"],
            "variant": "" if idx is None else product.at[idx, "child_product_name"],
            "score": round(score),
            "status": status,
            "reason": reason,
        })
    return pd.DataFrame(rows)

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 20)
    farmer, product = load_files()
    farmer, product = clean_farmer(farmer), clean_product(product)
    print(match_all(farmer, product).drop(columns=["product_index"]))