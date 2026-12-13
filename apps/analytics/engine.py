from apps.analytics.sales import calculate_sales_metrics
from apps.analytics.customers import calculate_customer_metrics
from apps.analytics.products import calculate_product_metrics
from apps.analytics.categories import calculate_category_metrics


def generate_analytics(df, mapping):

    sales = calculate_sales_metrics(df, mapping)

    customers = calculate_customer_metrics(df, mapping)

    products = calculate_product_metrics(df, mapping)

    categories = calculate_category_metrics(df, mapping)

    return {
        'sales': sales,
        'customers': customers,
        'products': products,
        'categories': categories
    }