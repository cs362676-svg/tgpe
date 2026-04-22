from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from tgpe_channels.views import export_selected_posts

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/channels/', include('tgpe_channels.urls')),
    path('export-posts-csv/', export_selected_posts, name='export_posts_csv'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
