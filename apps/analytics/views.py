import math
import logging

import pandas as pd

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse

from apps.datasets.models import Dataset

from .mappings import get_column_mapping

from .calculations import (
    get_valid_identifiers,
    get_valid_numeric_data,
    get_valid_dates,
)

from .services import (
    generate_sales_analytics,
    generate_customer_analytics,
    generate_product_analytics,
    generate_category_analytics,
)

from .customers import calculate_customer_metrics
from .insights import generate_business_insights


logger = logging.getLogger(__name__)


# ==========================================
# COMMON DATASET READER
# ==========================================

def read_dataset(dataset):

    if not dataset.file:
        raise ValueError("Dataset file is missing.")

    dataset.file.open('rb')

    try:

        if dataset.file_type == 'csv':
            df = pd.read_csv(dataset.file)

        elif dataset.file_type == 'xlsx':
            df = pd.read_excel(dataset.file)

        else:
            raise ValueError("Unsupported dataset format.")

    finally:
        dataset.file.close()

    df = df.loc[:, ~df.columns.duplicated()]

    return df.reset_index(drop=True)


# ==========================================
# COLUMN MAPPING
# ==========================================

def get_dataset_mapping(df, dataset):

    saved_mapping = dataset.column_mapping or {}

    try:

        return get_column_mapping(
            df,
            saved_mapping
        )

    except (ValueError, TypeError):

        return get_column_mapping(df)


# ==========================================
# JSON VALUE CONVERSION
# ==========================================

def convert_value(value):

    if value is None:
        return None

    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if hasattr(value, 'item'):
        value = value.item()

    if isinstance(value, float):

        if not math.isfinite(value):
            return None

    return value


# ==========================================
# CUSTOMER SUMMARY
# ==========================================

def get_customer_summary(df, mapping):

    metrics = calculate_customer_metrics(
        df,
        mapping
    )

    records = metrics.get(
        'segment_customers',
        []
    )

    if not records:
        return pd.DataFrame()

    return pd.DataFrame(records)


# ==========================================
# CUSTOMER SEGMENT CLASSIFICATION
# ==========================================

def get_customer_segments(df, mapping):

    summary = get_customer_summary(
        df,
        mapping
    )

    if summary.empty:
        return {}

    return dict(
        zip(
            summary['customer_id'].astype(str),
            summary['segment'].astype(str)
        )
    )


# ==========================================
# CUSTOMER SEGMENT ALIASES
# ==========================================

def get_segment_aliases(segment):

    aliases = {

        'Loyal': [
            'Loyal',
            'Loyal Customers',
        ],

        'Loyal Customers': [
            'Loyal',
            'Loyal Customers',
        ],

        'High Value': [
            'High Value',
            'High Value Customers',
        ],

        'High Value Customers': [
            'High Value',
            'High Value Customers',
        ],

        'Repeat': [
            'Repeat',
            'Repeat Customers',
        ],

        'Repeat Customers': [
            'Repeat',
            'Repeat Customers',
        ],

        'One-Time': [
            'One-Time',
            'One-Time Customers',
        ],

        'One-Time Customers': [
            'One-Time',
            'One-Time Customers',
        ],

        'Unclassified': [
            'Unclassified',
        ],

    }

    return aliases.get(
        str(segment).strip(),
        [str(segment).strip()]
    )


# ==========================================
# PRODUCT SUMMARY
# ==========================================

