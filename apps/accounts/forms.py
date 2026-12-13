from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.password_validation import validate_password

from .models import User
from apps.businesses.models import Business


class UserRegistrationForm(UserCreationForm):

    # User Details

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'placeholder': 'Enter your email address',
            'class': 'form-control'
        })
    )

    # Business Details

    business_name = forms.CharField(
        max_length=200,
        label='Business Name',
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter business name',
            'class': 'form-control'
        })
    )

    industry = forms.ChoiceField(
        choices=Business.INDUSTRY_CHOICES,
        label='Industry',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    contact_person = forms.CharField(
        max_length=150,
        label='Contact Person',
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter contact person name',
            'class': 'form-control'
        })
    )

    phone_number = forms.CharField(
        max_length=20,
        label='Phone Number',
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter phone number',
            'class': 'form-control'
        })
    )

    business_email = forms.EmailField(
        label='Business Email',
        widget=forms.EmailInput(attrs={
            'placeholder': 'Enter business email',
            'class': 'form-control'
        })
    )

    address = forms.CharField(
        label='Business Address',
        widget=forms.Textarea(attrs={
            'placeholder': 'Enter business address',
            'class': 'form-control',
            'rows': 3
        })
    )

    class Meta:

        model = User

        fields = [
            'username',
            'email',
            'password1',
            'password2',
        ]

        widgets = {
            'username': forms.TextInput(attrs={
                'placeholder': 'Choose a username',
                'class': 'form-control'
            }),
        }

    # Email Validation

    def clean_email(self):

        email = self.cleaned_data['email'].strip().lower()

        if User.objects.filter(email=email).exists():

            raise forms.ValidationError(
                "This email is already registered."
            )

        return email

    # Business Email Validation

    def clean_business_email(self):

        email = self.cleaned_data['business_email'].strip().lower()

        return email

    # Password Validation

    def clean_password1(self):

        password = self.cleaned_data.get('password1')

        if password:

            validate_password(
                password,
                self.instance
            )

        return password