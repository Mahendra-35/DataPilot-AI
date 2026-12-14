import logging
from io import BytesIO
from pathlib import Path

import pandas as pd

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.files.base import ContentFile
from django.http import FileResponse
from django.utils.text import slugify

from apps.businesses.models import Business

from apps.analytics.mappings import detect_column_mapping
from apps.analytics.validation import validate_column_mapping
from apps.analytics.engine import generate_analytics

from .forms import DatasetUploadForm, DatasetColumnMappingForm
from .models import Dataset, CleanedDataset

from .profiling import profile_dataset

from .cleaning import (
    get_cleaning_suggestions,
    apply_cleaning_actions
)

logger = logging.getLogger(__name__)


# =====================================================
# 1. BUSINESS HELPER
# =====================================================

def get_user_business(user):

    print("\n========== DATASET BUSINESS DEBUG ==========")
    print("Authenticated:", user.is_authenticated)
    print("Username:", user.username)
    print("User ID:", user.id)

    business = Business.objects.filter(
        owner=user
    ).order_by('id').first()

    print("Business Found:", business is not None)

    if business:
        print("Business ID:", business.id)
        print("Business Name:", business.name)
        print("Business Status:", business.status)

    print("============================================\n")

    return business


def redirect_to_business_registration(request):

    messages.warning(
        request,
        'Your business profile could not be found. Please contact support.'
    )

    return redirect('business_dashboard')


# =====================================================
# 2. DATASET ACCESS HELPER
# =====================================================

def get_business_dataset(user, dataset_id, ready_only=False):

    business = get_user_business(user)

    if not business:
        return None, None

    filters = {
        'id': dataset_id,
        'business': business
    }

    if ready_only:
        filters['status'] = 'ready'

    dataset = get_object_or_404(
        Dataset,
        **filters
    )

    return business, dataset


# =====================================================
# 3. READ DATASET
# =====================================================

def get_dataset_dataframe(dataset):

    if not dataset.file:
        raise ValueError('Dataset file is unavailable.')

    with dataset.file.open('rb') as file_obj:

        if dataset.file_type == 'csv':

            try:
                file_obj.seek(0)

                df = pd.read_csv(
                    file_obj,
                    encoding='utf-8-sig'
                )

            except UnicodeDecodeError:

                file_obj.seek(0)

                df = pd.read_csv(
                    file_obj,
                    encoding='cp1252'
                )

        elif dataset.file_type == 'xlsx':

            file_obj.seek(0)

            df = pd.read_excel(
                file_obj,
                engine='openpyxl'
            )

        else:
            raise ValueError('Unsupported file format.')

    if df.empty or len(df.columns) == 0:
        raise ValueError(
            'The uploaded dataset contains no records.'
        )

    return df


# =====================================================
# 4. AVAILABLE CLEANING ACTIONS
# =====================================================

def get_available_cleaning_actions(df):

    suggestions = get_cleaning_suggestions(df)

    supported_actions = {
        'duplicates',
        'whitespace',
        'missing_numeric_median',
        'missing_text_mode',
    }

    return {
        suggestion['type']
        for suggestion in suggestions
        if suggestion.get('type') in supported_actions
    }


# =====================================================
# 5. DATASET UPLOAD
# =====================================================

