import io
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Data Analysis Dashboard", layout="wide")


@st.cache_data
def load_data(uploaded_file):
    try:
        if uploaded_file.name.endswith(".csv"):
            df = pd.read_csv(uploaded_file)
        elif uploaded_file.name.endswith((".xls", ".xlsx")):
            df = pd.read_excel(uploaded_file)
        elif uploaded_file.name.endswith(".json"):
            df = pd.read_json(uploaded_file)
        else:
            st.error("Unsupported file format.")
            return None
        return df
    except Exception as e:
        st.error(f"Error loading file: {e}")
        return None


def get_column_mapping(df, expected_terms):
    for term in expected_terms:
        for col in df.columns:
            if term in col.lower():
                return col
    return None


def clean_numeric_series(series):
    """Strips currency symbols/commas and safely coerces dirty strings to float."""
    cleaned = (
        series.astype(str)
        .str.replace(r"[\$,]", "", regex=True)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce")


def preprocess_data(df):
    df = df.copy()

    # 1. Remove exact duplicate rows
    df = df.drop_duplicates()

    # 2. Identify and clean numeric KPI columns even if loaded as 'object'
    sales_col = get_column_mapping(df, ["sales", "revenue", "amount"])
    profit_col = get_column_mapping(df, ["profit", "margin"])
    qty_col = get_column_mapping(df, ["quantity", "qty", "units"])

    for col in [sales_col, profit_col, qty_col]:
        if col and col in df.columns:
            df[col] = clean_numeric_series(df[col])

    # 3. Fill missing values in numeric columns with median
    numeric_cols = df.select_dtypes(include=["number"]).columns
    for col in numeric_cols:
        df[col] = df[col].fillna(df[col].median())

    # 4. Parse date columns
    date_cols = [col for col in df.columns if "date" in col.lower()]
    for col in date_cols:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    # 5. Clean inconsistent string formatting & fill missing categoricals
    cat_cols = df.select_dtypes(include=["object", "category"]).columns
    for col in cat_cols:
        df[col] = df[col].fillna("Unknown").astype(str).str.strip()
        # Standardize casing & spacing for non-ID categorical columns (e.g., Ship Mode)
        if "id" not in col.lower():
            df[col] = df[col].str.title()
            df[col] = df[col].replace(
                {
                    "Sameday": "Same Day",
                    "Nan": "Unknown",
                    "None": "Unknown",
                    "": "Unknown",
                }
            )

    return df


def calculate_summary_stats(df, cols):
    """Reusable function for statistical summaries."""
    valid_cols = [c for c in cols if c in df.columns]
    stats = df[valid_cols].describe().T
    stats["median"] = df[valid_cols].median()
    return stats


st.title("📊 Interactive Data Analysis & KPI Dashboard")
st.markdown(
    """
Upload your dataset to validate, preprocess, and visualize your data. 
*(You can test this application using your `experiment10_raw_dataset.csv` file).*
"""
)

uploaded_file = st.file_uploader(
    "Upload CSV, Excel, or JSON", type=["csv", "xlsx", "xls", "json"]
)

if uploaded_file is not None:
    df_raw = load_data(uploaded_file)

    if df_raw is not None:
        st.header("1. Data Validation & Overview")
        with st.expander("View Raw Data Validation Info", expanded=True):
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Rows", f"{df_raw.shape[0]:,}")
            col2.metric("Total Columns", f"{df_raw.shape[1]:,}")
            col3.metric("Duplicate Records", f"{df_raw.duplicated().sum():,}")

            val_table = pd.DataFrame(
                {
                    "Column": df_raw.columns,
                    "Data Type": df_raw.dtypes.astype(str).values,
                    "Missing Values": df_raw.isnull().sum().values,
                }
            )
            st.dataframe(val_table, use_container_width=True)

        df_clean = preprocess_data(df_raw)

        st.header("2. Interactive Filters")

        # Prioritize low-cardinality categorical columns (2 to 30 unique values) instead of IDs
        all_cat_cols = df_clean.select_dtypes(include=["object"]).columns.tolist()
        smart_cat_cols = [
            c
            for c in all_cat_cols
            if 2 <= df_clean[c].nunique() <= 30 and "id" not in c.lower()
        ]
        filter_candidates = smart_cat_cols if len(smart_cat_cols) >= 3 else all_cat_cols

        col_f1, col_f2, col_f3 = st.columns(3)
        if len(filter_candidates) >= 3:
            filter_1_col = col_f1.selectbox("Filter Dimension 1", filter_candidates, index=0)
            filter_2_col = col_f2.selectbox("Filter Dimension 2", filter_candidates, index=1)
            filter_3_col = col_f3.selectbox("Filter Dimension 3", filter_candidates, index=2)

            f1_val = col_f1.multiselect(
                f"Select {filter_1_col}",
                options=df_clean[filter_1_col].unique(),
                default=df_clean[filter_1_col].unique(),
            )
            f2_val = col_f2.multiselect(
                f"Select {filter_2_col}",
                options=df_clean[filter_2_col].unique(),
                default=df_clean[filter_2_col].unique(),
            )
            f3_val = col_f3.multiselect(
                f"Select {filter_3_col}",
                options=df_clean[filter_3_col].unique(),
                default=df_clean[filter_3_col].unique(),
            )

            df_filtered = df_clean[
                (df_clean[filter_1_col].isin(f1_val))
                & (df_clean[filter_2_col].isin(f2_val))
                & (df_clean[filter_3_col].isin(f3_val))
            ]
        else:
            st.info("Not enough categorical columns for 3 filters. Showing full cleaned dataset.")
            filter_1_col = filter_candidates[0] if filter_candidates else None
            df_filtered = df_clean.copy()

        st.header("3. Key Performance Indicators (KPIs)")

        sales_col = get_column_mapping(df_filtered, ["sales", "revenue", "amount"])
        profit_col = get_column_mapping(df_filtered, ["profit", "margin"])
        order_col = get_column_mapping(df_filtered, ["order id", "transaction id", "id"])
        qty_col = get_column_mapping(df_filtered, ["quantity", "qty", "units"])

        if sales_col and profit_col and order_col and qty_col:
            if df_filtered.empty:
                st.warning("No rows match your current filter selection.")
            else:
                total_sales = float(df_filtered[sales_col].sum())
                total_profit = float(df_filtered[profit_col].sum())
                total_orders = int(df_filtered[order_col].nunique())
                total_quantity = int(df_filtered[qty_col].sum())
                profit_margin = (
                    (total_profit / total_sales * 100) if total_sales != 0 else 0.0
                )

                kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)
                kpi1.metric("Total Sales", f"${total_sales:,.2f}")
                kpi2.metric("Total Profit", f"${total_profit:,.2f}")
                kpi3.metric("Total Orders", f"{total_orders:,}")
                kpi4.metric("Total Quantity", f"{total_quantity:,}")
                kpi5.metric("Profit Margin (%)", f"{profit_margin:.2f}%")

                st.header("4. Interactive Visualizations")

                chart_col1, chart_col2 = st.columns(2)

                with chart_col1:
                    st.subheader("Sales vs Profit")
                    fig1 = px.scatter(
                        df_filtered,
                        x=sales_col,
                        y=profit_col,
                        color=filter_1_col if filter_1_col else None,
                        title="Profitability per Sale",
                    )
                    st.plotly_chart(fig1, use_container_width=True)

                with chart_col2:
                    if filter_1_col:
                        st.subheader(f"Quantity by {filter_1_col}")
                        qty_by_cat = (
                            df_filtered.groupby(filter_1_col)[qty_col]
                            .sum()
                            .reset_index()
                        )
                        fig2 = px.bar(
                            qty_by_cat,
                            x=filter_1_col,
                            y=qty_col,
                            color=filter_1_col,
                            title=f"Total Quantity Sold by {filter_1_col}",
                        )
                        st.plotly_chart(fig2, use_container_width=True)

                date_cols = df_filtered.select_dtypes(include=["datetime64"]).columns
                if len(date_cols) > 0:
                    st.subheader("Sales Trend over Time")
                    valid_dates = df_filtered.dropna(subset=[date_cols[0]])
                    trend_data = (
                        valid_dates.groupby(valid_dates[date_cols[0]].dt.to_period("M"))[
                            sales_col
                        ]
                        .sum()
                        .reset_index()
                    )
                    trend_data[date_cols[0]] = trend_data[date_cols[0]].astype(str)
                    fig3 = px.line(
                        trend_data,
                        x=date_cols[0],
                        y=sales_col,
                        markers=True,
                        title="Monthly Sales Trend",
                    )
                    st.plotly_chart(fig3, use_container_width=True)
                else:
                    st.info("No datetime column found to plot a time-series chart.")

                st.subheader("Statistical Summaries")
                st.dataframe(
                    calculate_summary_stats(df_filtered, [sales_col, profit_col, qty_col]),
                    use_container_width=True,
                )
        else:
            st.error(
                "Could not identify 'Sales', 'Profit', 'Order ID', or 'Quantity' columns."
            )
else:
    st.info("Please upload a file to proceed.")
