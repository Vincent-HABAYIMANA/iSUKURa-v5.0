from django.urls import path
from . import views

urlpatterns = [
    path('', views.AlertListView.as_view()),
    path('read/', views.AlertMarkReadView.as_view()),
    path('<int:pk>/read/', views.AlertMarkReadView.as_view()),
]
