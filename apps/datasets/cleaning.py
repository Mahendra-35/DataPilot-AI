import pandas as pd


# ==========================================
# 1. HELPER: CHECK STRING VALUE
# ==========================================

def is_string_value(value):

    return isinstance(value, str)


# ==========================================
# 2. GET CLEANING SUGGESTIONS
# ==========================================

def get_cleaning_suggestions(df):

    suggestions = []

    normalized_df = df.copy()

    # Normalize actual string values for duplicate detection
    for column in normalized_df.columns:

        normalized_df[column] = normalized_df[column].map(
            lambda value: value.strip()
            if isinstance(value, str)
            else value
        )

    # ======================================
    # 1. DUPLICATE RECORDS
    # ======================================

    duplicate_count = int(
        normalized_df.duplicated().sum()
    )

    if duplicate_count > 0:

        suggestions.append({
            'type': 'duplicates',
            'title': 'Duplicate Records',
            'description': (
                f'{duplicate_count} duplicate records detected.'
            ),
            'count': duplicate_count,
            'action': 'Remove duplicate rows',
            'recommended': True,
        })

    # ======================================
    # 2. MISSING NUMERIC VALUES
    # ======================================

    numeric_columns = df.select_dtypes(
        include='number'
    ).columns

    numeric_missing = sum(
        int(df[column].isna().sum())
        for column in numeric_columns
    )

    if numeric_missing > 0:

        suggestions.append({
            'type': 'missing_numeric_median',
            'title': 'Missing Numeric Values',
            'description': (
                f'{numeric_missing} missing numeric values detected. '
                'They can be filled using column medians.'
            ),
            'count': numeric_missing,
            'action': 'Fill missing values with median',
            'recommended': True,
        })

    # ======================================
    # 3. MISSING TEXT VALUES
    # ======================================

    text_columns = df.select_dtypes(
        include=['object', 'string']
    ).columns

    text_missing = sum(
        int(df[column].isna().sum())
        for column in text_columns
    )

    if text_missing > 0:

        suggestions.append({
            'type': 'missing_text_mode',
            'title': 'Missing Text Values',
            'description': (
                f'{text_missing} missing text values detected. '
                'They can be filled using the most frequent value.'
            ),
            'count': text_missing,
            'action': 'Fill missing values with mode',
            'recommended': True,
        })

    # ======================================
    # 4. EXTRA WHITESPACE
    # ======================================

    for column in df.columns:

        whitespace_mask = df[column].map(
            lambda value: (
                isinstance(value, str)
                and value != value.strip()
            )
        )

        whitespace_count = int(
            whitespace_mask.sum()
        )

        if whitespace_count > 0:

            suggestions.append({
                'type': 'whitespace',
                'title': 'Extra Whitespace',
                'column': str(column),
                'description': (
                    f'{whitespace_count} values contain '
                    f'extra spaces in {column}.'
                ),
                'count': whitespace_count,
                'action': 'Remove extra spaces',
                'recommended': True,
            })

    return suggestions


# ==========================================
# 3. APPLY CLEANING ACTIONS
# ==========================================

def apply_cleaning_actions(df, selected_actions):

    cleaned_df = df.copy()

    cleaning_history = []

    allowed_actions = {
        'duplicates',
        'whitespace',
        'missing_numeric_median',
        'missing_text_mode',
    }

    selected_actions = set(selected_actions)

    invalid_actions = selected_actions - allowed_actions

    if invalid_actions:

        raise ValueError(
            f'Unsupported cleaning actions: {invalid_actions}'
        )

    # ======================================
    # 1. REMOVE EXTRA WHITESPACE
    # ======================================

    if 'whitespace' in selected_actions:

        affected_values = 0
        affected_row_indexes = set()

        for column in cleaned_df.columns:

            original = cleaned_df[column]

            whitespace_mask = original.map(
                lambda value: (
                    isinstance(value, str)
                    and value != value.strip()
                )
            )

            affected_values += int(
                whitespace_mask.sum()
            )

            affected_row_indexes.update(
                original.index[whitespace_mask].tolist()
            )

            cleaned_df[column] = original.map(
                lambda value: value.strip()
                if isinstance(value, str)
                else value
            )

        cleaning_history.append({
            'action': 'Remove Extra Whitespace',
            'affected_rows': len(affected_row_indexes),
            'affected_values': affected_values,
            'status': (
                'Completed'
                if affected_values > 0
                else 'Skipped'
            )
        })

    # ======================================
    # 2. REMOVE DUPLICATE RECORDS
    # ======================================

    if 'duplicates' in selected_actions:

        before_count = len(cleaned_df)

        cleaned_df = cleaned_df.drop_duplicates()

        removed_count = before_count - len(cleaned_df)

        cleaning_history.append({
            'action': 'Remove Duplicate Records',
            'affected_rows': removed_count,
            'affected_values': 0,
            'status': (
                'Completed'
                if removed_count > 0
                else 'Skipped'
            )
        })

    # ======================================
    # 3. FILL NUMERIC MISSING VALUES
    # ======================================

    if 'missing_numeric_median' in selected_actions:

        affected_values = 0
        affected_row_indexes = set()
        skipped_columns = []

        numeric_columns = cleaned_df.select_dtypes(
            include='number'
        ).columns

        for column in numeric_columns:

            missing_mask = cleaned_df[column].isna()

            missing_count = int(
                missing_mask.sum()
            )

            if missing_count == 0:
                continue

            median_value = cleaned_df[column].median()

            if pd.isna(median_value):

                skipped_columns.append(str(column))
                continue

            cleaned_df[column] = cleaned_df[column].fillna(
                median_value
            )

            affected_values += missing_count

            affected_row_indexes.update(
                cleaned_df.index[missing_mask].tolist()
            )

        cleaning_history.append({
            'action': 'Fill Numeric Missing Values with Median',
            'affected_rows': len(affected_row_indexes),
            'affected_values': affected_values,
            'skipped_columns': skipped_columns,
            'status': (
                'Completed'
                if affected_values > 0
                else 'Skipped'
            )
        })

    # ======================================
    # 4. FILL TEXT MISSING VALUES
    # ======================================

    if 'missing_text_mode' in selected_actions:

        affected_values = 0
        affected_row_indexes = set()
        skipped_columns = []

        text_columns = cleaned_df.select_dtypes(
            include=['object', 'string']
        ).columns

        for column in text_columns:

            missing_mask = cleaned_df[column].isna()

            missing_count = int(
                missing_mask.sum()
            )

            if missing_count == 0:
                continue

            mode_values = cleaned_df[column].mode(
                dropna=True
            )

            if mode_values.empty:

                skipped_columns.append(str(column))
                continue

            cleaned_df[column] = cleaned_df[column].fillna(
                mode_values.iloc[0]
            )

            affected_values += missing_count

            affected_row_indexes.update(
                cleaned_df.index[missing_mask].tolist()
            )

        cleaning_history.append({
            'action': 'Fill Text Missing Values with Mode',
            'affected_rows': len(affected_row_indexes),
            'affected_values': affected_values,
            'skipped_columns': skipped_columns,
            'status': (
                'Completed'
                if affected_values > 0
                else 'Skipped'
            )
        })

    return cleaned_df, cleaning_history