# Procurement Analytics — Vendor & Spend Intelligence (StatWise AI)

Interactive procurement intelligence: vendor concentration, product spend, inventory
balance and monthly trends — the web-native counterpart of the classic Power BI
procurement dashboard. Part of the **StatWise AI** portfolio — statwiseai.com.

## Tabs

| Tab | Content |
|---|---|
| Overview | Total spend, PO count, vendor count, fill-rate KPIs + data preview |
| Vendors | Top-vendor spend, top-5 concentration gauge with a concentration-risk reading, full vendor table |
| Products & inventory | Spend and units by product; inventory in/out/balance totals |
| Trend | Monthly spend bars + 3-month rolling average |
| AI assistant | Spend-data Q&A (aggregates only, consent + rate limit, fallback summary without a key) |
| Data structure | All accepted columns and their meanings + downloadable CSV template |

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Use your own data

Sidebar → *Upload my own data* → CSV/Excel with at least `PO Date`, `POAmount`, `Vendor`,
`Status` (Qty/Price/product/inventory columns optional). Header spellings and case are
normalised automatically; currency symbols and separators are cleaned.

## Optional AI

`GEMINI_API_KEY` env var (or `.streamlit/secrets.toml`) enables live Q&A; without it the
built-in summary is shown.

## Deploy

Streamlit Community Cloud (public demo) or any container host (`Dockerfile` included).

---
Demo application — analytical estimates, not procurement advice.
