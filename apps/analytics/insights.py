import pandas as pd

from .calculations import (
    get_numeric_data,
    get_valid_numeric_data,
)

from .sales import calculate_sales_metrics
from .customers import calculate_customer_metrics
from .products import calculate_product_metrics
from .categories import calculate_category_metrics


# ==========================================
# 1. REVENUE INSIGHTS
# ==========================================

def generate_revenue_insights(df, mapping):

    insights = []

    revenue_column = mapping.get('revenue')

    if (
        df is None
        or df.empty
        or not revenue_column
        or revenue_column not in df.columns
    ):
        return insights

    sales_metrics = calculate_sales_metrics(
        df,
        mapping
    )

    total_revenue = sales_metrics['total_revenue']

    insights.append({
        'title': 'Total Revenue',
        'description': (
            f'Your business generated total revenue of '
            f'₹{total_revenue:,.2f}.'
        ),
        'type': 'positive' if total_revenue > 0 else 'neutral'
    })

    # Average Order Value
    if mapping.get('order_id') in df.columns:

        average_revenue = sales_metrics['average_order_value']

        insights.append({
            'title': 'Average Order Value',
            'description': (
                f'Average revenue per valid order is '
                f'₹{average_revenue:,.2f}.'
            ),
            'type': 'info'
        })

    else:

        valid_revenue = get_valid_numeric_data(
            df,
            revenue_column
        )

        average_revenue = (
            float(valid_revenue.mean())
            if not valid_revenue.empty
            else 0
        )

        insights.append({
            'title': 'Average Record Revenue',
            'description': (
                f'Average revenue per valid dataset record is '
                f'₹{average_revenue:,.2f}. '
                f'Order ID is unavailable, so this is not a verified '
                f'average order value.'
            ),
            'type': 'info'
        })

    # Negative revenue detection
    valid_revenue = get_valid_numeric_data(
        df,
        revenue_column
    )

    if (valid_revenue < 0).any():

        insights.append({
            'title': 'Negative Revenue Records',
            'description': (
                'Some records contain negative revenue. '
                'Review possible refunds, returns or incorrect entries.'
            ),
            'type': 'warning'
        })

    # Invalid revenue detection
    numeric_revenue = get_numeric_data(
        df,
        revenue_column
    )

    invalid_count = int(
        pd.to_numeric(
            df[revenue_column],
            errors='coerce'
        ).isna().sum()
    )

    if invalid_count > 0:

        insights.append({
            'title': 'Invalid Revenue Values',
            'description': (
                f'{invalid_count} records contain missing or invalid '
                f'revenue values. Review these records before making '
                f'business decisions.'
            ),
            'type': 'warning'
        })

    return insights


# ==========================================
# 2. CATEGORY INSIGHTS
# ==========================================

def generate_category_insights(df, mapping):

    insights = []

    if df is None or df.empty:
        return insights

    category_metrics = calculate_category_metrics(
        df,
        mapping
    )

    category_revenue = category_metrics['category_revenue']

    if not category_revenue:
        return insights

    top_category = category_revenue[0]

    insights.append({
        'title': 'Top Performing Category',
        'description': (
            f"{top_category['category']} is your highest "
            f"revenue-generating category with "
            f"₹{top_category['revenue']:,.2f}."
        ),
        'type': 'positive'
    })

    if len(category_revenue) > 1:

        lowest_category = category_revenue[-1]

        insights.append({
            'title': 'Lowest Revenue Category',
            'description': (
                f"{lowest_category['category']} generated the lowest "
                f"revenue of ₹{lowest_category['revenue']:,.2f}. "
                f"Review its sales performance."
            ),
            'type': 'warning'
        })

    return insights


# ==========================================
# 3. PRODUCT INSIGHTS
# ==========================================

def generate_product_insights(df, mapping):

    insights = []

    if df is None or df.empty:
        return insights

    product_metrics = calculate_product_metrics(
        df,
        mapping
    )

    top_products = product_metrics['top_products']

    if not top_products:
        return insights

    top_product = top_products[0]

    insights.append({
        'title': 'Best Performing Product by Revenue',
        'description': (
            f"{top_product['product']} generated the highest "
            f"product revenue of ₹{top_product['revenue']:,.2f}."
        ),
        'type': 'positive'
    })

    # Highest quantity product
    quantity_products = product_metrics.get(
        'top_quantity_products',
        []
    )

    if quantity_products:

        top_quantity_product = quantity_products[0]

        insights.append({
            'title': 'Most Sold Product',
            'description': (
                f"{top_quantity_product['product']} has the highest "
                f"recorded sales quantity of "
                f"{top_quantity_product['quantity']:,.2f} units."
            ),
            'type': 'positive'
        })

    return insights


# ==========================================
# 4. CUSTOMER INSIGHTS
# ==========================================

