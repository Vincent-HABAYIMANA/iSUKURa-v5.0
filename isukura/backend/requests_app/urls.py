from django.urls import path
from . import views

urlpatterns = [
    path('', views.WasteRequestListView.as_view()),
    path('<int:pk>/', views.WasteRequestDetailView.as_view()),
    path('auto-assign/', views.AutoAssignView.as_view()),
    path('bulk-assign/', views.BulkAssignView.as_view()),
]
