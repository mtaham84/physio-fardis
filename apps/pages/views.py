"""
Homepage, about, and contact views. Kept as simple function-based views —
none of them have enough independent logic to justify a class-based view.
"""
from django.shortcuts import render

from apps.core.models import PageSEO
from apps.pages.models import ClinicHistory, GalleryImage, HeroContent, VideoMedia
from apps.services.models import Service


def _page_seo(request):
    """
    SEO AUDIT FIX: PageSEO has existed since Phase 1 with full admin
    support (path, meta_title, meta_description, og_image, canonical_url,
    noindex) specifically for pages like these that have no content model
    of their own — but nothing ever queried it. Every view below passed
    seo_object=None unconditionally, so Home/About/Contact all silently
    rendered the EXACT SAME <title> and meta description (both falling
    through to SiteSettings.default_meta_title/description). Identical
    title tags across a site's core pages is a real, well-documented
    on-page SEO problem — Google treats it as a duplicate-content signal
    and it directly hurts distinct-page ranking and search-result CTR.
    """
    return PageSEO.objects.filter(path=request.path).first()


def home(request):
    services = (
        Service.objects.filter(parent__isnull=True, is_active=True)
        .order_by("order")
        .prefetch_related("sub_services")
    )
    context = {
        "hero": HeroContent.objects.first(),
        "services": services,
        "clinic_history": ClinicHistory.objects.prefetch_related("milestones").first(),
        "videos": VideoMedia.objects.filter(is_active=True).order_by("order"),
        "gallery_images": GalleryImage.objects.filter(is_active=True).select_related("image"),
        # A PageSEO row for "/" is optional — if none exists, this is None
        # and {% seo_meta %} falls through to SiteSettings defaults
        # exactly as before (unchanged, safe default).
        "seo_object": _page_seo(request),
    }
    return render(request, "pages/home.html", context)


def about(request):
    context = {
        "clinic_history": ClinicHistory.objects.prefetch_related("milestones").first(),
        "seo_object": _page_seo(request),
        "breadcrumb_trail": [("خانه", "/"), ("درباره ما", None)],
    }
    return render(request, "pages/about.html", context)


def contact(request):
    context = {
        "seo_object": _page_seo(request),
        "breadcrumb_trail": [("خانه", "/"), ("تماس با ما", None)],
    }
    return render(request, "pages/contact.html", context)
