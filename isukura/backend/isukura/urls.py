from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect

def home(request):
    return redirect('/login/')

urlpatterns = [
    path('', home),
    path('django-admin/', admin.site.urls),
    path('api/auth/', include('users.urls')),
    path('api/requests/', include('requests_app.urls')),
    path('api/pickups/', include('pickup_app.urls')),
    path('api/alerts/', include('alert_app.urls')),
    path('', include('users.page_urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) \
  + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
