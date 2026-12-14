import logging

from django.contrib.auth import logout, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Sum

from apps.businesses.models import Business
from apps.businesses.forms import BusinessProfileForm

from apps.datasets.models import Dataset, CleanedDataset

from apps.analytics.views import (
    read_dataset,
    get_dataset_mapping,
)

from apps.analytics.services import (
    generate_sales_analytics,
    generate_customer_analytics,
    generate_product_analytics,
    generate_category_analytics,
)

from .forms import UserRegistrationForm


User = get_user_model()

logger = logging.getLogger(__name__)


# ==========================================
# BUSINESS DEBUG HELPER
# ==========================================

def debug_business(user, view_name):

    print("\n========== DATAPILOT AI DEBUG ==========")
    print("Current View:", view_name)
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

    print("========================================\n")

    return business


# ==========================================
# REGISTRATION
# ==========================================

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

            except Exception:

                logger.exception("Registration failed.")

                form.add_error(
                    None,
                    "Registration failed. Please try again."
                )

    else:

        form = UserRegistrationForm()

    return render(
        request,
        'authentication/register.html',
        {'form': form}
    )


# ==========================================
# LOGIN
# ==========================================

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


# ==========================================
# BUSINESS DASHBOARD
# ==========================================

@login_required(login_url='login')
def business_dashboard_view(request):

    business = debug_business(
        request.user,
        'Business Dashboard'
    )

    context = {

        'business': business,

        'total_datasets': 0,
        'total_records': 0,
        'analytics_reports': 0,
        'ai_insights': 0,

        'total_revenue': 0,
        'total_orders': 0,
        'total_quantity': 0,
        'average_order_value': 0,

        'total_customers': 0,
        'repeat_customers': 0,
        'loyal_customers': 0,
        'one_time_customers': 0,

        'monthly_sales': [],
        'top_products': [],
        'category_revenue': [],

        'recent_datasets': [],

        'csv_count': 0,
        'excel_count': 0,
        'cleaned_versions': 0,

        'analytics_available': False,

    }

    if not business:

        return render(
            request,
            'dashboard/business_dashboard.html',
            context
        )

    # ======================================
    # 1. DATASET STATISTICS
    # ======================================

    datasets = Dataset.objects.filter(
        business=business
    )

    context['total_datasets'] = datasets.count()

    context['total_records'] = (
        datasets.aggregate(
            total=Sum('row_count')
        )['total'] or 0
    )

    context['csv_count'] = datasets.filter(
        file_type='csv'
    ).count()

    context['excel_count'] = datasets.filter(
        file_type='xlsx'
    ).count()

    context['cleaned_versions'] = (
        CleanedDataset.objects.filter(
            original_dataset__business=business
        ).count()
    )

    ready_datasets = datasets.filter(
        status='ready'
    ).order_by('-uploaded_at')

    context['analytics_reports'] = ready_datasets.count()

    context['recent_datasets'] = datasets.order_by(
        '-uploaded_at'
    )[:5]

    # ======================================
    # 2. ANALYTICS SOURCE
    # ======================================

    latest_dataset = ready_datasets.first()

    if not latest_dataset:

        return render(
            request,
            'dashboard/business_dashboard.html',
            context
        )

    try:

        df = read_dataset(latest_dataset)

        if df is None or df.empty:

            return render(
                request,
                'dashboard/business_dashboard.html',
                context
            )

        mapping = get_dataset_mapping(
            df,
            latest_dataset
        )

        # ==================================
        # 3. SALES ANALYTICS
        # ==================================

        sales = generate_sales_analytics(
            df,
            mapping
        )

        context['total_revenue'] = sales.get(
            'total_revenue', 0
        )

        context['total_orders'] = sales.get(
            'total_orders', 0
        )

        context['total_quantity'] = sales.get(
            'total_quantity', 0
        ) or 0

        context['average_order_value'] = sales.get(
            'average_order_value', 0
        )

        context['monthly_sales'] = sales.get(
            'monthly_sales', []
        )

        # ==================================
        # 4. CUSTOMER ANALYTICS
        # ==================================

        customers = generate_customer_analytics(
            df,
            mapping
        )

        context['total_customers'] = customers.get(
            'total_customers', 0
        )

        context['repeat_customers'] = customers.get(
            'repeat_customers', 0
        )

        context['one_time_customers'] = customers.get(
            'one_time_customers', 0
        )

        context['loyal_customers'] = sum(
            item.get('count', 0)
            for item in customers.get('customer_segments', [])
            if item.get('segment') == 'Loyal'
        )

        # ==================================
        # 5. PRODUCT ANALYTICS
        # ==================================

        products = generate_product_analytics(
            df,
            mapping
        )

        context['top_products'] = products.get(
            'top_products', []
        )

        # ==================================
        # 6. CATEGORY ANALYTICS
        # ==================================

        categories = generate_category_analytics(
            df,
            mapping
        )

        context['category_revenue'] = categories.get(
            'category_revenue', []
        )

        context['analytics_available'] = True

    except Exception:

        logger.exception(
            "Dashboard analytics failed for dataset %s",
            latest_dataset.id
        )

    return render(
        request,
        'dashboard/business_dashboard.html',
        context
    )


# ==========================================
# BUSINESS PROFILE
# ==========================================

@login_required(login_url='login')
def business_profile_view(request):

    business = debug_business(
        request.user,
        'Business Profile'
    )

    if not business:

        return redirect('business_dashboard')

    if request.method == 'POST':

        form = BusinessProfileForm(
            request.POST,
            instance=business
        )

        if form.is_valid():

            form.save()

            logger.info(
                "Business profile updated for business %s",
                business.id
            )

            return render(
                request,
                'dashboard/business_profile.html',
                {
                    'form': BusinessProfileForm(
                        instance=business
                    ),
                    'business': business,
                    'success': True,
                }
            )

    else:

        form = BusinessProfileForm(
            instance=business
        )

    context = {
        'form': form,
        'business': business,
        'success': False,
    }

    return render(
        request,
        'dashboard/business_profile.html',
        context
    )


# ==========================================
# LOGOUT
# ==========================================

@login_required(login_url='login')
def logout_view(request):

    logout(request)

    return redirect('login')