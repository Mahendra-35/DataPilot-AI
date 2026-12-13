import pandas as pd
import numpy as np


# ==========================================
# 1. CLEAN TEXT VALUES
# ==========================================

def clean_text(series):

    return (
        series.astype('string')
        .str.strip()
        .replace('', pd.NA)
    )


# ==========================================
# 2. CLEAN DATASET
# ==========================================

def clean_dataset(df):

    if df is None:
        return pd.DataFrame()

    data = df.copy()

    # Remove duplicate column names
    data = data.loc[:, ~data.columns.duplicated()]

    # Remove completely empty rows
    data = data.dropna(how='all')

    return data.reset_index(drop=True)


# ==========================================
# 3. NUMERIC CONVERSION
# ==========================================

def get_numeric_data(df, column):

    if (
        df is None
        or not column
        or column not in df.columns
    ):
        return pd.Series(
            0.0,
            index=df.index if df is not None else None,
            dtype='float64'
        )

    values = pd.to_numeric(
        df[column],
        errors='coerce'
    )

    values = values.replace(
        [np.inf, -np.inf],
        np.nan
    )

    return values.fillna(0).astype(float)


# ==========================================
# 4. VALID NUMERIC DATA
# ==========================================

def get_valid_numeric_data(df, column):

    if (
        df is None
        or not column
        or column not in df.columns
    ):
        return pd.Series(dtype='float64')

    values = pd.to_numeric(
        df[column],
        errors='coerce'
    )

    values = values.replace(
        [np.inf, -np.inf],
        np.nan
    )

    return values.dropna()


# ==========================================
# 5. CLEAN IDENTIFIER COLUMN
# ==========================================

def get_valid_identifiers(df, column):

    if (
        df is None
        or not column
        or column not in df.columns
    ):
        return pd.Series(
            index=df.index if df is not None else None,
            dtype='string'
        )

    values = clean_text(df[column])

    invalid_values = [
        'nan',
        'none',
        'null',
        'n/a',
        'na',
        '<na>'
    ]

    values = values[
        ~values.str.lower().isin(invalid_values)
    ]

    return values


# ==========================================
# 6. VALID ORDER DATA
# ==========================================

def get_valid_order_data(df, order_column):

    if (
        df is None
        or not order_column
        or order_column not in df.columns
    ):
        return pd.DataFrame()

    valid_orders = get_valid_identifiers(
        df,
        order_column
    )

    return df.loc[valid_orders.index].copy()


# ==========================================
# 7. COUNT UNIQUE ORDERS
# ==========================================

def count_unique_orders(df, order_column):

    if (
        df is None
        or df.empty
        or not order_column
        or order_column not in df.columns
    ):
        return None

    valid_orders = get_valid_identifiers(
        df,
        order_column
    )

    return int(valid_orders.nunique())


# ==========================================
# 8. COUNT UNIQUE CUSTOMERS
# ==========================================

def count_unique_customers(df, customer_column):

    if (
        df is None
        or df.empty
        or not customer_column
        or customer_column not in df.columns
    ):
        return 0

    valid_customers = get_valid_identifiers(
        df,
        customer_column
    )

    return int(valid_customers.nunique())


# ==========================================
# 9. CLEAN DATE DATA
# ==========================================

def get_valid_dates(df, date_column):

    if (
        df is None
        or not date_column
        or date_column not in df.columns
    ):
        return pd.Series(
            pd.NaT,
            index=df.index if df is not None else None
        )

    return pd.to_datetime(
        df[date_column],
        errors='coerce'
    )


# ==========================================
# 10. CLEAN CATEGORY / PRODUCT DATA
# ==========================================

def get_valid_text_data(df, column):

    if (
        df is None
        or not column
        or column not in df.columns
    ):
        return pd.Series(
            index=df.index if df is not None else None,
            dtype='string'
        )

    values = get_valid_identifiers(
        df,
        column
    )

    return values


# ==========================================
# 11. SAFE REVENUE SUM
# ==========================================

def calculate_total_revenue(df, revenue_column):

    if (
        df is None
        or df.empty
        or not revenue_column
        or revenue_column not in df.columns
    ):
        return 0.0

    revenue = get_numeric_data(
        df,
        revenue_column
    )

    return round(float(revenue.sum()), 2)


# ==========================================
# 12. EMPTY DATASET CHECK
# ==========================================

def is_valid_dataset(df):

    return (
        isinstance(df, pd.DataFrame)
        and not df.empty
        and len(df.columns) > 0
    )