import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ---------------- PAGE CONFIGURATION ----------------
st.set_page_config(
    page_title="Nassau Candy Profitability Analysis",
    page_icon="🍬",
    layout="wide"
)

# ---------------- TITLE ----------------
st.title("🍬 Nassau Candy Sales & Profitability Analysis")
st.subheader("Business Performance Dashboard")
st.write(
    "Analyze sales, costs, profits, product performance "
    "and business trends using the Nassau Candy dataset."
)

# ---------------- LOAD DATA ----------------
@st.cache_data
def load_data():
    file_path = Path(__file__).parent / "nassau_candy_cleaned.csv"
    return pd.read_csv(file_path)

try:
    df = load_data()
except Exception as e:
    st.error(f"Unable to load dataset: {e}")
    st.info("Check that nassau_candy_cleaned.csv is uploaded in the repository.")
    st.stop()

if df.empty:
    st.error("The uploaded dataset is empty.")
    st.stop()

# ---------------- DATA CLEANING ----------------
df.columns = df.columns.astype(str).str.strip()

for col in df.columns:
    if df[col].dtype == "object":
        cleaned = df[col].astype(str).str.replace(",", "", regex=False)
        converted = pd.to_numeric(cleaned, errors="coerce")
        if converted.notna().sum() > 0.8 * len(df):
            df[col] = converted

numeric_cols = df.select_dtypes(include="number").columns.tolist()

if not numeric_cols:
    st.error("No numerical columns found in the dataset.")
    st.stop()

# ---------------- COLUMN SELECTION ----------------
def find_column(keywords):
    for col in numeric_cols:
        if any(word in col.lower() for word in keywords):
            return col
    return numeric_cols[0]

st.sidebar.header("Dashboard Settings")

sales_default = find_column(["sales", "revenue", "amount"])
cost_default = find_column(["cost", "cogs", "expense"])

sales_col = st.sidebar.selectbox(
    "Select Sales / Revenue Column",
    numeric_cols,
    index=numeric_cols.index(sales_default)
)

cost_options = ["None"] + numeric_cols
cost_index = (
    cost_options.index(cost_default)
    if cost_default in cost_options else 0
)

cost_col = st.sidebar.selectbox(
    "Select Cost Column",
    cost_options,
    index=cost_index
)

category_cols = df.select_dtypes(
    include=["object", "category"]
).columns.tolist()

category_col = None

if category_cols:
    category_col = st.sidebar.selectbox(
        "Select Business Category",
        category_cols
    )

# ---------------- CALCULATIONS ----------------
df[sales_col] = pd.to_numeric(df[sales_col], errors="coerce")
df = df.dropna(subset=[sales_col])

df["Calculated Sales"] = df[sales_col]

if cost_col != "None":
    df[cost_col] = pd.to_numeric(df[cost_col], errors="coerce")
    df["Calculated Cost"] = df[cost_col].fillna(0)
    df["Gross Profit"] = (
        df["Calculated Sales"] - df["Calculated Cost"]
    )
    df["Profit Margin"] = (
        df["Gross Profit"] /
        df["Calculated Sales"].replace(0, float("nan"))
    ) * 100

# ---------------- FILTERS ----------------
st.sidebar.header("Data Filters")

filtered_df = df.copy()

if category_col:
    categories = sorted(
        df[category_col].dropna().astype(str).unique().tolist()
    )

    selected_categories = st.sidebar.multiselect(
        "Choose categories",
        categories,
        default=categories
    )

    filtered_df = filtered_df[
        filtered_df[category_col].astype(str).isin(selected_categories)
    ]

if filtered_df.empty:
    st.warning("No records match the selected filters.")
    st.stop()

# ---------------- KPI METRICS ----------------
total_sales = filtered_df["Calculated Sales"].sum()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Sales", f"${total_sales:,.2f}")
col2.metric("Total Records", f"{len(filtered_df):,}")

if cost_col != "None":
    total_cost = filtered_df["Calculated Cost"].sum()
    total_profit = filtered_df["Gross Profit"].sum()

    margin = (
        total_profit / total_sales * 100
        if total_sales != 0 else 0
    )

    col3.metric("Total Cost", f"${total_cost:,.2f}")
    col4.metric("Gross Profit", f"${total_profit:,.2f}")

    st.metric("Overall Profit Margin", f"{margin:.2f}%")

# ---------------- SALES ANALYSIS ----------------
st.divider()
st.header("📊 Sales Analysis")

fig = px.histogram(
    filtered_df,
    x="Calculated Sales",
    title="Sales Distribution",
    color_discrete_sequence=["#3498db"]
)

st.plotly_chart(fig, use_container_width=True)

# ---------------- CATEGORY ANALYSIS ----------------
if category_col:
    st.header("📦 Category-wise Performance")

    category_sales = (
        filtered_df.groupby(category_col)["Calculated Sales"]
        .sum()
        .reset_index()
        .sort_values("Calculated Sales", ascending=False)
    )

    fig = px.bar(
        category_sales,
        x=category_col,
        y="Calculated Sales",
        title="Sales by Category",
        color="Calculated Sales",
        text_auto=".2s"
    )

    st.plotly_chart(fig, use_container_width=True)

    fig = px.pie(
        category_sales,
        names=category_col,
        values="Calculated Sales",
        title="Sales Contribution by Category"
    )

    st.plotly_chart(fig, use_container_width=True)

# ---------------- PROFIT ANALYSIS ----------------
if cost_col != "None":
    st.header("💰 Profitability Analysis")

    profit_data = filtered_df.copy()

    fig = px.histogram(
        profit_data,
        x="Gross Profit",
        title="Gross Profit Distribution",
        color_discrete_sequence=["#2ecc71"]
    )

    st.plotly_chart(fig, use_container_width=True)

    if category_col:
        profit_category = (
            profit_data.groupby(category_col)["Gross Profit"]
            .sum()
            .reset_index()
            .sort_values("Gross Profit", ascending=False)
        )

        fig = px.bar(
            profit_category,
            x=category_col,
            y="Gross Profit",
            title="Gross Profit by Category",
            color="Gross Profit"
        )

        st.plotly_chart(fig, use_container_width=True)

# ---------------- DATA TABLE ----------------
st.divider()
st.header("📋 Dataset Overview")

st.dataframe(filtered_df, use_container_width=True)

# ---------------- DOWNLOAD REPORT ----------------
csv_data = filtered_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download Analysis Report",
    data=csv_data,
    file_name="nassau_candy_analysis.csv",
    mime="text/csv"
)

st.success("Nassau Candy Sales Analysis Dashboard loaded successfully!")
