from django.urls import path
from . import page_views

urlpatterns = [
    path('login/', page_views.login_page),
    path('customer/dashboard/', page_views.customer_dashboard),
    path('collector/dashboard/', page_views.collector_dashboard),
    path('admin/dashboard/', page_views.admin_dashboard),
]
