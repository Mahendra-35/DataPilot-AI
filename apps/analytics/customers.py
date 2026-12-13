import pandas as pd

from .calculations import (
    get_numeric_data,
    get_valid_identifiers,
)


# ==========================================
# CUSTOMER METRICS
# ==========================================

def calculate_customer_metrics(df, mapping):

    customer_column = mapping.get('customer_id')
    customer_name_column = mapping.get('customer_name')
    order_column = mapping.get('order_id')
    revenue_column = mapping.get('revenue')

    empty_result = {

        'total_customers': 0,
        'repeat_customers': 0,
        'new_customers': 0,
        'average_revenue_per_customer': 0,
        'retention_rate': 0,
        'one_time_customers': 0,
        'customer_segments': [],
        'top_customers': [],
        'segment_customers': [],
        'total_customer_revenue': 0,
        'average_orders_per_customer': 0,

    }

    if (
        df is None
        or df.empty
        or not customer_column
        or customer_column not in df.columns
    ):
        return empty_result

    data = df.copy()

    # ======================================
    # 1. CLEAN CUSTOMER IDs
    # ======================================

    data['_customer_id'] = get_valid_identifiers(
        data,
        customer_column
    )

    data = data.dropna(
        subset=['_customer_id']
    ).copy()

    if data.empty:
        return empty_result

    # ======================================
    # 2. CUSTOMER ORDER COUNTS
    # ======================================

    if (
        order_column
        and order_column in data.columns
    ):

        data['_order_id'] = get_valid_identifiers(
            data,
            order_column
        )

        customer_orders = (
            data.dropna(subset=['_order_id'])
            .groupby('_customer_id')['_order_id']
            .nunique()
        )

        # Customers without valid order IDs
        # are not automatically treated as purchasers.

    else:

        customer_orders = data.groupby(
            '_customer_id'
        ).size()

    # Include customers with zero valid orders
    all_customers = pd.Index(
        data['_customer_id'].unique()
    )

    customer_orders = customer_orders.reindex(
        all_customers,
        fill_value=0
    )

    # ======================================
    # 3. CUSTOMER REVENUE
    # ======================================

    if (
        revenue_column
        and revenue_column in data.columns
    ):

        data['_revenue'] = get_numeric_data(
            data,
            revenue_column
        )

        customer_revenue = (
            data.groupby('_customer_id')['_revenue']
            .sum()
        )

    else:

        customer_revenue = pd.Series(
            0.0,
            index=all_customers
        )

    # ======================================
    # 4. CUSTOMER SUMMARY
    # ======================================

    summary = pd.DataFrame({

        'customer_id': all_customers,

        'orders': customer_orders.reindex(
            all_customers,
            fill_value=0
        ).values,

        'revenue': customer_revenue.reindex(
            all_customers,
            fill_value=0
        ).values,

    })

    summary['customer_id'] = (
        summary['customer_id'].astype(str)
    )

    # ======================================
    # 5. CUSTOMER NAMES
    # ======================================

    if (
        customer_name_column
        and customer_name_column in data.columns
    ):

        data['_customer_name'] = get_valid_identifiers(
            data,
            customer_name_column
        )

        customer_names = (
            data.dropna(subset=['_customer_name'])
            .groupby('_customer_id')['_customer_name']
            .first()
        )

        summary['customer_name'] = (
            summary['customer_id']
            .map(customer_names)
            .fillna('Unknown')
        )

    else:

        summary['customer_name'] = (
            summary['customer_id']
        )

    # ======================================
    # 6. CUSTOMER SEGMENTATION
    # ======================================

    total_customers = len(summary)

    repeat_customers = int(
        (summary['orders'] > 1).sum()
    )

    one_time_customers = int(
        (summary['orders'] == 1).sum()
    )

    average_revenue = (
        float(summary['revenue'].mean())
        if total_customers > 0
        else 0
    )

    def classify_customer(row):

        if row['orders'] == 0:
            return 'Unclassified'

        if row['orders'] > 1 and row['revenue'] > average_revenue:
            return 'Loyal'

        if row['revenue'] > average_revenue:
            return 'High Value'

        if row['orders'] > 1:
            return 'Repeat'

        return 'One-Time'

    summary['segment'] = summary.apply(
        classify_customer,
        axis=1
    )

    # ======================================
    # 7. CUSTOMER METRICS
    # ======================================

    total_customer_revenue = float(
        summary['revenue'].sum()
    )

    retention_rate = (
        repeat_customers / total_customers * 100
        if total_customers > 0
        else 0
    )

    average_orders = (
        float(summary['orders'].mean())
        if total_customers > 0
        else 0
    )

    # ======================================
    # 8. SEGMENT SUMMARY
    # ======================================

    segment_counts = (
        summary['segment']
        .value_counts()
    )

    customer_segments = [

        {
            'segment': str(segment),

            'count': int(count),

            'percentage': round(
                count / total_customers * 100,
                2
            )

        }

        for segment, count in segment_counts.items()

    ]

    # ======================================
    # 9. TOP CUSTOMERS
    # ======================================

    top_customers = (

        summary.sort_values(
            by=['revenue', 'orders'],
            ascending=[False, False]
        )
        .head(10)
        .to_dict('records')

    )

    top_customers = [

        {
            'customer_id': str(row['customer_id']),

            'customer_name': str(row['customer_name']),

            'orders': int(row['orders']),

            'revenue': round(
                float(row['revenue']),
                2
            ),

            'segment': str(row['segment']),

        }

        for row in top_customers

    ]

    # ======================================
    # 10. FINAL RESULT
    # ======================================

    return {

        'total_customers': total_customers,

        'repeat_customers': repeat_customers,

        'new_customers': one_time_customers,

        'average_revenue_per_customer': round(
            total_customer_revenue / total_customers,
            2
        ) if total_customers else 0,

        'retention_rate': round(
            retention_rate,
            2
        ),

        'one_time_customers': one_time_customers,

        'customer_segments': customer_segments,

        'top_customers': top_customers,

        'segment_customers': summary.to_dict('records'),

        'total_customer_revenue': round(
            total_customer_revenue,
            2
        ),

        'average_orders_per_customer': round(
            average_orders,
            2
        ),

    }