def get_product_summary(df, mapping):

    product_id_column = mapping.get('product_id')
    product_name_column = mapping.get('product_name')
    revenue_column = mapping.get('revenue')
    quantity_column = mapping.get('quantity')

    identifier_column = (
        product_id_column
        if product_id_column and product_id_column in df.columns
        else product_name_column
    )

    if not identifier_column or identifier_column not in df.columns:
        return pd.DataFrame()

    data = df.copy()

    data['_drill_product_id'] = get_valid_identifiers(
        data,
        identifier_column
    )

    data = data.dropna(
        subset=['_drill_product_id']
    ).copy()

    if data.empty:
        return pd.DataFrame()

    aggregations = {}

    if revenue_column and revenue_column in data.columns:

        data['_drill_revenue'] = get_valid_numeric_data(
            data,
            revenue_column
        ).reindex(data.index)

        aggregations['_drill_revenue'] = 'sum'

    if quantity_column and quantity_column in data.columns:

        data['_drill_quantity'] = get_valid_numeric_data(
            data,
            quantity_column
        ).reindex(data.index)

        aggregations['_drill_quantity'] = 'sum'

    summary = data.groupby(
        '_drill_product_id',
        as_index=False
    ).agg(aggregations) if aggregations else (
        data[['_drill_product_id']].drop_duplicates()
    )

    summary = summary.rename(
        columns={
            '_drill_product_id': 'Product ID',
            '_drill_revenue': 'Revenue',
            '_drill_quantity': 'Quantity Sold',
        }
    )

    if product_name_column and product_name_column in data.columns:

        names = data.dropna(
            subset=[product_name_column]
        ).groupby('_drill_product_id')[
            product_name_column
        ].first()

        summary['Product Name'] = (
            summary['Product ID']
            .astype(str)
            .map(names.astype(str))
            .fillna(summary['Product ID'].astype(str))
        )

    else:

        summary['Product Name'] = summary['Product ID'].astype(str)

    return summary


# ==========================================
# MAIN ANALYTICS DASHBOARD
# ==========================================

@login_required
def dataset_analytics_view(request, dataset_id):

    dataset = get_object_or_404(
        Dataset,
        id=dataset_id,
        business__owner=request.user
    )

    context = {

        'dataset': dataset,
        'mapping': {},
        'sales': {},
        'customers': {},
        'products': {},
        'categories': {},
        'business_insights': {},
        'error': None,

    }

    try:

        df = read_dataset(dataset)

        mapping = get_dataset_mapping(
            df,
            dataset
        )

        sales = generate_sales_analytics(
            df,
            mapping
        )

        customers = generate_customer_analytics(
            df,
            mapping
        )

        products = generate_product_analytics(
            df,
            mapping
        )

        categories = generate_category_analytics(
            df,
            mapping
        )

        business_insights = generate_business_insights(
            df,
            mapping
        )

        context.update({

            'mapping': mapping,
            'sales': sales,
            'customers': customers,
            'products': products,
            'categories': categories,
            'business_insights': business_insights,

        })

    except Exception:

        logger.exception(
            "Analytics generation failed for dataset %s",
            dataset_id
        )

        context['error'] = (
            "Unable to generate analytics. "
            "Please verify your dataset and column mapping."
        )

    return render(
        request,
        'analytics/dashboard.html',
        context
    )


# ==========================================
# DRILL-DOWN FILTER HELPERS
# ==========================================

def filter_valid_identifiers(df, column):

    valid_values = get_valid_identifiers(
        df,
        column
    )

    return df.loc[
        valid_values.index
    ].copy()


def filter_valid_numeric_records(df, column):

    valid_values = get_valid_numeric_data(
        df,
        column
    )

    return df.loc[
        valid_values.index
    ].copy()


# ==========================================
# INTERACTIVE DRILL-DOWN ANALYTICS API
# ==========================================

