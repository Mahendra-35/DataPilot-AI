import pandas as pd
import re


def detect_data_type(series):

    if pd.api.types.is_bool_dtype(series):
        return "Boolean"

    elif pd.api.types.is_integer_dtype(series):
        return "Integer"

    elif pd.api.types.is_float_dtype(series):
        return "Decimal"

    elif pd.api.types.is_datetime64_any_dtype(series):
        return "Date / Time"

    else:
        return "Text"


def calculate_column_quality(missing_percentage):

    if missing_percentage == 0:
        return "Excellent"

    elif missing_percentage <= 5:
        return "Good"

    elif missing_percentage <= 20:
        return "Needs Attention"

    else:
        return "Poor"


def profile_dataset(df):

    total_rows = len(df)
    total_columns = len(df.columns)

    # --------------------------------
    # 1. Basic Dataset Statistics
    # --------------------------------

    total_cells = total_rows * total_columns

    missing_values = int(df.isna().sum().sum())

    duplicate_rows = int(df.duplicated().sum())

    memory_usage = int(
        df.memory_usage(deep=True).sum()
    )

    if total_cells > 0:

        completeness = round(
            ((total_cells - missing_values) / total_cells) * 100,
            2
        )

    else:

        completeness = 0


    # --------------------------------
    # 2. Column-Level Analysis
    # --------------------------------

    column_profiles = []

    insights = []

    duplicate_column_names = (
        df.columns[df.columns.duplicated()].tolist()
    )

    for index, column in enumerate(df.columns):

        series = df.iloc[:, index]

        missing_count = int(series.isna().sum())

        unique_count = int(series.nunique())

        if total_rows > 0:

            missing_percentage = round(
                (missing_count / total_rows) * 100,
                2
            )

        else:

            missing_percentage = 0


        data_type = detect_data_type(series)

        quality = calculate_column_quality(
            missing_percentage
        )


        column_profiles.append({

            "column_name": str(column),

            "data_type": data_type,

            "missing_count": missing_count,

            "missing_percentage": missing_percentage,

            "unique_count": unique_count,

            "quality": quality,

        })


        # Missing value insights

        if missing_count > 0:

            insights.append({

                "type": "warning",

                "column": str(column),

                "message": (
                    f"{column} contains {missing_count} "
                    f"missing values ({missing_percentage}%)."
                )

            })


        # Constant column detection

        if total_rows > 0 and unique_count <= 1:

            insights.append({

                "type": "info",

                "column": str(column),

                "message": (
                    f"{column} contains only one unique value "
                    "or no unique values."
                )

            })


        # Email validation

        if "email" in str(column).lower():

            email_pattern = (
                r"^[A-Za-z0-9._%+-]+@"
                r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
            )

            email_values = series.dropna().astype(str)

            invalid_emails = email_values[
                ~email_values.str.match(
                    email_pattern,
                    na=False
                )
            ]

            if len(invalid_emails) > 0:

                insights.append({

                    "type": "warning",

                    "column": str(column),

                    "message": (
                        f"{len(invalid_emails)} potentially invalid "
                        "email addresses detected."
                    )

                })


        # Negative business values detection

        business_keywords = [
            "sales",
            "amount",
            "price",
            "revenue",
            "cost",
            "quantity"
        ]

        column_lower = str(column).lower()

        if any(
            keyword in column_lower
            for keyword in business_keywords
        ) and pd.api.types.is_numeric_dtype(series):

            negative_count = int((series.dropna() < 0).sum())

            if negative_count > 0:

                insights.append({

                    "type": "warning",

                    "column": str(column),

                    "message": (
                        f"{negative_count} negative values detected. "
                        "Review whether these are valid business records."
                    )

                })


    # --------------------------------
    # 3. Duplicate Record Analysis
    # --------------------------------

    if duplicate_rows > 0:

        insights.append({

            "type": "warning",

            "column": None,

            "message": (
                f"{duplicate_rows} duplicate records detected."
            )

        })


    # --------------------------------
    # 4. Duplicate Column Analysis
    # --------------------------------

    if duplicate_column_names:

        insights.append({

            "type": "warning",

            "column": None,

            "message": (
                "Duplicate column names detected: "
                + ", ".join(map(str, duplicate_column_names))
            )

        })


    # --------------------------------
    # 5. Data Quality Score
    # --------------------------------

    if total_rows == 0 or total_columns == 0:

        quality_score = 0

    else:

        missing_penalty = (
            (missing_values / total_cells) * 70
            if total_cells > 0 else 0
        )

        duplicate_penalty = (
            (duplicate_rows / total_rows) * 30
        )

        quality_score = round(
            max(
                0,
                100 - missing_penalty - duplicate_penalty
            ),
            2
        )


    if quality_score >= 90:
        quality_label = "Excellent"

    elif quality_score >= 75:
        quality_label = "Good"

    elif quality_score >= 50:
        quality_label = "Needs Improvement"

    else:
        quality_label = "Poor"


    # --------------------------------
    # 6. Final Profiling Result
    # --------------------------------

    return {

        "total_rows": total_rows,

        "total_columns": total_columns,

        "missing_values": missing_values,

        "duplicate_rows": duplicate_rows,

        "completeness": completeness,

        "memory_usage": memory_usage,

        "quality_score": quality_score,

        "quality_label": quality_label,

        "column_profiles": column_profiles,

        "insights": insights,

        "duplicate_column_names": duplicate_column_names,

    }