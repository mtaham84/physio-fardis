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
from .models import BookingPlatformLink, IntegrationSettings, NavigationItem, SiteSettings, SocialLink


def global_context(request):
    site_settings = SiteSettings.objects.first()
    return {
        "site_settings": site_settings,
        "nav_items": NavigationItem.objects.filter(is_active=True).order_by("order"),
        "social_links": SocialLink.objects.filter(is_active=True).order_by("order"),
        "booking_links": BookingPlatformLink.objects.filter(is_active=True).order_by("order"),
        "working_hours": site_settings.working_hours.all().order_by("day") if site_settings else [],
        "integration_settings": IntegrationSettings.objects.first(),
    }
