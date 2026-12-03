
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

# Page Configuration
st.set_page_config(
    page_title="Nassau Candy Sales Analysis",
    layout="wide"
)

st.title("Nassau Candy Sales & Profitability Analysis")
st.caption("Business Analytics Dashboard")

# Load Dataset
st.sidebar.header("Upload Dataset")

uploaded_file = st.sidebar.file_uploader(
    "Upload CSV File",
    type=["csv"]
)

if uploaded_file:
    df = pd.read_csv(uploaded_file)
else:
    try:
        df = pd.read_csv("nassau_candy_cleaned.csv")
    except FileNotFoundError:
        st.warning("Please upload your sales dataset.")
        st.stop()

# Clean Column Names
df.columns = (
    df.columns.str.strip()
    .str.lower()
    .str.replace(r"[^a-z0-9]+", "_", regex=True)
    .str.strip("_")
)

# Identify Columns
def find_column(names):
    for name in names:
        if name in df.columns:
            return name
    return None

sales_col = find_column(
    ["sales", "net_sales", "gross_sales", "revenue", "total_sales"]
)

profit_col = find_column(
    ["profit", "gross_profit", "net_profit"]
)

cost_col = find_column(
    ["cost", "total_cost", "cogs", "cost_of_goods_sold"]
)

product_col = find_column(
    ["product", "product_name", "item", "item_name"]
)

category_col = find_column(
    ["category", "product_category"]
)

date_col = find_column(
    ["date", "order_date", "sales_date"]
)

region_col = find_column(
    ["region", "sales_region"]
)

if sales_col is None:
    st.error("Sales column not found. Check your CSV column names.")
    st.write("Available columns:", df.columns.tolist())
    st.stop()

# Convert Numeric Columns
for col in [sales_col, profit_col, cost_col]:
    if col:
        df[col] = pd.to_numeric(df[col], errors="coerce")

df[sales_col] = df[sales_col].fillna(0)

# Calculate Missing Financial Columns
if profit_col is None and cost_col:
    df["calculated_profit"] = df[sales_col] - df[cost_col]
    profit_col = "calculated_profit"

if cost_col is None and profit_col:
    df["calculated_cost"] = df[sales_col] - df[profit_col]
    cost_col = "calculated_cost"

# Process Date
if date_col:
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")

# Sidebar Filters
st.sidebar.header("Dashboard Filters")

filtered_df = df.copy()

if category_col:
    categories = sorted(filtered_df[category_col].dropna().unique())
    selected_categories = st.sidebar.multiselect(
        "Select Category",
        categories,
        default=categories
    )
    filtered_df = filtered_df[
        filtered_df[category_col].isin(selected_categories)
    ]

if region_col:
    regions = sorted(filtered_df[region_col].dropna().unique())
    selected_regions = st.sidebar.multiselect(
        "Select Region",
        regions,
        default=regions
    )
    filtered_df = filtered_df[
        filtered_df[region_col].isin(selected_regions)
    ]

if date_col:
    valid_dates = filtered_df[date_col].dropna()

    if not valid_dates.empty:
        start_date = st.sidebar.date_input(
            "Start Date",
            valid_dates.min().date()
        )

        end_date = st.sidebar.date_input(
            "End Date",
            valid_dates.max().date()
        )

        if start_date > end_date:
            st.error("Start date cannot be after end date.")
            st.stop()

        filtered_df = filtered_df[
            filtered_df[date_col].dt.date.between(
                start_date, end_date
            )
        ]

if filtered_df.empty:
    st.warning("No data available for selected filters.")
    st.stop()

# Key Performance Indicators
total_sales = filtered_df[sales_col].sum()

total_profit = (
    filtered_df[profit_col].sum()
    if profit_col else 0
)

total_cost = (
    filtered_df[cost_col].sum()
    if cost_col else 0
)

profit_margin = (
    (total_profit / total_sales) * 100
    if total_sales else 0
)

st.subheader("Key Performance Indicators")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Sales", f"{total_sales:,.2f}")
col2.metric("Total Profit", f"{total_profit:,.2f}")
col3.metric("Total Cost", f"{total_cost:,.2f}")
col4.metric("Profit Margin", f"{profit_margin:.2f}%")

st.divider()

# Category Analysis
if category_col:
    st.subheader("Sales by Category")

    category_sales = (
        filtered_df.groupby(category_col)[sales_col]
        .sum()
        .reset_index()
        .sort_values(sales_col, ascending=False)
    )

    fig = px.bar(
        category_sales,
        x=category_col,
        y=sales_col,
        title="Category-wise Sales",
        color=sales_col
    )

    st.plotly_chart(fig, use_container_width=True)

# Monthly Sales Trend
if date_col:
    st.subheader("Monthly Sales Trend")

    monthly_data = filtered_df.dropna(subset=[date_col]).copy()
    monthly_data["Month"] = (
        monthly_data[date_col].dt.to_period("M").astype(str)
    )

    monthly_sales = (
        monthly_data.groupby("Month")[sales_col]
        .sum()
        .reset_index()
        .sort_values("Month")
    )

    fig = px.line(
        monthly_sales,
        x="Month",
        y=sales_col,
        markers=True,
        title="Monthly Sales Performance"
    )

    st.plotly_chart(fig, use_container_width=True)

# Product Analysis
if product_col:
    st.subheader("Top 10 Products")

    metric_col = profit_col if profit_col else sales_col

    top_products = (
        filtered_df.groupby(product_col)[metric_col]
        .sum()
        .reset_index()
        .nlargest(10, metric_col)
    )

    fig = px.bar(
        top_products,
        x=metric_col,
        y=product_col,
        orientation="h",
        title="Top 10 Products by Performance"
    )

    st.plotly_chart(fig, use_container_width=True)

# Profitability Analysis
if product_col and profit_col:
    st.subheader("Product Profitability")

    profitability = (
        filtered_df.groupby(product_col)
        .agg(
            Sales=(sales_col, "sum"),
            Profit=(profit_col, "sum")
        )
        .reset_index()
    )

    profitability["Profit Margin"] = np.where(
        profitability["Sales"] != 0,
        profitability["Profit"] /
        profitability["Sales"] * 100,
        0
    )

    st.dataframe(
        profitability.sort_values("Profit", ascending=False),
        use_container_width=True
    )

# Regional Analysis
if region_col:
    st.subheader("Regional Sales Analysis")

    region_sales = (
        filtered_df.groupby(region_col)[sales_col]
        .sum()
        .reset_index()
    )

    fig = px.bar(
        region_sales,
        x=region_col,
        y=sales_col,
        title="Sales by Region"
    )

    st.plotly_chart(fig, use_container_width=True)

# Business Insights
st.divider()
st.subheader("Business Insights")

if product_col:
    best_product = (
        filtered_df.groupby(product_col)[sales_col]
        .sum()
        .idxmax()
    )
    st.write(f"Best-selling product: {best_product}")

if product_col and profit_col:
    profitable_product = (
        filtered_df.groupby(product_col)[profit_col]
        .sum()
        .idxmax()
    )
    st.write(f"Most profitable product: {profitable_product}")

st.write(f"Overall profit margin: {profit_margin:.2f}%")

# Download Report
st.divider()
st.subheader("Download Report")

csv_file = filtered_df.to_csv(index=False).encode("utf-8")

st.download_button(
    label="Download Filtered Data",
    data=csv_file,
    file_name="nassau_candy_analysis.csv",
    mime="text/csv"
)

st.caption("Developed using Python, Pandas, Plotly and Streamlit")