@login_required
def dataset_drilldown_view(request, dataset_id):

    dataset = get_object_or_404(
        Dataset,
        id=dataset_id,
        business__owner=request.user
    )

    try:

        df = read_dataset(dataset)

        metric = request.GET.get(
            'metric',
            'all_records'
        )

        value = request.GET.get(
            'value',
            ''
        ).strip()

        search = request.GET.get(
            'search',
            ''
        ).strip().lower()

        try:

            page = max(
                1,
                int(request.GET.get('page', 1))
            )

        except (ValueError, TypeError):

            page = 1

        try:

            page_size = int(
                request.GET.get('page_size', 20)
            )

            page_size = min(
                max(page_size, 1),
                100
            )

        except (ValueError, TypeError):

            page_size = 20

        if df.empty:

            return JsonResponse({

                'success': True,
                'metric': metric,
                'value': value,
                'columns': list(map(str, df.columns)),
                'rows': [],
                'total': 0,
                'page': 1,
                'page_size': page_size,
                'total_pages': 0,

            })

        mapping = get_dataset_mapping(
            df,
            dataset
        )

        customer_column = mapping.get('customer_id')
        revenue_column = mapping.get('revenue')
        quantity_column = mapping.get('quantity')
        order_column = mapping.get('order_id')
        product_column = mapping.get('product_name')
        category_column = mapping.get('category')
        date_column = mapping.get('date')

        filtered_df = df.copy()

        # ==================================
        # 1. ALL RECORDS
        # ==================================

        if metric == 'all_records':

            pass

        # ==================================
        # 2. TOTAL REVENUE
        # ==================================

        elif metric == 'total_revenue':

            if (
                not revenue_column
                or revenue_column not in df.columns
            ):

                filtered_df = df.iloc[0:0]

            else:

                filtered_df = filter_valid_numeric_records(
                    filtered_df,
                    revenue_column
                )

        # ==================================
        # 3. TOTAL QUANTITY
        # ==================================

        elif metric == 'total_quantity':

            if (
                not quantity_column
                or quantity_column not in df.columns
            ):

                filtered_df = df.iloc[0:0]

            else:

                filtered_df = filter_valid_numeric_records(
                    filtered_df,
                    quantity_column
                )

        # ==================================
        # 4. AVERAGE ORDER VALUE
        # ==================================

        elif metric == 'average_order_value':

            if (
                not order_column
                or order_column not in df.columns
                or not revenue_column
                or revenue_column not in df.columns
            ):

                filtered_df = pd.DataFrame()

            else:

                order_ids = get_valid_identifiers(
                    df,
                    order_column
                )

                revenue_values = get_valid_numeric_data(
                    df,
                    revenue_column
                )

                valid_indexes = order_ids.index.intersection(
                    revenue_values.index
                )

                order_data = df.loc[
                    valid_indexes
                ].copy()

                order_data['_drill_order_id'] = order_ids.loc[
                    valid_indexes
                ]

                order_data['_drill_revenue'] = revenue_values.loc[
                    valid_indexes
                ]

                filtered_df = order_data.groupby(
                    '_drill_order_id',
                    as_index=False
                )['_drill_revenue'].sum()

                filtered_df = filtered_df.rename(
                    columns={
                        '_drill_order_id': 'Order ID',
                        '_drill_revenue': 'Order Revenue',
                    }
                )

        # ==================================
        # 5. TOTAL CUSTOMERS
        # ==================================

        elif metric == 'total_customers':

            if (
                not customer_column
                or customer_column not in df.columns
            ):

                filtered_df = pd.DataFrame()

            else:

                filtered_df = get_customer_summary(
                    df,
                    mapping
                )

        # ==================================
        # 6. REPEAT CUSTOMERS
        # ==================================

        elif metric == 'repeat_customers':

            if (
                not customer_column
                or customer_column not in df.columns
            ):

                filtered_df = pd.DataFrame()

            else:

                customer_summary = get_customer_summary(
                    df,
                    mapping
                )

                if customer_summary.empty:

                    filtered_df = pd.DataFrame()

                else:

                    filtered_df = customer_summary[
                        customer_summary['orders'] > 1
                    ].copy()

        # ==================================
        # 7. CUSTOMER SEGMENT
        # ==================================

        elif metric == 'customer_segment':

            if (
                not customer_column
                or customer_column not in df.columns
            ):

                filtered_df = pd.DataFrame()

            else:

                customer_summary = get_customer_summary(
                    df,
                    mapping
                )

                if customer_summary.empty:

                    filtered_df = pd.DataFrame()

                else:

                    allowed_segments = get_segment_aliases(
                        value
                    )

                    filtered_df = customer_summary[
                        customer_summary['segment'].isin(
                            allowed_segments
                        )
                    ].copy()

        # ==================================
        # 8. TOP CUSTOMERS
        # ==================================

        elif metric == 'top_customers':

            if (
                not customer_column
                or customer_column not in df.columns
            ):

                filtered_df = pd.DataFrame()

            else:

                customer_summary = get_customer_summary(
                    df,
                    mapping
                )

                if customer_summary.empty:

                    filtered_df = pd.DataFrame()

                else:

                    filtered_df = customer_summary[
                        customer_summary['customer_id'].astype(str) == value
                    ].copy()

        # ==================================
        # 9. TOP PRODUCTS
        # ==================================

        elif metric == 'top_products':

            if (
                not product_column
                or product_column not in df.columns
            ):

                filtered_df = df.iloc[0:0]

            else:

                product_names = get_valid_identifiers(
                    df,
                    product_column
                )

                filtered_df = df.loc[
                    product_names.index[
                        product_names.astype(str) == value
                    ]
                ].copy()

        # ==================================
        # 10. TOTAL PRODUCTS
        # ==================================

        elif metric == 'total_products':

            filtered_df = get_product_summary(
                df,
                mapping
            )

        # ==================================
        # 11. CATEGORIES
        # ==================================

        elif metric == 'categories':

            if (
                not category_column
                or category_column not in df.columns
            ):

                filtered_df = df.iloc[0:0]

            else:

                categories = get_valid_identifiers(
                    df,
                    category_column
                )

                filtered_df = df.loc[
                    categories.index[
                        categories.astype(str) == value
                    ]
                ].copy()

        # ==================================
        # 12. MONTHLY REVENUE
        # ==================================

        elif metric == 'monthly_revenue':

            if (
                not date_column
                or date_column not in df.columns
            ):

                filtered_df = df.iloc[0:0]

            else:

                dates = get_valid_dates(
                    df,
                    date_column
                )

                matching_dates = (
                    dates.dt.strftime('%Y-%m') == value
                )

                filtered_df = df.loc[
                    matching_dates
                ].copy()

                if (
                    revenue_column
                    and revenue_column in filtered_df.columns
                ):

                    filtered_df = filter_valid_numeric_records(
                        filtered_df,
                        revenue_column
                    )

        # ==================================
        # INVALID METRIC
        # ==================================

        else:

            return JsonResponse({

                'success': False,
                'error': 'Invalid analytics metric.',

            }, status=400)

        # ==================================
        # SEARCH
        # ==================================

        if search and not filtered_df.empty:

            search_mask = pd.Series(
                False,
                index=filtered_df.index
            )

            for column in filtered_df.columns:

                column_values = (
                    filtered_df[column]
                    .astype('string')
                    .fillna('')
                )

                search_mask |= column_values.str.contains(
                    search,
                    case=False,
                    regex=False,
                    na=False
                )

            filtered_df = filtered_df.loc[
                search_mask
            ].copy()

        # ==================================
        # PAGINATION
        # ==================================

        total = len(filtered_df)

        total_pages = (
            math.ceil(total / page_size)
            if total > 0
            else 0
        )

        if total_pages > 0:

            page = min(
                page,
                total_pages
            )

        else:

            page = 1

        start = (page - 1) * page_size
        end = start + page_size

        page_df = filtered_df.iloc[
            start:end
        ]

        # ==================================
        # JSON RESPONSE
        # ==================================

        columns = [
            str(column)
            for column in page_df.columns
            if not str(column).startswith('_drill_')
        ]

        rows = []

        for _, row in page_df.iterrows():

            record = {}

            for column in columns:

                record[column] = convert_value(
                    row[column]
                )

            rows.append(record)

        return JsonResponse({

            'success': True,
            'metric': metric,
            'value': value,
            'columns': columns,
            'rows': rows,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': total_pages,

        })

    except Exception:

        logger.exception(
            "Drill-down failed for dataset %s",
            dataset_id
        )

        return JsonResponse({

            'success': False,

            'error': (
                'Unable to load drill-down records. '
                'Please try again.'
            ),

        }, status=500)