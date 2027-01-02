from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('auth_app.urls', namespace='auth_app')),
    path('dg/', include('directeur_app.urls', namespace='directeur_app')),
    path('clients/', include('client_app.urls', namespace='client_app')),
]


if settings.DEBUG:
    from django.contrib.staticfiles.urls import staticfiles_urlpatterns
    # Support rechargement à chaud navigateur
    urlpatterns += [path("__reload__/", include("django_browser_reload.urls"))]
    # Fichiers médias et statiques en local
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += staticfiles_urlpatterns()
    