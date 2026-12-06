from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

from config.views import api_docs, openapi_schema
from filestore.views import serve_stored_file

admin.site.site_header = "Indigenous Crafts Showcase Administration"
admin.site.site_title = "Indigenous Crafts Showcase Admin"
admin.site.index_title = "Crafts, moderation and users"
admin.site.index_template = "admin/craft_index.html"

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/docs/', api_docs, name='api_docs'),
    path('api/openapi.yaml', openapi_schema, name='openapi_schema'),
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
