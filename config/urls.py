from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap as django_sitemap
from django.urls import include, path

from apps.core.sitemaps import StaticViewSitemap
from apps.core.views import favicon, healthz, robots_txt

admin_path = getattr(settings, "ADMIN_URL_PATH", "admin/")

sitemaps = {
    "static": StaticViewSitemap,
}


def sitemap_view(request):
    response = django_sitemap(request, sitemaps=sitemaps)
    response.headers.pop("X-Robots-Tag", None)
    return response
urlpatterns = [
    path(admin_path, admin.site.urls),
    path("sitemap.xml", sitemap_view, name="sitemap"),
    path("robots.txt", robots_txt, name="robots_txt"),
    path("favicon.ico", favicon, name="favicon"),
    path("favicon.png", favicon, name="favicon_png"),
    # Not under /admin/ and not behind the redirect middleware — Nginx
    # (deploy/nginx.conf) and any external uptime monitor hit this path
    # directly, so it needs to stay stable and unauthenticated.
    path("healthz/", healthz, name="healthz"),
    # Deliberately no /services/ routes — every service's full detail
    # lives only in the homepage's inline expand panel (see
    # includes/service_detail.html). Removed per request; there is no
    # dedicated services page.
    path("", include("apps.pages.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

# Custom 404 — see apps/core/views.handler404 (an on-brand page instead of
# Django's blank default). Only takes effect when DEBUG=False.
handler404 = "apps.core.views.handler404"
