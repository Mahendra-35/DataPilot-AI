from django.contrib import admin
from .models import Dataset, CleanedDataset


@admin.register(Dataset)
class DatasetAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'name',
        'business',
        'uploaded_by',
        'file_type',
        'status',
        'row_count',
        'column_count',
        'uploaded_at',
    )

    list_filter = (
        'file_type',
        'status',
        'uploaded_at',
    )

    search_fields = (
        'name',
        'business__name',
        'uploaded_by__email',
    )

    readonly_fields = ('uploaded_at',)

    ordering = ('-uploaded_at',)


@admin.register(CleanedDataset)
class CleanedDatasetAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'name',
        'original_dataset',
        'row_count',
        'column_count',
        'created_at',
    )

    search_fields = (
        'name',
        'original_dataset__name',
    )

    readonly_fields = ('created_at',)

    ordering = ('-created_at',)