# ============================================================
# engine.py — procurement data prep & aggregations
# ============================================================
import re

import numpy as np
import pandas as pd


class DataError(ValueError):
    pass

CANON = {"sno": "s_no", "po": "po_no", "podate": "po_date", "product": "product",
         "qty": "qty", "price": "price", "poamount": "po_amount", "vendor": "vendor",
         "status": "status", "inventoryin": "inv_in", "inventoryout": "inv_out",
         "balance": "balance"}
REQUIRED = ["po_date", "qty", "price", "po_amount", "vendor", "status"]


def read_any(file_obj, name):
    if str(name).lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(file_obj)
    return pd.read_csv(file_obj)


def validate(df: pd.DataFrame) -> pd.DataFrame:
    ren = {c: CANON.get(re.sub(r"[\s#_.]+", "", str(c)).lower(), c) for c in df.columns}
    df = df.rename(columns=ren)
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise DataError(f"Missing required column(s): <b>{', '.join(missing)}</b>. "
                        "See the Data Structure tab, or download the template.")
    for c in ("qty", "price", "po_amount", "inv_in", "inv_out", "balance"):
        if c in df.columns:
            v = df[c]
            if v.dtype == object:
                v = v.astype(str).str.replace(r"[,%\s€$£]", "", regex=True).replace({"nan": None, "": None})
            df[c] = pd.to_numeric(v, errors="coerce")
    dt = pd.to_datetime(df["po_date"], errors="coerce", format="mixed", dayfirst=True)
    if dt.isna().all():
        dt = pd.to_datetime(df["po_date"], errors="coerce")
    df["po_date"] = dt
    df = df.dropna(subset=["po_date", "po_amount"])
    df["vendor"] = df["vendor"].astype(str).str.strip()
    df["status"] = df["status"].astype(str).str.strip().str.title()
    if "product" in df.columns:
        df["product"] = df["product"].astype(str).str.strip()
    if len(df) < 20:
        raise DataError(f"At least ~20 purchase orders are needed for meaningful analytics (found {len(df)}).")
    return df.sort_values("po_date").reset_index(drop=True)


def kpis(df: pd.DataFrame) -> dict:
    return {
        "spend": df["po_amount"].sum(),
        "pos": len(df),
        "vendors": df["vendor"].nunique(),
        "avg_po": df["po_amount"].mean(),
        "fill_rate": (df["status"].eq("Received").mean() * 100) if df["status"].nunique() else np.nan,
        "products": df["product"].nunique() if "product" in df.columns else 0,
    }


def by_vendor(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("vendor").agg(spend=("po_amount", "sum"), pos=("po_amount", "size"),
                                 avg_po=("po_amount", "mean")).reset_index()
    return g.sort_values("spend", ascending=False).reset_index(drop=True)


def by_product(df: pd.DataFrame) -> pd.DataFrame:
    if "product" not in df.columns:
        return pd.DataFrame()
    g = df.groupby("product").agg(spend=("po_amount", "sum"), qty=("qty", "sum"),
                                  pos=("po_amount", "size")).reset_index()
    return g.sort_values("spend", ascending=False).reset_index(drop=True)


def monthly(df: pd.DataFrame) -> pd.DataFrame:
    m = df.set_index("po_date").resample("MS").agg(spend=("po_amount", "sum"), pos=("po_amount", "size"))
    return m.reset_index()


def template_csv() -> bytes:
    rows = [
        ("PO-1001", "2024-01-15", "Item-A", 120, 15.5, 1860, "Vendor-1", "Received", 1860, 1500, 360),
        ("PO-1002", "2024-02-03", "Item-B", 60, 42.0, 2520, "Vendor-2", "Received", 2520, 2000, 520),
        ("PO-1003", "2024-02-20", "Item-A", 90, 15.0, 1350, "Vendor-1", "Pending", 0, 0, 0),
        ("PO-1004", "2024-03-08", "Item-C", 30, 110.0, 3300, "Vendor-3", "Received", 3300, 2900, 400),
        ("PO-1005", "2024-03-27", "Item-B", 45, 40.5, 1822.5, "Vendor-4", "Cancelled", 0, 0, 0),
        ("PO-1006", "2024-04-11", "Item-C", 20, 112.0, 2240, "Vendor-3", "Received", 2240, 1800, 440),
    ]
    tpl = pd.DataFrame(rows, columns=["PO #", "PO Date", "Product", "Qty", "Price",
                                      "POAmount", "Vendor", "Status", "InventoryIn",
                                      "InventoryOut", "Balance"])
    return tpl.to_csv(index=False).encode()
