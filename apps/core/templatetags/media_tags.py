"""
Usage in templates:
    {% load media_tags %}
    {% responsive_image asset service.card_image %}
    {% responsive_image asset hero.background_image loading="eager" fetchpriority="high" css_class="c-hero__image" %}

Phase 5 addition. Centralizes the img/picture markup so every content
image gets the same treatment: a WebP <source> (falls back cleanly to
the original format when `asset.webp` wasn't generated — e.g. a legacy
row saved before this migration, or a format Pillow couldn't convert),
explicit width/height (prevents layout shift — CLS), lazy loading by
default, and async decoding. One place to fix if the strategy changes,
instead of re-deriving this markup in every include.

`alt` is intentionally NOT overridable per Phase 1's accessibility
requirement (MediaAsset.alt_text is required at the model level) — always
pulled from the asset so alt text can never be silently dropped by a
template author in a hurry.
"""
from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag
def responsive_image(asset, loading="lazy", fetchpriority=None, css_class=""):
    if not asset or not asset.image:
        return ""

    class_attr = format_html(' class="{}"', css_class) if css_class else mark_safe("")
    fetchpriority_attr = (
        format_html(' fetchpriority="{}"', fetchpriority) if fetchpriority else mark_safe("")
    )
    dim_attrs = mark_safe("")
    if asset.width and asset.height:
        dim_attrs = format_html(' width="{}" height="{}"', asset.width, asset.height)

    img_tag = format_html(
        '<img src="{}" alt="{}" loading="{}" decoding="async"{}{}{}>',
        asset.image.url, asset.alt_text, loading, dim_attrs, class_attr, fetchpriority_attr,
    )

    if asset.webp:
        return format_html(
            '<picture><source srcset="{}" type="image/webp">{}</picture>',
            asset.webp.url, img_tag,
        )
    return img_tag
