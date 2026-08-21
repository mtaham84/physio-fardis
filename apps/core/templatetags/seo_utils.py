"""
Centralized SEO fallback-chain logic (Phase 0 §4). Written once here and
reused by template tags and admin "completeness" indicators, rather than
re-implemented per view.

Fallback order:
  meta_title       -> own meta_title -> auto "{title} in {city} | {ClinicName}" -> SiteSettings.default_meta_title
  meta_description -> own meta_description -> auto-truncated from short_description/intro -> SiteSettings.default_meta_description
  og_image         -> own og_image -> own card_image/hero_image -> SiteSettings.default_og_image -> static logo
  canonical_url     -> own canonical_url -> auto absolute URL of current path (query stripped)
"""
from django.utils.text import Truncator


def resolve_meta_title(obj, site_settings, city=""):
    if getattr(obj, "meta_title", ""):
        return obj.meta_title
    title = getattr(obj, "title", None) or getattr(obj, "clinic_name", "")
    clinic_name = getattr(site_settings, "clinic_name", "")
    if title and clinic_name:
        # SEO AUDIT FIX: this was f"{title} in {city} | {clinic_name}" —
        # "in" is English, leaking into an otherwise all-Persian title on
        # a Persian-only site (e.g. "الکتروتراپی in فردیس | ..."). Google
        # shows this exact string in search results; a broken bilingual
        # title looks unprofessional and hurts click-through even when it
        # doesn't directly hurt ranking.
        auto = f"{title} در {city} | {clinic_name}" if city else f"{title} | {clinic_name}"
        return Truncator(auto).chars(70)
    return getattr(site_settings, "default_meta_title", "") or ""


def resolve_meta_description(obj, site_settings):
    if getattr(obj, "meta_description", ""):
        return obj.meta_description
    source_text = getattr(obj, "short_description", "") or getattr(obj, "intro", "") or getattr(obj, "excerpt", "")
    if source_text:
        return Truncator(source_text).chars(155)
    return getattr(site_settings, "default_meta_description", "") or ""


def resolve_og_image(obj, site_settings):
    if getattr(obj, "og_image", None):
        return obj.og_image
    for field_name in ("card_image", "hero_image", "cover_image"):
        candidate = getattr(obj, field_name, None)
        if candidate:
            return candidate
    return getattr(site_settings, "default_og_image", None)


def resolve_canonical_url(obj, request):
    explicit = getattr(obj, "canonical_url", "")
    if explicit:
        return explicit
    return request.build_absolute_uri(request.path)


def seo_completeness(obj):
    """
    Returns 'complete' | 'fallback' | 'missing' for the admin changelist
    badge (Phase 0 §4/§19). Does NOT block saving — visibility, not
    enforcement, is the goal.
    """
    has_title = bool(getattr(obj, "meta_title", ""))
    has_description = bool(getattr(obj, "meta_description", ""))
    if has_title and has_description:
        return "complete"
    if has_title or has_description:
        return "fallback"
    return "missing"
