from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

from filestore.views import serve_stored_file

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('', include('moderation.urls')),
    path('', include('craft1.urls')),
]

if settings.MEDIA_STORAGE == 'database':
    urlpatterns += [
        path(f"{settings.MEDIA_URL.lstrip('/')}<path:name>", serve_stored_file, name='stored_file'),
    ]
else:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
