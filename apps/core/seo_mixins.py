"""
SEOFieldsMixin — moved here from the old standalone `seo` app.

Decision (Phase 0 refinement): a dedicated `seo` app was premature
abstraction for a single-site project — this mixin plus PageSEO
(in core/models.py) plus core/seo_utils.py cover everything that app did,
with one fewer app to migrate/import.

Rule going forward (documented so a third pattern doesn't get invented
later): any new page-like model (a real Service, Article, etc.) inherits
this mixin directly. Only genuinely model-less URLs (home, about, contact)
use PageSEO instead.
"""
from django.db import models


class SEOFieldsMixin(models.Model):
    meta_title = models.CharField(
        max_length=70, blank=True,
        help_text="Leave blank to fall back to an auto-generated title, then the site default. Aim for 50-60 chars.",
    )
    meta_description = models.CharField(
        max_length=160, blank=True,
        help_text="Leave blank to fall back to an auto-truncated description, then the site default. Aim for 120-155 chars.",
    )
    og_image = models.ForeignKey(
        "core.MediaAsset", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
        help_text="Leave blank to fall back to this page's own card/hero image, then the site default OG image.",
    )
    canonical_url = models.URLField(
        blank=True, help_text="Only set this if this page should canonicalize to a different URL."
    )
    noindex = models.BooleanField(
        default=False, help_text="Check to exclude this page from search engines (rare)."
    )

    class Meta:
        abstract = True
