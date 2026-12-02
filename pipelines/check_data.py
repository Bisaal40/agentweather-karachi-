import os
import pandas as pd

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
csv_path = os.path.join(ROOT_DIR, "data", "karachi_historical_6m.csv")

df = pd.read_csv(csv_path)

print("=== 1. Dataset Shape (Rows, Columns) ===")
print(df.shape)

print("\n=== 2. First 5 Rows (df.head()) ===")
print(df.head())

print("\n=== 3. Missing Values Count (df.isna().sum()) ===")
print(df.isna().sum())

print("\n=== 4. Summary Statistics (df.describe()) ===")
print(df.describe().round(2))
