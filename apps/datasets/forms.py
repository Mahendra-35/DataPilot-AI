from pathlib import Path

import pandas as pd

from django import forms

from .models import Dataset


# ==========================================
# FILE VALIDATION SETTINGS
# ==========================================

MAX_FILE_SIZE = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    '.csv',
    '.xlsx',
}


# ==========================================
# 1. DATASET UPLOAD FORM
# ==========================================

class DatasetUploadForm(forms.ModelForm):

    class Meta:

        model = Dataset

        fields = [
            'name',
            'file',
        ]

        widgets = {

            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter dataset name',
                'maxlength': '255',
            }),

            'file': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': '.csv,.xlsx',
            }),

        }

    def clean_name(self):

        name = self.cleaned_data.get('name')

        if not name or not name.strip():

            raise forms.ValidationError(
                'Dataset name is required.'
            )

        return name.strip()

    def clean_file(self):

        uploaded_file = self.cleaned_data.get('file')

        if not uploaded_file:
            return uploaded_file

        # File extension validation
        extension = Path(
            uploaded_file.name
        ).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:

            raise forms.ValidationError(
                'Only CSV and Excel (.xlsx) files are allowed.'
            )

        # File size validation
        if uploaded_file.size == 0:

            raise forms.ValidationError(
                'Uploaded file is empty.'
            )

        if uploaded_file.size > MAX_FILE_SIZE:

            raise forms.ValidationError(
                'File size must not exceed 10 MB.'
            )

        # Actual file readability validation
        try:

            uploaded_file.seek(0)

            if extension == '.csv':

                try:

                    df = pd.read_csv(
                        uploaded_file,
                        nrows=5,
                        encoding='utf-8-sig'
                    )

                except UnicodeDecodeError:

                    uploaded_file.seek(0)

                    df = pd.read_csv(
                        uploaded_file,
                        nrows=5,
                        encoding='cp1252'
                    )

            else:

                df = pd.read_excel(
                    uploaded_file,
                    nrows=5,
                    engine='openpyxl'
                )

            if len(df.columns) == 0:

                raise forms.ValidationError(
                    'The uploaded file does not contain valid columns.'
                )

            if df.empty:

                raise forms.ValidationError(
                    'The uploaded dataset does not contain any records.'
                )

        except forms.ValidationError:

            raise

        except Exception:

            raise forms.ValidationError(
                'Unable to read this file. Please upload a valid CSV or XLSX dataset.'
            )

        finally:

            uploaded_file.seek(0)

        return uploaded_file


# ==========================================
# 2. DATASET COLUMN MAPPING FORM
# ==========================================

class DatasetColumnMappingForm(forms.Form):

    date = forms.ChoiceField(
        required=False,
        label='Date Column',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    revenue = forms.ChoiceField(
        required=True,
        label='Revenue Column',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    quantity = forms.ChoiceField(
        required=False,
        label='Quantity Column',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    customer_id = forms.ChoiceField(
        required=False,
        label='Customer ID Column',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    customer_name = forms.ChoiceField(
        required=False,
        label='Customer Name Column',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    product_id = forms.ChoiceField(
        required=False,
        label='Product ID Column',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    product_name = forms.ChoiceField(
        required=False,
        label='Product Name Column',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    category = forms.ChoiceField(
        required=False,
        label='Category Column',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    order_id = forms.ChoiceField(
        required=False,
        label='Order ID Column',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    def __init__(self, *args, columns=None, **kwargs):

        super().__init__(*args, **kwargs)

        choices = [
            ('', '--- Select Column ---')
        ]

        if columns:

            choices.extend([
                (str(column), str(column))
                for column in columns
            ])

        for field_name in self.fields:

            self.fields[field_name].choices = choices