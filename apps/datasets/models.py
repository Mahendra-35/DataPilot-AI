from django.db import models
from django.conf import settings

from apps.businesses.models import Business


class Dataset(models.Model):

    FILE_TYPE_CHOICES = [
        ('csv', 'CSV'),
        ('xlsx', 'Excel'),
    ]

    STATUS_CHOICES = [
        ('uploaded', 'Uploaded'),
        ('processing', 'Processing'),
        ('ready', 'Ready'),
        ('failed', 'Failed'),
    ]

    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name='datasets'
    )

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='uploaded_datasets'
    )

    name = models.CharField(max_length=255)

    file = models.FileField(
        upload_to='datasets/%Y/%m/'
    )

    file_type = models.CharField(
        max_length=10,
        choices=FILE_TYPE_CHOICES
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='uploaded'
    )

    # Stores manually selected business column mappings
    column_mapping = models.JSONField(
        default=dict,
        blank=True
    )

    row_count = models.PositiveIntegerField(default=0)

    column_count = models.PositiveIntegerField(default=0)

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class CleanedDataset(models.Model):

    original_dataset = models.ForeignKey(
        Dataset,
        on_delete=models.CASCADE,
        related_name='cleaned_versions'
    )

    name = models.CharField(max_length=255)

    file = models.FileField(
        upload_to='cleaned_datasets/%Y/%m/'
    )

    row_count = models.PositiveIntegerField(default=0)

    column_count = models.PositiveIntegerField(default=0)

    cleaning_actions = models.JSONField(default=list)

    cleaning_history = models.JSONField(default=list)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name