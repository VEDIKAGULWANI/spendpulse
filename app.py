import sqlite3
import pandas as pd
import streamlit as st

# 1. Configure page layout and title
st.set_page_config(page_title="SpendPulse Dashboard", layout="wide")
st.title("SpendPulse: Health & Expense Data Warehouse")
st.caption("Cross-domain behavioral analytics & automated data-quality monitoring")

# 2. Connect to SQLite database and load tables into DataFrames
conn = sqlite3.connect("spendpulse.db")
upi_df = pd.read_sql_query("SELECT * FROM upi_expenses", conn)
sleep_df = pd.read_sql_query("SELECT * FROM sleep_logs", conn)
quarantine_df = pd.read_sql_query("SELECT * FROM quarantine_logs", conn)
conn.close()

# 3. Join UPI expenses and Sleep logs on date
merged_df = pd.merge(upi_df, sleep_df, on="date", suffixes=("_upi", "_sleep"))

# 4. Sidebar interactive controls
st.sidebar.header("Filter Controls")
sleep_cutoff = st.sidebar.slider(
    "Low Sleep Threshold (hours)", min_value=4.5, max_value=8.0, value=6.0, step=0.5
)
categories = ["All"] + sorted(merged_df["category"].unique().tolist())
selected_cat = st.sidebar.selectbox("Expense Category", categories)

if selected_cat != "All":
    filtered_df = merged_df[merged_df["category"] == selected_cat].copy()
else:
    filtered_df = merged_df.copy()

filtered_df["sleep_group"] = filtered_df["sleep_hours"].apply(
    lambda h: f"Low Sleep (< {sleep_cutoff}h)" if h < sleep_cutoff else f"Normal Sleep ({sleep_cutoff}h+)"
)

# 5. Top KPI metric cards
col1, col2, col3, col4 = st.columns(4)
col1.metric("Clean Records Analyzed", len(filtered_df))
col2.metric("Average Daily Spend", f"Rs {filtered_df['amount'].mean():.2f}")
col3.metric("Average Sleep", f"{filtered_df['sleep_hours'].mean():.1f} hrs")
col4.metric("Quarantined (Blocked)", len(quarantine_df))

st.divider()

# 6. Dashboard Tabs: Insights vs. Data Quality
tab1, tab2 = st.tabs(["Cross-Domain Insights", "Pipeline Health & Quarantine"])

with tab1:
    left_col, right_col = st.columns(2)

    with left_col:
        st.subheader("Average Spend: Low Sleep vs. Normal Sleep")
        sleep_summary = (
            filtered_df.groupby("sleep_group")["amount"]
            .mean()
            .round(2)
            .reset_index()
            .rename(columns={"sleep_group": "Sleep Category", "amount": "Avg Spend (Rs)"})
        )
        st.bar_chart(sleep_summary, x="Sleep Category", y="Avg Spend (Rs)")

    with right_col:
        st.subheader("Total Spend by Merchant")
        merchant_summary = (
            filtered_df.groupby("merchant")["amount"]
            .sum()
            .round(2)
            .reset_index()
            .rename(columns={"merchant": "Merchant", "amount": "Total Spend (Rs)"})
        )
        st.bar_chart(merchant_summary, x="Merchant", y="Total Spend (Rs)")

    st.subheader("Daily Joined Ledger (UPI + Sleep)")
    st.dataframe(
        filtered_df[["date", "sleep_hours", "sleep_group", "merchant", "category", "amount"]],
        use_container_width=True,
    )

with tab2:
    st.subheader("Quarantined Records (Rejected During Validation)")
    st.write(
        f"Total clean rows in warehouse: **{len(upi_df) + len(sleep_df)}** | "
        f"Malicious/corrupt rows blocked: **{len(quarantine_df)}**"
    )
    st.dataframe(quarantine_df, use_container_width=True)