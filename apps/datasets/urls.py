from django.urls import path
from . import views


urlpatterns = [

    # Dataset Upload
    path(
        'upload/',
        views.dataset_upload_view,
        name='dataset_upload'
    ),

    # Dataset List
    path(
        'my-datasets/',
        views.dataset_list_view,
        name='dataset_list'
    ),

    # Dataset Preview
    path(
        'preview/<int:dataset_id>/',
        views.dataset_preview_view,
        name='dataset_preview'
    ),

    # Business Column Mapping
    path(
        'mapping/<int:dataset_id>/',
        views.dataset_mapping_view,
        name='dataset_mapping'
    ),

    # Dataset Cleaning
    path(
        'clean/<int:dataset_id>/',
        views.dataset_clean_view,
        name='dataset_clean'
    ),

    # Save Cleaned Dataset
    path(
        'clean/save/<int:dataset_id>/',
        views.dataset_clean_save_view,
        name='dataset_clean_save'
    ),

    # Download Cleaned Dataset
    path(
        'cleaned/download/<int:cleaned_dataset_id>/',
        views.download_cleaned_dataset_view,
        name='download_cleaned_dataset'
    ),

]