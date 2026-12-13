import pandas as pd

from .calculations import (
    get_numeric_data,
    get_valid_identifiers,
    get_valid_dates,
)


# ==========================================
# SALES METRICS
# ==========================================

def calculate_sales_metrics(df, mapping):

    revenue_column = mapping.get('revenue')
    quantity_column = mapping.get('quantity')
    order_column = mapping.get('order_id')
    date_column = mapping.get('date')

    if df is None or df.empty:

        return {
            'total_revenue': 0,
            'total_orders': 0,
            'average_order_value': 0,
            'total_quantity': 0,
            'revenue_trend': [],
            'order_count_is_estimated': False,
            'warnings': ['Dataset is empty.']
        }

    if (
        not revenue_column
        or revenue_column not in df.columns
    ):
        raise ValueError(
            "A valid revenue column is required."
        )

    data = df.copy()

    warnings = []

    # ======================================
    # 1. REVENUE
    # ======================================

    revenue = pd.to_numeric(
        data[revenue_column],
        errors='coerce'
    )

    revenue = revenue.replace(
        [float('inf'), float('-inf')],
        pd.NA
    )

    valid_revenue = revenue.dropna()

    total_revenue = float(
        valid_revenue.sum()
    )

    # ======================================
    # 2. TOTAL ORDERS
    # ======================================

    order_count_is_estimated = False

    if (
        order_column
        and order_column in data.columns
    ):

        valid_orders = get_valid_identifiers(
            data,
            order_column
        )

        total_orders = int(
            valid_orders.nunique()
        )

        if total_orders == 0:
            warnings.append(
                'No valid Order IDs found.'
            )

    else:

        total_orders = int(
            len(valid_revenue)
        )

        order_count_is_estimated = True

        warnings.append(
            'Order ID is unavailable. '
            'Record count is being used as an estimated order count.'
        )

    # ======================================
    # 3. AVERAGE ORDER VALUE
    # ======================================

    average_order_value = 0.0

    if (
        order_column
        and order_column in data.columns
    ):

        order_data = pd.DataFrame({

            'order_id': get_valid_identifiers(
                data,
                order_column
            ),

            'revenue': revenue

        })

        order_data = order_data.dropna(
            subset=['order_id', 'revenue']
        )

        order_revenue = (
            order_data.groupby('order_id')['revenue']
            .sum()
        )

        if not order_revenue.empty:

            average_order_value = float(
                order_revenue.mean()
            )

    elif total_orders > 0:

        average_order_value = (
            total_revenue / total_orders
        )

    # ======================================
    # 4. TOTAL QUANTITY
    # ======================================

    total_quantity = None

    if (
        quantity_column
        and quantity_column in data.columns
    ):

        quantity = pd.to_numeric(
            data[quantity_column],
            errors='coerce'
        )

        quantity = quantity.replace(
            [float('inf'), float('-inf')],
            pd.NA
        )

        total_quantity = float(
            quantity.sum()
        )

        if quantity.notna().sum() == 0:

            warnings.append(
                'Quantity column contains no valid numeric values.'
            )

    # ======================================
    # 5. DAILY REVENUE TREND
    # ======================================

    revenue_trend = []

    if (
        date_column
        and date_column in data.columns
    ):

        dates = get_valid_dates(
            data,
            date_column
        )

        trend_data = pd.DataFrame({

            'date': dates,

            'revenue': revenue

        })

        trend_data = trend_data.dropna(
            subset=['date', 'revenue']
        )

        if not trend_data.empty:

            trend = (
                trend_data
                .groupby(
                    trend_data['date'].dt.strftime('%Y-%m-%d')
                )['revenue']
                .sum()
                .sort_index()
            )

            revenue_trend = [

                {
                    'date': str(date),
                    'revenue': round(float(amount), 2)
                }

                for date, amount in trend.items()

            ]

        else:

            warnings.append(
                'No valid dates available for revenue trend.'
            )

    else:

        warnings.append(
            'Date column is unavailable. Revenue trend cannot be generated.'
        )

    # ======================================
    # 6. FINAL RESULT
    # ======================================

    return {

        'total_revenue': round(
            total_revenue, 2
        ),

        'total_orders': total_orders,

        'average_order_value': round(
            average_order_value, 2
        ),

        'total_quantity': (
            round(total_quantity, 2)
            if total_quantity is not None
            else None
        ),

        'revenue_trend': revenue_trend,

        'order_count_is_estimated': (
            order_count_is_estimated
        ),

        'warnings': warnings,

    }