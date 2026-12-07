# Sudh Desi – Product Catalogue Updater

Automatically updates the Product Excel using a Farmer Extract Excel:
- **Sale Price** → overwrites `price`
- **MRP** → overwrites `mrp_price`
- **Delivered Quantity** → added to `stock`

All other fields are preserved unchanged.

## How to run
pip install -r requirements.txt
python main.py --product "input/Product Details XL.xls" --farmer "input/Farmer Extract XL.xls"

Optional: `--output <path>` and `--stock-column "Count of Pack"`.

## Approach
1. **Clean** (`clean.py`) – loads both files (handles .xls files that are really .xlsx), lowercases names,
   removes Hindi bracket text, descriptions after " - " and filler words (natural, fresh),
   splits alternative names ("Palak / Spinach"), converts all sizes to g/ml,
   reads weight ranges from variant names ("950 - 1050 gm").
2. **Match** (`match.py`) – fuzzy name matching with RapidFuzz `token_sort_ratio`
   (handles spelling and word-order differences), then pack-size matching to pick the correct variant.
   - score ≥ 90 and one clear variant → **matched** (auto-updated)
   - score 70–89, no variant of that size, or two close candidates → **needs review**
   - score < 70 → **unmatched** (reported as additional products)
3. **Update** (`update.py`) – updates only confident matches and writes one Excel file with sheets:
   Updated Products, Change Log (old vs new), Unmatched, Needs Review, Sentinel Stock Skipped.
4. **Run** (`main.py`) – single command, validates files and required columns, clear error messages.

## Tools
Python, pandas, openpyxl/xlrd, RapidFuzz.

## Assumptions
- Stock values above 9,000,000 are placeholders for "unlimited / not tracked" and are not modified.
- Stock is increased by **Delivered Qnty** as specified. Where the catalogue counts packs
  (e.g. 2 kg = 8 × 250 g packs), `--stock-column "Count of Pack"` can be used instead.
- If a farmer price or quantity is blank, the existing value is kept.
- A warning is logged if a Sale Price is higher than the MRP.

## Results on the sample data
4 matched and updated, 2 flagged for review (Mint Leaves, Rose Apple 250 g – no such variant),
3 unmatched (Cauliflower, Lettuce Green, Beetroot Ooty – not in catalogue). 