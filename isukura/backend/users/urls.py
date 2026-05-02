from django.urls import path
from . import views

urlpatterns = [
    path('request-otp/', views.RequestOTPView.as_view()),
    path('verify-otp/', views.VerifyOTPView.as_view()),
    path('logout/', views.LogoutView.as_view()),
    path('me/', views.CurrentUserView.as_view()),
    path('users/', views.UserListView.as_view()),
    path('users/<int:pk>/', views.UserDetailView.as_view()),
    path('users/<int:pk>/remove/', views.UserHardDeleteView.as_view()),
    path('location/update/', views.CollectorLocationUpdateView.as_view()),
    path('map/<int:pickup_id>/', views.MapDataView.as_view()),
]
