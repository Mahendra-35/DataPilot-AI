from django import forms
from .models import Business


class BusinessRegistrationForm(forms.ModelForm):

    class Meta:
        model = Business

        fields = [
            'name',
            'industry',
            'contact_person',
            'phone_number',
            'business_email',
            'address',
        ]

        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter business name'
            }),

            'industry': forms.Select(attrs={
                'class': 'form-control'
            }),

            'contact_person': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter contact person name'
            }),

            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter phone number'
            }),

            'business_email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter business email'
            }),

            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter business address',
                'rows': 3
            }),
        }
class BusinessProfileForm(BusinessRegistrationForm):
    pass