# Procurement Analytics — Vendor, Spend & Inventory (StatWise AI)
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import statwise_ai as ai
from statwise_theme import NAVY, ORANGE, apply_skin, footer, kpi_row, note, style_fig

apply_skin("Procurement Analytics — Vendor & Spend Intelligence", "📦")

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import engine  # noqa: E402

EXAMPLE = Path(__file__).parent / "data" / "Procurement Data.csv"


def load_data():
    if st.session_state.get("df") is not None:
        return st.session_state.df, "your uploaded file"
    return engine.validate(engine.read_any(EXAMPLE, "Procurement Data.csv")), "the bundled example dataset (100 purchase orders)"


with st.sidebar:
    st.subheader("Data source")
    src = st.radio("Choose", ["Example dataset", "Upload my own data"], horizontal=True)
    if src == "Upload my own data":
        up = st.file_uploader("CSV or Excel", type=["csv", "xlsx"])
        if up is not None:
            try:
                st.session_state.df = engine.validate(engine.read_any(up, up.name))
                st.success(f"Loaded {len(st.session_state.df):,} purchase orders.")
            except engine.DataError as e:
                st.session_state.df = None
                st.error(str(e), icon="⚠️")
        if st.button("↩ Back to example data"):
            st.session_state.df = None
            st.rerun()
    if st.session_state.get("df") is None:
        st.download_button("⬇ Download data template (CSV)", engine.template_csv(),
                           "procurement_template.csv", "text/csv")

df, source_label = load_data()
k = engine.kpis(df)

t1, t2, t3, t4, t5, t6 = st.tabs(["📊 Overview", "🏷 Vendors", "📦 Products & inventory",
                                  "📅 Trend", "🤖 AI assistant", "📖 Data structure"])

with t1:
    kpi_row([("Total spend", f"{k['spend']:,.0f}", "sum of all PO amounts"),
             ("Purchase orders", f"{k['pos']:,}", "in the active dataset"),
             ("Vendors", f"{k['vendors']}", "active suppliers"),
             ("Fill rate", f"{k['fill_rate']:.0f}%", "share of POs received")])
    note(f"Active dataset: <b>{source_label}</b>. " +
         ("A Power BI version of this analysis exists; this web app makes the same intelligence "
          "interactive and uploadable for your own data." if source_label.startswith("the bundled") else ""))
    st.dataframe(df.head(100), use_container_width=True, height=280)
    st.caption("Preview of the purchase-order table (first 100 rows).")

with t2:
    st.subheader("Vendor concentration & performance")
    v = engine.by_vendor(df)
    c1, c2 = st.columns([2, 1])
    with c1:
        fig = px.bar(v.head(12), x="vendor", y="spend", labels={"spend": "Spend", "vendor": ""},
                     color_discrete_sequence=[NAVY])
        st.plotly_chart(style_fig(fig, 380, legend_h=False), use_container_width=True)
        st.caption("Top-12 vendors by total spend.")
    with c2:
        top5 = v.head(5)["spend"].sum() / v["spend"].sum() * 100
        fig2 = px.pie(values=[top5, 100 - top5], names=["Top-5 vendors", "Rest"], hole=0.55,
                      color_discrete_sequence=[ORANGE, "#CBD5E1"])
        st.plotly_chart(style_fig(fig2, 380, legend_h=False), use_container_width=True)
        st.caption(f"Top-5 vendors hold {top5:.0f}% of spend — "
                   f"{'concentration risk worth watching' if top5 > 60 else 'a reasonably diversified base'}.")
    st.dataframe(v.round(2), use_container_width=True, hide_index=True)

