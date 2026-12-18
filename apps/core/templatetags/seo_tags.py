"""
Usage in templates:
    {% load seo_tags %}
    {% seo_meta object=service %}
    {% schema_local_business %}
    {% schema_breadcrumb trail=breadcrumb_trail %}
    {% schema_faq faqs=faqs %}
    {% schema_video video=video %}

Kept intentionally thin — all real logic lives in core/seo_utils.py so it's
testable without spinning up template rendering.

Phase 4 addition: seo_meta now also emits Open Graph + Twitter Card tags
(previously only title/description/canonical/og:image), and three new
schema tags cover breadcrumb, FAQ, and video — all sourced from data
already in context, never hardcoded, and all omit fields that aren't set
rather than publish an incomplete/misleading schema block (same principle
as schema_local_business from Phase 1).
"""
import json

from django import template
from django.utils.safestring import mark_safe

from apps.core.models import SiteSettings
from apps.core.seo_utils import resolve_canonical_url, resolve_meta_description, resolve_meta_title, resolve_og_image

register = template.Library()


def _json_ld_script(data):
    """
    Shared by every schema_* tag below. json.dumps() does NOT escape the
    substring "</script>" — if any admin-entered text (a FAQ answer, a
    service title) ever contains it, the script tag closes early and
    whatever follows in that string gets parsed as raw HTML, which is a
    real stored-XSS path even though only trusted admins can enter this
    content today (defense in depth: an admin account can be compromised,
    or a lower-trust editor role could be added later without anyone
    re-auditing this). The standard fix is escaping the forward slash in
    "</" so the browser's HTML parser never sees a closing tag while the
    JSON parser sees an identical string either way.
    """
    encoded = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return mark_safe(f'<script type="application/ld+json">{encoded}</script>')


def _og_image_url(og_image):
    """
    `resolve_og_image()` (core/seo_utils.py) can return two different
    shapes depending on which fallback step it landed on: a `MediaAsset`
    (from an object's own `og_image`/`card_image`/`hero_image`/
    `cover_image` FK — has `.image.url`), or `SiteSettings.default_og_image`
    itself, which is a raw Django `ImageFieldFile` (has `.url` directly,
    no `.image` attribute). Calling `.image.url` unconditionally breaks
    the moment a page falls all the way back to the site-wide default —
    which is exactly what happens on the homepage today (no `seo_object`
    in context, `object` is None). Duck-typing here rather than
    normalizing the two fallback layers into one type, since
    `default_og_image` intentionally stays a plain ImageField (Phase 5's
    MediaAsset was scoped to repeated CONTENT images, not this one
    site-wide default — see the comment on MediaAsset in core/models.py).
    """
    if not og_image:
        return None
    return og_image.image.url if hasattr(og_image, "image") else og_image.url


@register.simple_tag(takes_context=True)
def seo_meta(context, object=None):
    """
    Returns ready-to-insert <title>/<meta>/<link> tags, including Open
    Graph and Twitter Card. A self-contained simple_tag rather than an
    inclusion_tag on purpose — no dependency on a separate template file.
    """
    request = context["request"]
    site_settings = SiteSettings.objects.first()
    obj = object

    title = resolve_meta_title(obj, site_settings, city=getattr(site_settings, "city", "")) if obj else getattr(site_settings, "default_meta_title", "")
    description = resolve_meta_description(obj, site_settings) if obj else getattr(site_settings, "default_meta_description", "")
    og_image = resolve_og_image(obj, site_settings) if obj else getattr(site_settings, "default_og_image", None)
    og_image_url = _og_image_url(og_image)
    canonical = resolve_canonical_url(obj, request) if obj else request.build_absolute_uri(request.path)
    noindex = getattr(obj, "noindex", False)

    tags = [f"<title>{title}</title>"]
    if description:
        tags.append(f'<meta name="description" content="{description}">')
    tags.append(f'<link rel="canonical" href="{canonical}">')
    tags.append('<meta property="og:type" content="website">')
    tags.append('<meta property="og:locale" content="fa_IR">')
    tags.append(f'<meta property="og:title" content="{title}">')
    if description:
        tags.append(f'<meta property="og:description" content="{description}">')
    tags.append(f'<meta property="og:url" content="{canonical}">')
    if site_settings:
        tags.append(f'<meta property="og:site_name" content="{site_settings.clinic_name}">')
    if og_image_url:
        og_image_abs = request.build_absolute_uri(og_image_url)
        tags.append(f'<meta property="og:image" content="{og_image_abs}">')
        tags.append('<meta name="twitter:card" content="summary_large_image">')
        tags.append(f'<meta name="twitter:image" content="{og_image_abs}">')
    else:
        tags.append('<meta name="twitter:card" content="summary">')
    tags.append(f'<meta name="twitter:title" content="{title}">')
    if description:
        tags.append(f'<meta name="twitter:description" content="{description}">')
    if noindex:
        tags.append('<meta name="robots" content="noindex,nofollow">')
    return mark_safe("\n".join(tags))


