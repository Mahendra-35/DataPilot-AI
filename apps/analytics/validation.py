import pandas as pd


# ==========================================
# 1. REQUIRED BUSINESS FIELDS
# ==========================================

REQUIRED_FIELDS = [
    'revenue',
]

OPTIONAL_FIELDS = [
    'date',
    'quantity',
    'customer_id',
    'customer_name',
    'product_id',
    'product_name',
    'category',
    'order_id',
]


# ==========================================
# 2. VALIDATE COLUMN DATA TYPES
# ==========================================

def validate_column_data(df, field, column):

    if column not in df.columns:

        return {
            'valid': False,
            'message': 'Detected column does not exist.'
        }

    series = df[column]

    if series.isna().all():

        return {
            'valid': False,
            'message': 'Column contains only missing values.'
        }

    # Revenue must be numeric
    if field == 'revenue':

        numeric_values = pd.to_numeric(
            series,
            errors='coerce'
        )

        if numeric_values.notna().sum() == 0:

            return {
                'valid': False,
                'message': 'Revenue column must contain numeric values.'
            }

    # Quantity must be numeric
    elif field == 'quantity':

        numeric_values = pd.to_numeric(
            series,
            errors='coerce'
        )

        if numeric_values.notna().sum() == 0:

            return {
                'valid': False,
                'message': 'Quantity column must contain numeric values.'
            }

    # Date must contain valid dates
    elif field == 'date':

        date_values = pd.to_datetime(
            series,
            errors='coerce'
        )

        if date_values.notna().sum() == 0:

            return {
                'valid': False,
                'message': 'Date column must contain valid dates.'
            }

    return {
        'valid': True,
        'message': 'Column validation successful.'
    }


# ==========================================
# 3. VALIDATE COMPLETE COLUMN MAPPING
# ==========================================

def validate_column_mapping(df, mapping):

    results = []

    valid_count = 0
    missing_count = 0
    invalid_count = 0

    all_fields = REQUIRED_FIELDS + OPTIONAL_FIELDS

    for field in all_fields:

        column = mapping.get(field)

        is_required = field in REQUIRED_FIELDS

        # Column not detected
        if not column:

            if is_required:
                status = 'missing'
                message = 'Required column was not detected.'
                missing_count += 1

            else:
                status = 'optional'
                message = 'Optional column was not detected.'

            results.append({
                'field': field,
                'column': None,
                'required': is_required,
                'status': status,
                'message': message,
            })

            continue

        # Validate detected column
        validation = validate_column_data(
            df,
            field,
            column
        )

        if validation['valid']:

            status = 'valid'
            valid_count += 1

        else:

            status = 'invalid'
            invalid_count += 1

        results.append({
            'field': field,
            'column': column,
            'required': is_required,
            'status': status,
            'message': validation['message'],
        })

    # Overall readiness
    if missing_count > 0 or any(
        item['status'] == 'invalid' and item['required']
        for item in results
    ):

        readiness = 'Not Ready'

    elif invalid_count > 0:

        readiness = 'Needs Review'

    else:

        readiness = 'Ready'

    return {
        'results': results,
        'valid_count': valid_count,
        'missing_count': missing_count,
        'invalid_count': invalid_count,
        'readiness': readiness,
    }