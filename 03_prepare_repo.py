from pathlib import Path
import pandas as pd

clean_dir = Path("cleaned")
csv_path = clean_dir / "orders_delivered.csv"
pq_path = clean_dir / "orders_delivered.parquet"

df = pd.read_csv(csv_path, low_memory=False)
df.to_parquet(pq_path, index=False, compression="snappy")

csv_mb = csv_path.stat().st_size / (1024 * 1024)
pq_mb = pq_path.stat().st_size / (1024 * 1024)
print(f"CSV: {csv_mb:.1f} MB  -->  Parquet: {pq_mb:.1f} MB")

requirements = "\n".join([
    "pandas>=2.2.0",
    "numpy>=1.26.0",
    "scipy>=1.13.0",
    "plotly>=5.22.0",
    "streamlit>=1.38.0",
    "duckdb>=1.0.0",
    "pyarrow>=16.0.0",
]) + "\n"
Path("requirements.txt").write_text(requirements, encoding="utf-8")

gitignore = "\n".join([
    ".venv/",
    "__pycache__/",
    "*.pyc",
    ".DS_Store",
    "Thumbs.db",
    "data/",
    "cleaned/orders_delivered.csv",
    "cleaned/orders_cancelled.csv",
    "cleaned/orders_refunded.csv",
    "schema_dump.txt",
    "audit_report.txt",
    "results_dump.txt",
]) + "\n"
Path(".gitignore").write_text(gitignore, encoding="utf-8")

print("Created requirements.txt and .gitignore successfully.")