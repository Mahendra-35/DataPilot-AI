import pandas as pd

from .calculations import (
    get_numeric_data,
    get_valid_identifiers,
)


def calculate_product_metrics(df, mapping):

    product_column = mapping.get('product_name')
    product_id_column = mapping.get('product_id')
    revenue_column = mapping.get('revenue')
    quantity_column = mapping.get('quantity')

    empty_result = {
        'total_products': 0,
        'total_units_sold': 0,
        'top_products': [],
        'top_quantity_products': [],
        'top_revenue_product': None,
    }

    if df is None or df.empty:
        return empty_result

    identifier_column = (
        product_id_column
        if product_id_column and product_id_column in df.columns
        else product_column
    )

    if not identifier_column or identifier_column not in df.columns:
        return empty_result

    data = df.copy()

    data['_product_id'] = get_valid_identifiers(
        data,
        identifier_column
    )

    data = data.dropna(
        subset=['_product_id']
    ).copy()

    if data.empty:
        return empty_result

    # Product names
    if (
        product_column
        and product_column in data.columns
    ):

        data['_product_name'] = get_valid_identifiers(
            data,
            product_column
        )

        product_names = (
            data.dropna(subset=['_product_name'])
            .groupby('_product_id')['_product_name']
            .first()
        )

    else:

        product_names = pd.Series(dtype='string')

    total_products = int(
        data['_product_id'].nunique()
    )

    # Quantity
    total_units_sold = 0.0

    if (
        quantity_column
        and quantity_column in data.columns
    ):

        data['_quantity'] = get_numeric_data(
            data,
            quantity_column
        )

        total_units_sold = float(
            data['_quantity'].sum()
        )

    # Revenue
    if (
        revenue_column
        and revenue_column in data.columns
    ):

        data['_revenue'] = get_numeric_data(
            data,
            revenue_column
        )

        product_revenue = (
            data.groupby('_product_id')['_revenue']
            .sum()
            .sort_values(ascending=False)
        )

        top_products = []

        for product_id, revenue in product_revenue.head(5).items():

            top_products.append({

                'product_id': str(product_id),

                'product': str(
                    product_names.get(
                        product_id,
                        product_id
                    )
                ),

                'revenue': round(
                    float(revenue),
                    2
                )

            })

        top_revenue_product = (
            top_products[0]['product']
            if top_products
            else None
        )

    else:

        top_products = []
        top_revenue_product = None

    # Quantity ranking
    top_quantity_products = []

    if '_quantity' in data.columns:

        product_quantity = (
            data.groupby('_product_id')['_quantity']
            .sum()
            .sort_values(ascending=False)
        )

        for product_id, quantity in product_quantity.head(5).items():

            top_quantity_products.append({

                'product_id': str(product_id),

                'product': str(
                    product_names.get(
                        product_id,
                        product_id
                    )
                ),

                'quantity': round(
                    float(quantity),
                    2
                )

            })

    return {

        'total_products': total_products,

        'total_units_sold': round(
            total_units_sold,
            2
        ),

        'top_products': top_products,

        'top_quantity_products': top_quantity_products,

        'top_revenue_product': top_revenue_product,

    }