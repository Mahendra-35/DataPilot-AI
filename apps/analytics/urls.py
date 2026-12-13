from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [

    # Main Dataset Analytics Dashboard
    path(
        'dataset/<int:dataset_id>/',
        views.dataset_analytics_view,
        name='dataset_analytics'
    ),

    # Interactive Drill-Down Analytics
    path(
        'dataset/<int:dataset_id>/drill-down/',
        views.dataset_drilldown_view,
        name='dataset_drilldown'
    ),

]