@login_required(login_url='login')
def dataset_upload_view(request):

    business = get_user_business(request.user)

    if not business:
        return redirect_to_business_registration(request)

    if request.method == 'POST':

        form = DatasetUploadForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            dataset = form.save(commit=False)

            dataset.business = business
            dataset.uploaded_by = request.user

            extension = Path(
                dataset.file.name
            ).suffix.lower().replace('.', '')

            if extension not in ['csv', 'xlsx']:

                messages.error(
                    request,
                    'Only CSV and XLSX files are supported.'
                )

                return render(
                    request,
                    'datasets/upload.html',
                    {
                        'form': form,
                        'business': business
                    }
                )

            dataset.file_type = extension
            dataset.status = 'processing'

            dataset.save()

            try:

                df = get_dataset_dataframe(dataset)

                dataset.row_count = len(df)
                dataset.column_count = len(df.columns)
                dataset.status = 'ready'

                dataset.save(
                    update_fields=[
                        'row_count',
                        'column_count',
                        'status'
                    ]
                )

                messages.success(
                    request,
                    'Dataset uploaded and processed successfully!'
                )

                return redirect('dataset_list')

            except Exception:

                logger.exception(
                    'Dataset upload processing failed. Dataset ID: %s',
                    dataset.id
                )

                dataset.status = 'failed'
                dataset.row_count = 0
                dataset.column_count = 0

                dataset.save(
                    update_fields=[
                        'status',
                        'row_count',
                        'column_count'
                    ]
                )

                messages.error(
                    request,
                    'Dataset processing failed. Please check your file.'
                )

                return redirect('dataset_list')

    else:

        form = DatasetUploadForm()

    return render(
        request,
        'datasets/upload.html',
        {
            'form': form,
            'business': business
        }
    )


# =====================================================
# 6. DATASET LIST
# =====================================================

@login_required(login_url='login')
def dataset_list_view(request):

    business = get_user_business(request.user)

    if not business:
        return redirect_to_business_registration(request)

    datasets = Dataset.objects.filter(
        business=business
    ).order_by('-uploaded_at')

    return render(
        request,
        'datasets/list.html',
        {
            'business': business,
            'datasets': datasets
        }
    )


# =====================================================
# 7. DATASET PREVIEW
# =====================================================

@login_required(login_url='login')
def dataset_preview_view(request, dataset_id):

    business, dataset = get_business_dataset(
        request.user,
        dataset_id
    )

    if not business:
        return redirect_to_business_registration(request)

    cleaned_versions = dataset.cleaned_versions.order_by(
        '-created_at'
    )

    try:

        df = get_dataset_dataframe(dataset)

        profile = profile_dataset(df)

        cleaning_suggestions = get_cleaning_suggestions(df)

        column_mapping = (
            dataset.column_mapping
            if dataset.column_mapping
            else detect_column_mapping(df)
        )

        mapping_validation = validate_column_mapping(
            df,
            column_mapping
        )

        analytics = None
        analytics_error = None

        if mapping_validation['readiness'] != 'Not Ready':

            try:

                analytics = generate_analytics(
                    df,
                    column_mapping
                )

            except Exception:

                logger.exception(
                    'Analytics generation failed. Dataset ID: %s',
                    dataset.id
                )

                analytics_error = (
                    'Unable to generate analytics for this dataset.'
                )

        preview_df = df.head(20)

        columns = preview_df.columns.tolist()

        rows = preview_df.fillna('').to_dict(
            orient='records'
        )

        context = {
            'business': business,
            'dataset': dataset,

            'columns': columns,
            'rows': rows,

            'total_columns': len(columns),
            'preview_count': len(rows),

            'profile': profile,

            'cleaning_suggestions': cleaning_suggestions,
            'cleaned_versions': cleaned_versions,

            'column_mapping': column_mapping,
            'mapping_validation': mapping_validation,

            'analytics': analytics,
            'analytics_error': analytics_error,

            'error': None,
        }

    except Exception:

        logger.exception(
            'Dataset preview failed. Dataset ID: %s',
            dataset.id
        )

        context = {
            'business': business,
            'dataset': dataset,

            'columns': [],
            'rows': [],

            'total_columns': 0,
            'preview_count': 0,

            'profile': None,

            'cleaning_suggestions': [],
            'cleaned_versions': cleaned_versions,

            'column_mapping': {},
            'mapping_validation': None,

            'analytics': None,
            'analytics_error': None,

            'error': (
                'Unable to preview this dataset. '
                'Please check the uploaded file.'
            ),
        }

    return render(
        request,
        'datasets/preview.html',
        context
    )


# =====================================================
# 8. COLUMN MAPPING
# =====================================================

