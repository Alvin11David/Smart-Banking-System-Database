# project/urls.py
from django.contrib import admin
from django.urls import path, re_path, include
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),

    # === ALL API ENDPOINTS UNDER /api/ ===
    path('api/', include('api.urls')),  # ← Your api/urls.py

    # === SERVE REACT APP FOR EVERYTHING ELSE ===
    re_path(r'^.*$', TemplateView.as_view(template_name='index.html')),
]

# Serve static/media files in development
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)