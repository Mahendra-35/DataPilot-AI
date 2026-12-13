from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from apps.accounts import views

urlpatterns = [
    path('admin/', admin.site.urls),

    # Homepage
    path('', views.business_dashboard_view, name='home'),

    # Accounts
    path('accounts/', include('apps.accounts.urls')),

    # Datasets
    path('datasets/', include('apps.datasets.urls')),

    # Analytics
    path('analytics/', include('apps.analytics.urls')),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )