import re
import pandas as pd


# ==========================================
# 1. COLUMN ALIASES
# ==========================================

COLUMN_ALIASES = {

    'date': [
        'order_date',
        'transaction_date',
        'purchase_date',
        'sales_date',
        'created_at',
        'datetime',
        'date',
        'timestamp'
    ],

    'revenue': [
        'total_revenue',
        'total_sales',
        'sales_amount',
        'revenue',
        'order_value',
        'purchase_amount',
        'total_amount',
        'net_sales',
        'gross_sales',
        'sales',
        'amount'
    ],

    'quantity': [
        'quantity',
        'qty',
        'units_sold',
        'items_sold',
        'units',
        'item_quantity'
    ],

    'customer_id': [
        'customer_id',
        'client_id',
        'buyer_id',
        'user_id',
        'customer_email',
        'email',
        'client_email'
    ],

    'customer_name': [
        'customer_name',
        'client_name',
        'buyer_name',
        'full_name',
        'customer',
        'client'
    ],

    'product_id': [
        'product_id',
        'item_id',
        'sku',
        'product_code',
        'item_code'
    ],

    'product_name': [
        'product_name',
        'item_name',
        'product',
        'item'
    ],

    'category': [
        'product_category',
        'item_category',
        'category',
        'product_type'
    ],

    'order_id': [
        'order_id',
        'transaction_id',
        'invoice_id',
        'bill_id',
        'purchase_id',
        'order_number',
        'invoice_number',
        'transaction_number'
    ],
}


# ==========================================
# 2. NORMALIZE COLUMN NAMES
# ==========================================

def normalize_column_name(column):

    column = str(column).strip().lower()

    column = re.sub(r'[^a-z0-9]+', '_', column)

    column = re.sub(r'_+', '_', column)

    return column.strip('_')


# ==========================================
# 3. AUTOMATIC COLUMN DETECTION
# ==========================================

def detect_column_mapping(df):

    if df is None or df.empty and len(df.columns) == 0:
        return {}

    mapping = {}

    normalized_columns = {}

    for column in df.columns:

        normalized = normalize_column_name(column)

        normalized_columns.setdefault(
            normalized,
            []
        ).append(column)

    for role, aliases in COLUMN_ALIASES.items():

        for alias in aliases:

            matching_columns = normalized_columns.get(alias, [])

            if matching_columns:

                mapping[role] = matching_columns[0]

                break

    return mapping


# ==========================================
# 4. MANUAL COLUMN MAPPING VALIDATION
# ==========================================

def validate_column_mapping(df, mapping):

    if not isinstance(mapping, dict):

        raise ValueError(
            "Column mapping must be a dictionary."
        )

    valid_roles = set(COLUMN_ALIASES.keys())

    validated_mapping = {}

    for role, column in mapping.items():

        if role not in valid_roles:

            raise ValueError(
                f"Invalid mapping role: {role}"
            )

        if column not in df.columns:

            raise ValueError(
                f"Column '{column}' does not exist in dataset."
            )

        validated_mapping[role] = column

    return validated_mapping


# ==========================================
# 5. GET FINAL COLUMN MAPPING
# ==========================================

def get_column_mapping(df, manual_mapping=None):

    automatic_mapping = detect_column_mapping(df)

    if not manual_mapping:

        return automatic_mapping

    validated_manual_mapping = validate_column_mapping(
        df,
        manual_mapping
    )

    # Manual mapping overrides automatic mapping

    automatic_mapping.update(
        validated_manual_mapping
    )

    return automatic_mapping


# ==========================================
# 6. AVAILABLE COLUMN INFORMATION
# ==========================================

def get_available_columns(df):

    if df is None:

        return []

    available_columns = []

    for column in df.columns:

        series = df[column]

        non_null_count = int(series.notna().sum())

        blank_count = int(
            series.astype('string')
            .str.strip()
            .eq('')
            .fillna(False)
            .sum()
        )

        available_columns.append({

            'column_name': str(column),

            'normalized_name': normalize_column_name(
                column
            ),

            'data_type': str(series.dtype),

            'total_count': int(len(series)),

            'non_null_count': non_null_count,

            'null_count': int(series.isna().sum()),

            'blank_count': blank_count,

            'unique_count': int(series.nunique(dropna=True)),

        })

    return available_columns