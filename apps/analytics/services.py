import pandas as pd

from .calculations import (
    get_numeric_data,
    get_valid_identifiers,
    get_valid_dates,
)

from .sales import calculate_sales_metrics
from .customers import calculate_customer_metrics
from .products import calculate_product_metrics
from .categories import calculate_category_metrics


# ==========================================
# COMMON HELPER
# ==========================================

def get_numeric_data_safe(df, column):

    return get_numeric_data(df, column)


def get_empty_sales_analytics(df):

    return {
        'total_rows': int(len(df)) if df is not None else 0,
        'total_orders': 0,
        'total_revenue': 0,
        'total_quantity': 0,
        'average_order_value': 0,
        'monthly_sales': [],
    }


# ==========================================
# 1. SALES ANALYTICS
# ==========================================

def generate_sales_analytics(df, mapping):

    analytics = get_empty_sales_analytics(df)

    if df is None or df.empty:
        return analytics

    revenue_column = mapping.get('revenue')
    order_column = mapping.get('order_id')

    # Count valid unique orders even if revenue is unavailable.
    if order_column and order_column in df.columns:

        valid_orders = get_valid_identifiers(
            df,
            order_column
        )

        analytics['total_orders'] = int(
            valid_orders.nunique()
        )

    if not revenue_column or revenue_column not in df.columns:
        return analytics

    # Centralized sales calculation
    sales_metrics = calculate_sales_metrics(
        df,
        mapping
    )

    analytics['total_revenue'] = sales_metrics['total_revenue']

    analytics['total_orders'] = sales_metrics['total_orders']

    analytics['average_order_value'] = (
        sales_metrics['average_order_value']
    )

    analytics['total_quantity'] = (
        sales_metrics['total_quantity']
        if sales_metrics['total_quantity'] is not None
        else 0
    )

    # Convert revenue trend into existing monthly_sales format
    revenue_trend = sales_metrics.get(
        'revenue_trend',
        []
    )

    monthly_data = {}

    for item in revenue_trend:

        month = str(item['date'])[:7]

        monthly_data[month] = (
            monthly_data.get(month, 0)
            + float(item['revenue'])
        )

    analytics['monthly_sales'] = [
        {
            'month': month,
            'revenue': round(amount, 2),
        }
        for month, amount in sorted(monthly_data.items())
    ]

    return analytics


# ==========================================
# 2. ADVANCED CUSTOMER ANALYTICS
# ==========================================

def generate_customer_analytics(df, mapping):

    analytics = {
        'total_customers': 0,
        'total_orders': 0,
        'repeat_customers': 0,
        'new_customers': 0,
        'one_time_customers': 0,
        'retention_rate': 0,
        'average_revenue_per_customer': 0,
        'total_customer_revenue': 0,
        'average_orders_per_customer': 0,
        'customer_segments': [],
        'top_customers': [],
        'segment_customers': [],
    }

    if df is None or df.empty:
        return analytics

    customer_column = mapping.get('customer_id')
    order_column = mapping.get('order_id')

    # Count valid unique orders across the dataset
    if order_column and order_column in df.columns:

        valid_orders = get_valid_identifiers(
            df,
            order_column
        )

        analytics['total_orders'] = int(
            valid_orders.nunique()
        )

    else:

        analytics['total_orders'] = int(len(df))

    if (
        not customer_column
        or customer_column not in df.columns
    ):
        return analytics

    # Centralized customer calculations
    customer_metrics = calculate_customer_metrics(
        df,
        mapping
    )

    analytics.update(customer_metrics)

    return analytics


# ==========================================
# 3. PRODUCT ANALYTICS
# ==========================================

def generate_product_analytics(df, mapping):

    analytics = {
        'total_products': 0,
        'total_units_sold': 0,
        'top_products': [],
    }

    if df is None or df.empty:
        return analytics

    # Centralized product calculations
    product_metrics = calculate_product_metrics(
        df,
        mapping
    )

    analytics['total_products'] = (
        product_metrics['total_products']
    )

    analytics['total_units_sold'] = (
        product_metrics['total_units_sold']
    )

    # Preserve existing dashboard field names
    analytics['top_products'] = [

        {
            'product_name': item['product'],
            'revenue': item['revenue'],
        }

        for item in product_metrics['top_products']

    ]

    return analytics


# ==========================================
# 4. CATEGORY ANALYTICS
# ==========================================

def generate_category_analytics(df, mapping):

    analytics = {
        'total_categories': 0,
        'category_revenue': [],
        'top_category': None,
    }

    if df is None or df.empty:
        return analytics

    # Centralized category calculations
    category_metrics = calculate_category_metrics(
        df,
        mapping
    )

    analytics.update(category_metrics)

    return analytics