with t3:
    st.subheader("Products & inventory balance")
    p = engine.by_product(df)
    if p.empty:
        note("No product column in the active dataset — showing inventory only.")
    else:
        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(p.head(12), x="product", y="spend", labels={"spend": "Spend", "product": ""},
                         color_discrete_sequence=[ORANGE])
            st.plotly_chart(style_fig(fig, 360, legend_h=False), use_container_width=True)
        with c2:
            fig2 = px.bar(p.head(12), x="product", y="qty", labels={"qty": "Units ordered", "product": ""},
                          color_discrete_sequence=[NAVY])
            st.plotly_chart(style_fig(fig2, 360, legend_h=False), use_container_width=True)
        st.caption("Left: spend by product. Right: ordered units — price differences explain the gaps.")
    if {"inv_in", "inv_out", "balance"}.issubset(df.columns):
        bal = df["balance"].sum()
        kpi_row([("Inventory received", f"{df['inv_in'].sum():,.0f}", "value in"),
                 ("Inventory issued", f"{df['inv_out'].sum():,.0f}", "value out"),
                 ("Net balance", f"{bal:,.0f}", "remaining stock value at cost")])

with t4:
    st.subheader("Spend over time")
    m = engine.monthly(df)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=m["po_date"], y=m["spend"], name="Monthly spend",
                         marker_color=NAVY))
    fig.add_trace(go.Scatter(x=m["po_date"], y=m["spend"].rolling(3, min_periods=1).mean(),
                             name="3-month average", line=dict(color=ORANGE, width=3)))
    st.plotly_chart(style_fig(fig, 400), use_container_width=True)
    st.caption("Monthly procurement spend with a 3-month rolling average. "
               "Spikes often map to budget cycles or stocking events.")

with t5:
    v = engine.by_vendor(df)
    ctx = (f"Procurement dataset: {k['pos']} POs, {k['vendors']} vendors, total spend {k['spend']:,.0f}, "
           f"avg PO {k['avg_po']:,.0f}, fill rate {k['fill_rate']:.0f}%. "
           f"Top-5 vendor spend share {v.head(5)['spend'].sum() / v['spend'].sum() * 100:.0f}%. "
           "Top vendors: " + "; ".join(f"{r.vendor} ({r.spend:,.0f})" for r in v.head(5).itertuples()) + ". "
           "Status mix: " + "; ".join(f"{s}: {n}" for s, n in df['status'].value_counts().items()))
    fb = ("<b>Built-in summary:</b><br>"
          + " · ".join((f"total spend {k['spend']:,.0f}", f"top vendor: {v.iloc[0]['vendor']} ({v.iloc[0]['spend']:,.0f})",
                        f"top-5 concentration {v.head(5)['spend'].sum() / v['spend'].sum() * 100:.0f}%",
                        f"fill rate {k['fill_rate']:.0f}%")))
    ai.ai_tab(ctx, fb, "proc")

with t6:
    st.subheader("Required data structure")
    note("One row = one purchase order. Columns may be named with different spellings/case; "
         "the app maps them automatically (e.g. 'PO Date', 'PO Date ', 'podate').")
    spec = pd.DataFrame({
        "Column": ["PO #", "PO Date", "Product", "Qty", "Price", "POAmount", "Vendor", "Status",
                   "InventoryIn", "InventoryOut", "Balance"],
        "Type": ["text", "date", "text", "number", "number", "number", "text", "text",
                 "number (optional)"] * 1 + ["number (optional)"] * 2,
        "Description": ["Purchase-order identifier", "Order date (e.g. 2024-03-08 or 8-Mar-24)",
                        "Item/product name", "Units ordered", "Unit price",
                        "Total order value (required)", "Supplier name (required)",
                        "Order state: Received / Pending / Cancelled (required)",
                        "Stock value received from this PO", "Stock value issued/consumed",
                        "Remaining inventory value"],
    })
    st.dataframe(spec, use_container_width=True, hide_index=True)
    st.download_button("⬇ Download CSV template", engine.template_csv(),
                       "procurement_template.csv", "text/csv")
    st.caption("Vendor rankings, concentration and monthly trends recompute instantly on upload. "
               "The same analysis pattern powers the hub's automated dashboards for any spend dataset.")

footer()
