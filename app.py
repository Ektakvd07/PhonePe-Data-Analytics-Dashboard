import os
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="PhonePe Analytics Dashboard", page_icon="📱", layout="wide")

DATA_DIR = Path(__file__).parent / "data"
FILES = {
    "Top Users": "top_user_cleaned.csv",
    "Top Transactions": "top_transaction_cleaned.csv",
    "Map Users": "map_user_cleaned.csv",
    "Map Transactions": "map_transaction_cleaned.csv",
    "Aggregated Users": "aggregated_user_cleaned.csv",
    "Aggregated Transactions": "aggregated_transaction_cleaned.csv",
}

@st.cache_data
def load_csv(path, uploaded_file=None):
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_csv(path)
    df.columns = [str(c).strip().lower() for c in df.columns]
    for col in ["year", "quarter"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["registered_user_counts", "user_counts", "trans_counts", "amount", "percentage"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ["states", "district", "brand", "trans_type"]:
        if col in df.columns:
            df[col] = df[col].astype("string").str.strip()
    return df

@st.cache_data
def load_all(uploaded_files_signature=None):
    result = {}
    for label, filename in FILES.items():
        path = DATA_DIR / filename
        if path.exists():
            result[label] = load_csv(path)
    return result

def fmt_num(value):
    if pd.isna(value):
        return "—"
    return f"{value:,.0f}"

def fmt_inr(value):
    if pd.isna(value):
        return "—"
    value = float(value)
    if abs(value) >= 1e7:
        return f"₹{value/1e7:,.2f} Cr"
    if abs(value) >= 1e5:
        return f"₹{value/1e5:,.2f} L"
    return f"₹{value:,.0f}"

def apply_filters(df, years, quarters, states):
    out = df.copy()
    if "year" in out.columns and years:
        out = out[out["year"].isin(years)]
    if "quarter" in out.columns and quarters:
        out = out[out["quarter"].isin(quarters)]
    if "states" in out.columns and states:
        out = out[out["states"].isin(states)]
    return out

def chart_empty(message="No data available for the selected filters."):
    st.info(message)

def bar_chart(df, x, y, title, color=None, horizontal=False):
    if df.empty or x not in df.columns or y not in df.columns:
        chart_empty()
        return
    if horizontal:
        fig = px.bar(df, x=y, y=x, orientation="h", color=color, title=title, text_auto=".2s")
    else:
        fig = px.bar(df, x=x, y=y, color=color, title=title, text_auto=".2s")
    fig.update_layout(height=420, margin=dict(l=15, r=15, t=55, b=15), xaxis_title=None, yaxis_title=None)
    st.plotly_chart(fig, use_container_width=True)

st.title("📱 PhonePe Data Analytics Dashboard")
st.caption("Interactive analysis of user registrations, transactions, mobile brands and transaction categories | 2018–2022")

# Optional upload path for users who want to replace the bundled data.
with st.sidebar:
    st.header("Dashboard Filters")
    st.caption("The dashboard includes the six cleaned CSV files. You can optionally upload replacements below.")
    with st.expander("Replace datasets (optional)"):
        uploaded = {}
        for label, filename in FILES.items():
            uploaded[label] = st.file_uploader(label, type=["csv"], key=f"upload_{label}")

try:
    data = {}
    for label, filename in FILES.items():
        path = DATA_DIR / filename
        if uploaded.get(label) is not None:
            data[label] = load_csv(path, uploaded[label])
        elif path.exists():
            data[label] = load_csv(path)
        else:
            data[label] = pd.DataFrame()
except Exception as exc:
    st.error(f"Unable to load a dataset: {exc}")
    st.stop()

if not any(not df.empty for df in data.values()):
    st.error("No datasets found. Place the six cleaned CSV files in the app's data folder or upload them in the sidebar.")
    st.stop()

# Global filters use all datasets' shared dimensions.
year_values = sorted(set().union(*[set(df["year"].dropna().astype(int)) for df in data.values() if "year" in df.columns]))
quarter_values = sorted(set().union(*[set(df["quarter"].dropna().astype(int)) for df in data.values() if "quarter" in df.columns]))
state_values = sorted(set().union(*[set(df["states"].dropna().astype(str)) for df in data.values() if "states" in df.columns]))
with st.sidebar:
    selected_years = st.multiselect("Year", year_values, default=year_values)
    selected_quarters = st.multiselect("Quarter", quarter_values, default=quarter_values, format_func=lambda q: f"Q{q}")
    selected_states = st.multiselect("State", state_values, default=state_values)
    if st.button("Reset filters", use_container_width=True):
        st.rerun()

filtered = {name: apply_filters(df, selected_years, selected_quarters, selected_states) for name, df in data.items()}

# Use map-level data for geographic totals, and aggregated tables for category/brand analysis.
mu = filtered["Map Users"]
mt = filtered["Map Transactions"]
tu = filtered["Top Users"]
tt = filtered["Top Transactions"]
au = filtered["Aggregated Users"]
at = filtered["Aggregated Transactions"]

# Header summary KPIs. These totals are from map-level datasets only, not added to top-level datasets.
registered = mu["registered_user_counts"].sum() if "registered_user_counts" in mu else np.nan
transactions = mt["trans_counts"].sum() if "trans_counts" in mt else np.nan
amount = mt["amount"].sum() if "amount" in mt else np.nan
avg_value = amount / transactions if pd.notna(amount) and pd.notna(transactions) and transactions else np.nan

k1, k2, k3, k4 = st.columns(4)
k1.metric("Registered Users", fmt_num(registered))
k2.metric("Transactions", fmt_num(transactions))
k3.metric("Transaction Value", fmt_inr(amount))
k4.metric("Avg. Value / Transaction", fmt_inr(avg_value))
st.caption("KPI methodology: totals use Map Users and Map Transactions after filters. Top, Map and Aggregated datasets represent separate reporting views and are not added together.")

# Main navigation
tab_overview, tab_users, tab_transactions, tab_geo, tab_data = st.tabs([
    "📊 Overview", "👥 User Analytics", "💳 Transaction Analytics", "📍 Geography & Brands", "🗂️ Data Explorer"
])

with tab_overview:
    st.subheader("Executive Overview")
    c1, c2 = st.columns(2)
    with c1:
        if not mt.empty and {"year", "quarter", "trans_counts"}.issubset(mt.columns):
            trend = mt.groupby(["year", "quarter"], as_index=False)["trans_counts"].sum()
            trend["Period"] = trend["year"].astype(int).astype(str) + " Q" + trend["quarter"].astype(int).astype(str)
            fig = px.line(trend, x="Period", y="trans_counts", markers=True, title="Quarterly Transaction Count Trend")
            fig.update_layout(height=400, xaxis_title=None, yaxis_title="Transactions")
            st.plotly_chart(fig, use_container_width=True)
        else:
            chart_empty()
    with c2:
        if not mt.empty and "states" in mt and "amount" in mt:
            state_amount = mt.groupby("states", as_index=False)["amount"].sum().nlargest(10, "amount").sort_values("amount")
            bar_chart(state_amount, "states", "amount", "Top 10 States by Transaction Value", horizontal=True)
        else:
            chart_empty()
    c3, c4 = st.columns(2)
    with c3:
        if not mu.empty and "states" in mu and "registered_user_counts" in mu:
            state_users = mu.groupby("states", as_index=False)["registered_user_counts"].sum().nlargest(10, "registered_user_counts").sort_values("registered_user_counts")
            bar_chart(state_users, "states", "registered_user_counts", "Top 10 States by Registered Users", horizontal=True)
        else:
            chart_empty()
    with c4:
        if not at.empty and "trans_type" in at and "amount" in at:
            type_amount = at.groupby("trans_type", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
            fig = px.pie(type_amount, names="trans_type", values="amount", hole=0.45, title="Transaction Value by Category")
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            chart_empty()

with tab_users:
    st.subheader("User Registration & Device Analysis")
    c1, c2 = st.columns(2)
    with c1:
        if not mu.empty and {"year", "quarter", "registered_user_counts"}.issubset(mu.columns):
            trend = mu.groupby(["year", "quarter"], as_index=False)["registered_user_counts"].sum()
            trend["Period"] = trend["year"].astype(int).astype(str) + " Q" + trend["quarter"].astype(int).astype(str)
            fig = px.line(trend, x="Period", y="registered_user_counts", markers=True, title="Registered User Trend")
            fig.update_layout(height=400, xaxis_title=None, yaxis_title="Registered users")
            st.plotly_chart(fig, use_container_width=True)
        else:
            chart_empty()
    with c2:
        if not au.empty and "brand" in au and "user_counts" in au:
            brand = au.groupby("brand", as_index=False)["user_counts"].sum().sort_values("user_counts", ascending=False)
            fig = px.pie(brand, names="brand", values="user_counts", hole=0.4, title="Registered Users by Mobile Brand")
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            chart_empty()
    c3, c4 = st.columns(2)
    with c3:
        if not mu.empty and "district" in mu and "registered_user_counts" in mu:
            districts = mu.groupby("district", as_index=False)["registered_user_counts"].sum().nlargest(10, "registered_user_counts").sort_values("registered_user_counts")
            bar_chart(districts, "district", "registered_user_counts", "Top 10 Districts by Registered Users", horizontal=True)
        else:
            chart_empty()
    with c4:
        if not tu.empty and "states" in tu and "registered_user_counts" in tu:
            top_states = tu.groupby("states", as_index=False)["registered_user_counts"].sum().nlargest(10, "registered_user_counts").sort_values("registered_user_counts")
            bar_chart(top_states, "states", "registered_user_counts", "Top States – Top Users Dataset", horizontal=True)
        else:
            chart_empty()
    if not au.empty and {"brand", "user_counts", "year"}.issubset(au.columns):
        brand_year = au.groupby(["year", "brand"], as_index=False)["user_counts"].sum()
        fig = px.bar(brand_year, x="year", y="user_counts", color="brand", barmode="stack", title="Mobile Brand Users by Year")
        fig.update_layout(height=450, xaxis_title="Year", yaxis_title="Users")
        st.plotly_chart(fig, use_container_width=True)

with tab_transactions:
    st.subheader("Transaction Performance")
    c1, c2 = st.columns(2)
    with c1:
        if not mt.empty and "district" in mt and "amount" in mt:
            district_amount = mt.groupby("district", as_index=False)["amount"].sum().nlargest(10, "amount").sort_values("amount")
            bar_chart(district_amount, "district", "amount", "Top 10 Districts by Transaction Value", horizontal=True)
        else:
            chart_empty()
    with c2:
        if not mt.empty and "states" in mt and "trans_counts" in mt:
            state_count = mt.groupby("states", as_index=False)["trans_counts"].sum().nlargest(10, "trans_counts").sort_values("trans_counts")
            bar_chart(state_count, "states", "trans_counts", "Top 10 States by Transaction Count", horizontal=True)
        else:
            chart_empty()
    c3, c4 = st.columns(2)
    with c3:
        if not at.empty and "trans_type" in at and "trans_counts" in at:
            type_count = at.groupby("trans_type", as_index=False)["trans_counts"].sum().sort_values("trans_counts", ascending=False)
            bar_chart(type_count, "trans_type", "trans_counts", "Transaction Count by Category", horizontal=True)
        else:
            chart_empty()
    with c4:
        if not at.empty and "trans_type" in at and "amount" in at:
            type_amount = at.groupby("trans_type", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
            bar_chart(type_amount, "trans_type", "amount", "Transaction Amount by Category", horizontal=True)
        else:
            chart_empty()
    if not mt.empty and {"year", "quarter", "amount"}.issubset(mt.columns):
        amount_trend = mt.groupby(["year", "quarter"], as_index=False)["amount"].sum()
        amount_trend["Period"] = amount_trend["year"].astype(int).astype(str) + " Q" + amount_trend["quarter"].astype(int).astype(str)
        fig = px.area(amount_trend, x="Period", y="amount", title="Quarterly Transaction Value Trend")
        fig.update_layout(height=420, xaxis_title=None, yaxis_title="Transaction value (₹)")
        st.plotly_chart(fig, use_container_width=True)
    if not mt.empty and {"trans_counts", "amount"}.issubset(mt.columns):
        scatter = mt.groupby("states", as_index=False)[["trans_counts", "amount"]].sum()
        fig = px.scatter(scatter, x="trans_counts", y="amount", hover_name="states", size="amount", title="State-wise Transaction Count vs Value")
        fig.update_layout(height=430)
        st.plotly_chart(fig, use_container_width=True)

with tab_geo:
    st.subheader("Geographical & Category Analysis")
    st.caption("The supplied files contain state and district names but no latitude/longitude coordinates. This section therefore uses ranked comparisons rather than plotting an unverified map.")
    c1, c2 = st.columns(2)
    with c1:
        if not mu.empty and "states" in mu and "registered_user_counts" in mu:
            state_users = mu.groupby("states", as_index=False)["registered_user_counts"].sum().sort_values("registered_user_counts", ascending=False)
            bar_chart(state_users.head(15).sort_values("registered_user_counts"), "states", "registered_user_counts", "Registered Users by State (Top 15)", horizontal=True)
        else:
            chart_empty()
    with c2:
        if not mt.empty and "states" in mt and "amount" in mt:
            state_amt = mt.groupby("states", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
            bar_chart(state_amt.head(15).sort_values("amount"), "states", "amount", "Transaction Value by State (Top 15)", horizontal=True)
        else:
            chart_empty()
    if not at.empty and {"states", "trans_type", "amount"}.issubset(at.columns):
        pivot = at.pivot_table(index="states", columns="trans_type", values="amount", aggfunc="sum", fill_value=0)
        fig = px.imshow(pivot, aspect="auto", title="Transaction Category Value Heatmap", labels=dict(x="Transaction category", y="State", color="Amount (₹)"))
        fig.update_layout(height=650)
        st.plotly_chart(fig, use_container_width=True)
    if not au.empty and {"states", "brand", "user_counts"}.issubset(au.columns):
        brand_state = au.pivot_table(index="states", columns="brand", values="user_counts", aggfunc="sum", fill_value=0)
        fig = px.imshow(brand_state, aspect="auto", title="Mobile Brand Adoption by State", labels=dict(x="Brand", y="State", color="Users"))
        fig.update_layout(height=650)
        st.plotly_chart(fig, use_container_width=True)

with tab_data:
    st.subheader("Dataset Explorer")
    chosen = st.selectbox("Choose dataset", list(filtered.keys()))
    current = filtered[chosen]
    st.write(f"**Rows:** {len(current):,}  |  **Columns:** {len(current.columns)}")
    st.dataframe(current, use_container_width=True, height=420)
    if not current.empty:
        st.download_button(
            "⬇️ Download filtered dataset as CSV",
            data=current.to_csv(index=False).encode("utf-8"),
            file_name=f"{chosen.lower().replace(' ', '_')}_filtered.csv",
            mime="text/csv",
        )
    st.markdown("#### Data quality checks")
    quality_rows = []
    for name, df in filtered.items():
        quality_rows.append({
            "Dataset": name,
            "Rows": len(df),
            "Columns": len(df.columns),
            "Missing cells": int(df.isna().sum().sum()),
            "Duplicate rows": int(df.duplicated().sum()),
        })
    st.dataframe(pd.DataFrame(quality_rows), use_container_width=True, hide_index=True)

st.divider()
st.caption("PhonePe Analytics | Built with Streamlit, Pandas and Plotly")
