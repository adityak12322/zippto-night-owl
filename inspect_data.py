from pathlib import Path
import json
import pandas as pd

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

DATA_DIR = Path("data")
OUT_FILE = Path("schema_dump.txt")

lines = []

def log(text=""):
    lines.append(str(text))

for name in ["README.md", "questions.md", "cost_sheet.json"]:
    p = DATA_DIR / name
    if p.exists():
        log(f"\n{'='*60}\nFILE: {name}\n{'='*60}")
        if name.endswith(".json"):
            data = json.loads(p.read_text(encoding="utf-8"))
            log(json.dumps(data, indent=2))
        else:
            log(p.read_text(encoding="utf-8"))

for csv_path in sorted(DATA_DIR.glob("*.csv")):
    log(f"\n{'='*60}\nCSV: {csv_path.name}\n{'='*60}")
    df = pd.read_csv(csv_path, low_memory=False)
    log(f"Shape: {df.shape[0]:,} rows x {df.shape[1]} cols")
    log(f"Columns & dtypes:\n{df.dtypes.to_string()}")
    log(f"\nNull counts:\n{df.isna().sum().to_string()}")
    log(f"\nFirst 5 rows:\n{df.head(5).to_string(index=False)}")

    num_cols = df.select_dtypes(include="number").columns
    for col in df.columns:
        if col in num_cols:
            continue
        uniq = df[col].dropna().unique()
        if len(uniq) <= 25:
            log(f"\nUnique [{col}] ({len(uniq)}): {list(uniq)}")
        else:
            log(f"\nSample [{col}] ({len(uniq):,} unique): {list(uniq[:5])}")

    if len(num_cols) > 0:
        log(
            f"\nNumeric summary:\n"
            f"{df[num_cols].describe().loc[['min', 'mean', 'max']].round(2).to_string()}"
        )

OUT_FILE.write_text("\n".join(lines), encoding="utf-8")
print(f"Done! Output saved to {OUT_FILE.resolve()}")