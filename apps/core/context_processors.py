"""
Injects global, site-wide data into every template's context — this is
what templates/includes/header.html, footer.html, and base.html rely on
for site_settings, nav_items, social_links, working_hours, and
integration_settings, per the data-flow description in apps/README.md.

Kept as simple queries with .first()/filtering — no caching yet. If
SiteSettings/IntegrationSettings lookups show up in profiling later,
this is the one place to add caching (e.g. cache.get_or_set), not
per-view.
"""
from urllib.parse import parse_qs, urlparse

from .models import BookingPlatformLink, IntegrationSettings, NavigationItem, SiteSettings, SocialLink


def _direct_map_url(url):
    """Convert Balad/Neshan embed URLs into direct shareable place links."""
    if not url:
        return ""
    parsed = urlparse(url)
    if "balad.ir" in parsed.netloc and parsed.path.rstrip("/") == "/embed":
        place_id = parse_qs(parsed.query).get("p", [""])[0]
        if place_id:
            return f"https://balad.ir/p/{place_id}"
    if "neshan.org" in parsed.netloc and "/maps/iframe/places/" in parsed.path:
        clean_url = url.split("#", 1)[0]
        return clean_url.replace("/maps/iframe/places/", "/maps/places/", 1)
    return url


def global_context(request):
    site_settings = SiteSettings.objects.first()
    balad_url = _direct_map_url(site_settings.google_maps_embed_url) if site_settings else ""
    neshan_url = _direct_map_url(site_settings.neshan_map_embed_url) if site_settings else ""
    return {
        "site_settings": site_settings,
        "balad_map_url": balad_url,
        "neshan_map_url": neshan_url,
        "nav_items": NavigationItem.objects.filter(is_active=True).order_by("order"),
        "social_links": SocialLink.objects.filter(is_active=True).order_by("order"),
        "booking_links": BookingPlatformLink.objects.filter(is_active=True).order_by("order"),
        "working_hours": site_settings.working_hours.all().order_by("day") if site_settings else [],
        "integration_settings": IntegrationSettings.objects.first(),
    }
