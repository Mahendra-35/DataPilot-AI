from django.contrib.auth import logout, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model
from django.db import transaction

from apps.businesses.models import Business
from .forms import UserRegistrationForm


User = get_user_model()


def register_view(request):

    if request.method == 'POST':

        form = UserRegistrationForm(request.POST)

        if form.is_valid():

            try:
                with transaction.atomic():

                    user = form.save(commit=False)

                    user.is_active = True

                    user.save()

                    Business.objects.create(
                        owner=user,
                        name=form.cleaned_data['business_name'],
                        industry=form.cleaned_data['industry'],
                        contact_person=form.cleaned_data['contact_person'],
                        phone_number=form.cleaned_data['phone_number'],
                        business_email=form.cleaned_data['business_email'],
                        address=form.cleaned_data['address'],
                        status='pending'
                    )

                login(request, user)

                return redirect('business_dashboard')

            except Exception as e:

                print("REGISTRATION ERROR:", str(e))

                form.add_error(
                    None,
                    "Registration failed. Please try again."
                )

        else:
            print("FORM ERRORS:", form.errors)

    else:
        form = UserRegistrationForm()

    return render(
        request,
        'authentication/register.html',
        {'form': form}
    )


def login_view(request):

    if request.method == 'POST':

        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():

            user = form.get_user()

            login(request, user)

            return redirect('business_dashboard')

    else:

        form = AuthenticationForm()

    return render(
        request,
        'authentication/login.html',
        {'form': form}
    )


@login_required(login_url='login')
def business_dashboard_view(request):

    business = Business.objects.filter(
        owner=request.user
    ).first()

    return render(
        request,
        'dashboard/business_dashboard.html',
        {
            'business': business
        }
    )


@login_required(login_url='login')
def logout_view(request):

    logout(request)

    return redirect('login')