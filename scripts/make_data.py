"""Tao lai housing.csv (California Housing, 20.640 x 9) neu lo xoa.

Chay tu thu muc goc cua repo:  python scripts/make_data.py
"""
from pathlib import Path

from sklearn.datasets import fetch_california_housing

out = Path(__file__).resolve().parent.parent / "housing.csv"
data = fetch_california_housing(as_frame=True)
df = data.frame.rename(columns={"MedHouseVal": "price"})
df.to_csv(out, index=False)
print("Saved", out, df.shape)
