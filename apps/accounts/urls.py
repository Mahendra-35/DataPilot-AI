
from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('dashboard/', views.business_dashboard_view, name='business_dashboard'),
    path('logout/', views.logout_view, name='logout'),
]