@login_required(login_url='login')
def dataset_mapping_view(request, dataset_id):

    business, dataset = get_business_dataset(
        request.user,
        dataset_id,
        ready_only=True
    )

    if not business:
        return redirect_to_business_registration(request)

    try:

        df = get_dataset_dataframe(dataset)

        available_columns = df.columns.tolist()

        initial_mapping = (
            dataset.column_mapping
            if dataset.column_mapping
            else detect_column_mapping(df)
        )

        if request.method == 'POST':

            form = DatasetColumnMappingForm(
                request.POST,
                columns=available_columns
            )

            if form.is_valid():

                selected_mapping = {
                    field: column
                    for field, column in form.cleaned_data.items()
                    if column
                }

                mapping_validation = validate_column_mapping(
                    df,
                    selected_mapping
                )

                if mapping_validation['readiness'] == 'Not Ready':

                    messages.error(
                        request,
                        'Revenue column is required. Please select a valid revenue column.'
                    )

                else:

                    dataset.column_mapping = selected_mapping

                    dataset.save(
                        update_fields=['column_mapping']
                    )

                    if mapping_validation['readiness'] == 'Needs Review':

                        messages.warning(
                            request,
                            'Column mapping saved, but some optional fields need review.'
                        )

                    else:

                        messages.success(
                            request,
                            'Column mapping saved successfully!'
                        )

                    return redirect(
                        'dataset_preview',
                        dataset_id=dataset.id
                    )

        else:

            form = DatasetColumnMappingForm(
                columns=available_columns,
                initial=initial_mapping
            )

        return render(
            request,
            'datasets/mapping.html',
            {
                'business': business,
                'dataset': dataset,
                'form': form,
                'available_columns': available_columns,
            }
        )

    except Exception:

        logger.exception(
            'Column mapping failed. Dataset ID: %s',
            dataset.id
        )

        messages.error(
            request,
            'Unable to load column mapping. Please try again.'
        )

        return redirect(
            'dataset_preview',
            dataset_id=dataset.id
        )


# =====================================================
# 9. DATASET CLEANING
# =====================================================

@login_required(login_url='login')
def dataset_clean_view(request, dataset_id):

    business, dataset = get_business_dataset(
        request.user,
        dataset_id,
        ready_only=True
    )

    if not business:
        return redirect_to_business_registration(request)

    try:

        df = get_dataset_dataframe(dataset)

        cleaning_suggestions = get_cleaning_suggestions(df)

        if request.method == 'POST':

            selected_actions = request.POST.getlist(
                'selected_actions'
            )

            if not selected_actions:

                messages.warning(
                    request,
                    'Please select at least one cleaning action.'
                )

                return redirect(
                    'dataset_clean',
                    dataset_id=dataset.id
                )

            available_actions = get_available_cleaning_actions(df)

            if not set(selected_actions).issubset(available_actions):

                messages.error(
                    request,
                    'One or more selected actions are not supported.'
                )

                return redirect(
                    'dataset_clean',
                    dataset_id=dataset.id
                )

            cleaned_df, cleaning_history = apply_cleaning_actions(
                df,
                selected_actions
            )

            context = {
                'business': business,
                'dataset': dataset,

                'original_rows': len(df),
                'cleaned_rows': len(cleaned_df),

                'original_columns': len(df.columns),
                'cleaned_columns': len(cleaned_df.columns),

                'before_columns': df.columns.tolist(),
                'after_columns': cleaned_df.columns.tolist(),

                'before_data': df.head(10).fillna('').to_dict(
                    orient='records'
                ),

                'after_data': cleaned_df.head(10).fillna('').to_dict(
                    orient='records'
                ),

                'cleaning_history': cleaning_history,
                'selected_actions': selected_actions,
            }

            return render(
                request,
                'datasets/clean_preview.html',
                context
            )

        return render(
            request,
            'datasets/clean.html',
            {
                'business': business,
                'dataset': dataset,
                'cleaning_suggestions': cleaning_suggestions,
                'row_count': len(df),
                'column_count': len(df.columns),
            }
        )

    except Exception:

        logger.exception(
            'Dataset cleaning failed. Dataset ID: %s',
            dataset.id
        )

        messages.error(
            request,
            'Unable to process this dataset. Please try again.'
        )

        return redirect(
            'dataset_preview',
            dataset_id=dataset.id
        )