def generate_customer_insights(df, mapping):

    insights = []

    if df is None or df.empty:
        return insights

    customer_column = mapping.get('customer_id')

    if not customer_column or customer_column not in df.columns:
        return insights

    customer_metrics = calculate_customer_metrics(
        df,
        mapping
    )

    total_customers = customer_metrics['total_customers']

    if total_customers == 0:
        return insights

    repeat_customers = customer_metrics['repeat_customers']

    one_time_customers = customer_metrics['one_time_customers']

    retention_rate = customer_metrics['retention_rate']

    insights.append({
        'title': 'Customer Overview',
        'description': (
            f'Your dataset contains {total_customers} unique '
            f'customers with valid customer identifiers.'
        ),
        'type': 'info'
    })

    insights.append({
        'title': 'Repeat Customer Behavior',
        'description': (
            f'{repeat_customers} customers made multiple recorded '
            f'purchases. The repeat-customer share is '
            f'{retention_rate:.2f}%.'
        ),
        'type': 'positive' if repeat_customers > 0 else 'warning'
    })

    insights.append({
        'title': 'One-Time Customers',
        'description': (
            f'{one_time_customers} customers have only one recorded '
            f'purchase. Consider customer engagement campaigns.'
        ),
        'type': 'info'
    })

    return insights


# ==========================================
# 5. BUSINESS RECOMMENDATIONS
# ==========================================

def generate_business_recommendations(df, mapping):

    recommendations = []

    if df is None or df.empty:

        return [{
            'title': 'Upload Business Data',
            'description': (
                'Upload a valid business dataset to generate '
                'meaningful analytics and recommendations.'
            ),
            'priority': 'Low'
        }]

    # Category recommendations
    category_metrics = calculate_category_metrics(
        df,
        mapping
    )

    category_revenue = category_metrics['category_revenue']

    if len(category_revenue) > 1:

        lowest_category = category_revenue[-1]

        recommendations.append({
            'title': 'Review Low-Performing Categories',
            'description': (
                f"{lowest_category['category']} currently has the "
                f"lowest recorded revenue. Review its pricing, "
                f"availability and marketing performance."
            ),
            'priority': 'Medium'
        })

        top_category = category_revenue[0]

        recommendations.append({
            'title': 'Promote Top Categories',
            'description': (
                f"Consider promoting {top_category['category']} "
                f"because it currently generates the highest "
                f"recorded category revenue."
            ),
            'priority': 'High'
        })

    # Customer recommendations
    customer_column = mapping.get('customer_id')

    if customer_column and customer_column in df.columns:

        customer_metrics = calculate_customer_metrics(
            df,
            mapping
        )

        total_customers = customer_metrics['total_customers']

        repeat_customers = customer_metrics['repeat_customers']

        if total_customers > 0:

            retention_rate = customer_metrics['retention_rate']

            if retention_rate < 30:

                recommendations.append({
                    'title': 'Improve Customer Retention',
                    'description': (
                        f'Only {retention_rate:.2f}% of identified '
                        f'customers have multiple recorded purchases. '
                        f'Consider loyalty programs and personalized '
                        f'follow-up campaigns.'
                    ),
                    'priority': 'High'
                })

            elif retention_rate < 60:

                recommendations.append({
                    'title': 'Increase Repeat Purchases',
                    'description': (
                        f'{retention_rate:.2f}% of identified customers '
                        f'have multiple recorded purchases. Explore '
                        f'personalized offers to improve repeat buying.'
                    ),
                    'priority': 'Medium'
                })

            else:

                recommendations.append({
                    'title': 'Strengthen Customer Loyalty',
                    'description': (
                        f'{retention_rate:.2f}% of identified customers '
                        f'have multiple recorded purchases. Continue '
                        f'building loyalty through relevant rewards '
                        f'and personalized experiences.'
                    ),
                    'priority': 'Medium'
                })

    # Revenue recommendations
    revenue_column = mapping.get('revenue')

    if revenue_column and revenue_column in df.columns:

        sales_metrics = calculate_sales_metrics(
            df,
            mapping
        )

        if sales_metrics['total_revenue'] < 0:

            recommendations.append({
                'title': 'Investigate Negative Revenue',
                'description': (
                    'Total recorded revenue is negative. Review '
                    'refunds, returns and possible data-entry errors.'
                ),
                'priority': 'High'
            })

    if not recommendations:

        recommendations.append({
            'title': 'Improve Data Coverage',
            'description': (
                'Add valid customer, product, category, order and '
                'revenue information to generate more detailed '
                'business recommendations.'
            ),
            'priority': 'Low'
        })

    return recommendations


# ==========================================
# 6. COMPLETE BUSINESS INSIGHTS ENGINE
# ==========================================

def generate_business_insights(df, mapping):

    if mapping is None:
        mapping = {}

    return {

        'revenue_insights': generate_revenue_insights(
            df,
            mapping
        ),

        'category_insights': generate_category_insights(
            df,
            mapping
        ),

        'product_insights': generate_product_insights(
            df,
            mapping
        ),

        'customer_insights': generate_customer_insights(
            df,
            mapping
        ),

        'recommendations': generate_business_recommendations(
            df,
            mapping
        ),

    }