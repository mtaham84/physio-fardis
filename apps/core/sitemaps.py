"""
Two sitemap sections, kept separate on purpose:
- StaticViewSitemap: the homepage (and any future static page — about,
  contact — gets added here as a name, not a new class).
- ServiceSitemap: every Service with has_own_page=True. Sub-services
  that render inline (Phase 0 §2b) are correctly excluded — they have no
  URL of their own, so they must never appear in the sitemap.
"""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.services.models import Service


class StaticViewSitemap(Sitemap):
    priority = 1.0
    changefreq = "monthly"

    def items(self):
        return ["pages:home", "pages:about", "pages:contact"]

    def location(self, item):
        return reverse(item)


class ServiceSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.8

    def items(self):
        # has_own_page is a Python property, not a queryable field, so we
        # filter at the ORM level for what we CAN express (active,
        # top-level OR explicitly promoted) and let has_own_page do the
        # final, correct filtering — small dataset, no performance concern.
        candidates = Service.objects.filter(is_active=True)
        return [s for s in candidates if s.has_own_page]

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return obj.get_absolute_url()
