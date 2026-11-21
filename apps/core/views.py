"""
robots_txt: served dynamically rather than a static file so the sitemap
URL is always correct (built from the request) instead of a hardcoded
domain that could silently drift from the real one after a domain change.

handler404: a normal, on-brand 404 page — the default Django debug=False
404 is blank/generic, which is a bad experience on a page a real visitor
might actually land on (a stale bookmark, a typo, an old indexed URL that
should have gone through Redirect instead — see apps/core/middleware.py).

healthz: Phase 6 addition. A dependency-free liveness/readiness probe for
Gunicorn's upstream health check (Nginx), a container orchestrator, or
uptime monitoring — deliberately checks the one thing actually worth
checking (can we reach the database?) rather than just "is the process
alive," which Gunicorn already knows without this endpoint. Never touches
templates/static, so a broken template can't falsely fail a health check.
"""
from django.conf import settings
from django.db import connection
from django.db.utils import OperationalError
from django.http import FileResponse, HttpResponse, JsonResponse
from django.shortcuts import render
from django.contrib.staticfiles import finders
from django.urls import reverse


def robots_txt(request):
    sitemap_url = request.build_absolute_uri(reverse("sitemap"))
    # Disallow: is a crawling hint, not a security boundary — the real
    # protection is django-axes + a strong password, not this line. But
    # it should still point at the REAL admin path: hardcoding "/admin/"
    # here would silently stop matching the moment ADMIN_URL_PATH is
    # customized in production.py, which is the whole point of that
    # setting existing.
    admin_path = getattr(settings, "ADMIN_URL_PATH", "admin/").strip("/")
    lines = [
        "User-agent: *",
        "Allow: /",
        f"Disallow: /{admin_path}/",
        "",
        f"Sitemap: {sitemap_url}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


def favicon(request):
    """Serve a stable favicon URL, preferring the admin-managed branding."""
    from .models import SiteSettings

    if request.path.endswith(".ico"):
        ico_path = finders.find("img/favicon.ico")
        if ico_path:
            response = FileResponse(open(ico_path, "rb"), content_type="image/x-icon")
            response["Cache-Control"] = "public, max-age=86400"
            return response

    site_settings = SiteSettings.objects.first()
    image = None
    if site_settings:
        # Prefer the dedicated favicon field. It should contain a square
        # version of the clinic logo; fall back to the header logo only when
        # no dedicated favicon has been uploaded.
        image = site_settings.favicon or site_settings.logo

    # A database upload is optional. Keep /favicon.ico valid on a fresh
    # install too, so browsers and Googlebot never receive a 404 just because
    # branding has not been entered in the admin yet.
    if not image:
        fallback = finders.find("img/favicon.png")
        if not fallback:
            return HttpResponse(status=404)
        response = FileResponse(open(fallback, "rb"), content_type="image/png")
        response["Cache-Control"] = "public, max-age=86400"
        return response

    try:
        file_handle = image.open("rb")
    except OSError:
        fallback = finders.find("img/favicon.png")
        if not fallback:
            return HttpResponse(status=404)
        response = FileResponse(open(fallback, "rb"), content_type="image/png")
        response["Cache-Control"] = "public, max-age=86400"
        return response

    content_type = "image/png"
    name = image.name.lower()
    if name.endswith(".ico"):
        content_type = "image/x-icon"
    elif name.endswith((".jpg", ".jpeg")):
        content_type = "image/jpeg"
    elif name.endswith(".webp"):
        content_type = "image/webp"
    elif name.endswith(".gif"):
        content_type = "image/gif"

    response = FileResponse(file_handle, content_type=content_type)
    response["Cache-Control"] = "public, max-age=86400"
    return response


def handler404(request, exception=None):
    return render(request, "404.html", status=404)


def healthz(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except OperationalError:
        return JsonResponse({"status": "error", "database": "unreachable"}, status=503)
    return JsonResponse({"status": "ok"})
