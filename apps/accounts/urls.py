from django.urls import path
from . import views

urlpatterns = [
    # Registration
    path(
        'register/',
        views.register_view,
        name='register'
    ),

    # Login
    path(
        'login/',
        views.login_view,
        name='login'
    ),

    # Business Dashboard
    path(
        'dashboard/',
        views.business_dashboard_view,
        name='business_dashboard'
    ),

    # Business Profile
    path(
        'profile/',
        views.business_profile_view,
        name='business_profile'
    ),

    # Logout
    path(
        'logout/',
        views.logout_view,
        name='logout'
    ),
]