# =====================================================
# 10. SAVE CLEANED DATASET
# =====================================================

@login_required(login_url='login')
def dataset_clean_save_view(request, dataset_id):

    if request.method != 'POST':

        return redirect(
            'dataset_preview',
            dataset_id=dataset_id
        )

    business, dataset = get_business_dataset(
        request.user,
        dataset_id,
        ready_only=True
    )

    if not business:
        return redirect_to_business_registration(request)

    try:

        df = get_dataset_dataframe(dataset)

        selected_actions = request.POST.getlist(
            'selected_actions'
        )

        if not selected_actions:

            messages.warning(
                request,
                'No cleaning actions selected.'
            )

            return redirect(
                'dataset_clean',
                dataset_id=dataset.id
            )

        available_actions = get_available_cleaning_actions(df)

        if not set(selected_actions).issubset(available_actions):

            messages.error(
                request,
                'Invalid cleaning actions submitted.'
            )

            return redirect(
                'dataset_clean',
                dataset_id=dataset.id
            )

        cleaned_df, cleaning_history = apply_cleaning_actions(
            df,
            selected_actions
        )

        safe_name = slugify(
            Path(dataset.name).stem
        ) or 'dataset'

        if dataset.file_type == 'csv':

            file_content = cleaned_df.to_csv(
                index=False
            ).encode('utf-8-sig')

            filename = f'{safe_name}_cleaned.csv'

        elif dataset.file_type == 'xlsx':

            output = BytesIO()

            with pd.ExcelWriter(
                output,
                engine='openpyxl'
            ) as writer:

                cleaned_df.to_excel(
                    writer,
                    index=False,
                    sheet_name='Cleaned Data'
                )

            file_content = output.getvalue()

            filename = f'{safe_name}_cleaned.xlsx'

        else:

            raise ValueError('Unsupported file format.')

        cleaned_dataset = CleanedDataset(
            original_dataset=dataset,
            name=f'{dataset.name} - Cleaned',
            row_count=len(cleaned_df),
            column_count=len(cleaned_df.columns),
            cleaning_actions=selected_actions,
            cleaning_history=cleaning_history
        )

        cleaned_dataset.file.save(
            filename,
            ContentFile(file_content),
            save=True
        )

        messages.success(
            request,
            'Cleaned dataset saved successfully!'
        )

        return redirect(
            'dataset_preview',
            dataset_id=dataset.id
        )

    except Exception:

        logger.exception(
            'Saving cleaned dataset failed. Dataset ID: %s',
            dataset.id
        )

        messages.error(
            request,
            'Unable to save the cleaned dataset. Please try again.'
        )

        return redirect(
            'dataset_clean',
            dataset_id=dataset.id
        )


# =====================================================
# 11. DOWNLOAD CLEANED DATASET
# =====================================================

@login_required(login_url='login')
def download_cleaned_dataset_view(request, cleaned_dataset_id):

    business = get_user_business(request.user)

    if not business:
        return redirect_to_business_registration(request)

    cleaned_dataset = get_object_or_404(
        CleanedDataset,
        id=cleaned_dataset_id,
        original_dataset__business=business
    )

    if not cleaned_dataset.file:

        messages.error(
            request,
            'Cleaned file is unavailable.'
        )

        return redirect(
            'dataset_preview',
            dataset_id=cleaned_dataset.original_dataset_id
        )

    filename = Path(
        cleaned_dataset.file.name
    ).name

    return FileResponse(
        cleaned_dataset.file.open('rb'),
        as_attachment=True,
        filename=filename
    )