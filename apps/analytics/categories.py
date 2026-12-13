import pandas as pd

from .calculations import (
    get_numeric_data,
    get_valid_identifiers,
)


def calculate_category_metrics(df, mapping):

    category_column = mapping.get('category')
    revenue_column = mapping.get('revenue')

    empty_result = {
        'total_categories': 0,
        'category_revenue': [],
        'top_category': None,
    }

    if df is None or df.empty:
        return empty_result

    if (
        not category_column
        or category_column not in df.columns
    ):
        return empty_result

    data = df.copy()

    # Clean category names
    data['_category'] = get_valid_identifiers(
        data,
        category_column
    )

    data = data.dropna(
        subset=['_category']
    ).copy()

    if data.empty:
        return empty_result

    # Count unique categories
    total_categories = int(
        data['_category'].nunique()
    )

    category_revenue = []
    top_category = None

    # Calculate category-wise revenue
    if (
        revenue_column
        and revenue_column in data.columns
    ):

        data['_revenue'] = get_numeric_data(
            data,
            revenue_column
        )

        revenue = (
            data.groupby('_category')['_revenue']
            .sum()
            .sort_values(ascending=False)
        )

        category_revenue = [
            {
                'category': str(category),
                'revenue': round(float(amount), 2),
            }
            for category, amount in revenue.items()
        ]

        if not revenue.empty:
            top_category = str(revenue.idxmax())

    return {
        'total_categories': total_categories,
        'category_revenue': category_revenue,
        'top_category': top_category,
    }