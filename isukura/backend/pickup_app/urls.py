from django.urls import path
from . import views

urlpatterns = [
    path('', views.PickupListView.as_view()),
    path('<int:pk>/', views.PickupDetailView.as_view()),
]