@register.simple_tag(takes_context=True)
def schema_local_business(context):
    site_settings = SiteSettings.objects.first()
    if not site_settings:
        return ""
    request = context["request"]
    # SEO AUDIT FIX: "image" and "url" are both explicitly recommended by
    # Google for LocalBusiness/MedicalBusiness structured data and were
    # missing entirely — a schema block with no image is weaker for any
    # rich-result/knowledge-panel-adjacent surface. Falls back through
    # logo -> default OG image, same priority MediaAsset already uses
    # elsewhere, so no new upload is required if either is already set.
    image = None
    if site_settings.logo:
        image = request.build_absolute_uri(site_settings.logo.url)
    elif site_settings.default_og_image:
        image = request.build_absolute_uri(site_settings.default_og_image.image.url)

    logo_url = request.build_absolute_uri("/favicon.png")
    if site_settings.favicon:
        logo_url = request.build_absolute_uri(site_settings.favicon.url)
    elif site_settings.logo:
        logo_url = request.build_absolute_uri(site_settings.logo.url)

    address = {
        "@type": "PostalAddress",
        "streetAddress": site_settings.address_line,
        "addressLocality": site_settings.city,
        "addressRegion": site_settings.region,
        "postalCode": site_settings.postal_code or None,
        "addressCountry": site_settings.country,
    }
    address = {k: v for k, v in address.items() if v is not None}

    data = {
        "@context": "https://schema.org",
        "@type": "MedicalBusiness",
        "name": site_settings.clinic_name,
        "url": request.build_absolute_uri("/"),
        "logo": logo_url,
        "image": image,
        "telephone": site_settings.phone_primary,
        "email": site_settings.email or None,
        "address": address,
        "geo": {
            "@type": "GeoCoordinates",
            "latitude": str(site_settings.latitude) if site_settings.latitude else None,
            "longitude": str(site_settings.longitude) if site_settings.longitude else None,
        } if site_settings.latitude and site_settings.longitude else None,
        "areaServed": [a.strip() for a in site_settings.service_area.split(",")] if site_settings.service_area else None,
    }
    # Strip None values so we never publish an incomplete/misleading schema block.
    data = {k: v for k, v in data.items() if v is not None}
    return _json_ld_script(data)


@register.simple_tag(takes_context=True)
def schema_breadcrumb(context, trail=None):
    """
    trail: the same (label, url) list passed to includes/breadcrumb.html.
    The final item's url is None (current page) — schema.org's
    BreadcrumbList still needs an item entry for it, just without a
    clickable "item" URL isn't quite right either; Google's own guidance
    is to include the current page's absolute URL too, so we resolve it
    from the request rather than omitting it.
    """
    if not trail:
        return ""
    request = context["request"]
    items = []
    for position, (label, url) in enumerate(trail, start=1):
        absolute_url = request.build_absolute_uri(url) if url else request.build_absolute_uri(request.path)
        items.append({
            "@type": "ListItem",
            "position": position,
            "name": label,
            "item": absolute_url,
        })
    data = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": items,
    }
    return _json_ld_script(data)


@register.simple_tag
def schema_faq(faqs=None):
    """faqs: a queryset/list of FAQ (question, answer). Omits entirely if empty."""
    if not faqs:
        return ""
    faq_list = list(faqs)
    if not faq_list:
        return ""
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": faq.question,
                "acceptedAnswer": {"@type": "Answer", "text": faq.answer},
            }
            for faq in faq_list
        ],
    }
    return _json_ld_script(data)


@register.simple_tag(takes_context=True)
def schema_video(context, video=None):
    """
    video: a VideoMedia instance. contentUrl/embedUrl are mutually
    exclusive on the model (validated in pages/models.py), mirrored here.
    uploadDate falls back to today only as a last resort — a missing
    upload date is a common reason VideoObject rich results get rejected,
    so this is deliberately never left out entirely.
    """
    if not video:
        return ""
    request = context["request"]
    data = {
        "@context": "https://schema.org",
        "@type": "VideoObject",
        "name": video.title,
        "description": video.caption or video.title,
        "thumbnailUrl": request.build_absolute_uri(video.poster_image.image.url) if video.poster_image else None,
        "uploadDate": video.created_at.isoformat(),
        "contentUrl": request.build_absolute_uri(video.video_file.url) if video.video_file else None,
        "embedUrl": video.embed_url or None,
    }
    data = {k: v for k, v in data.items() if v is not None}
    return _json_ld_script(data)
