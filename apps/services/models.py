"""
services app
------------
Service is modeled as a self-referencing tree rather than a hardcoded
"Laser Therapy has two sub-services" special case. This means:
- Electrotherapy, Mechanotherapy, Manual Therapy, Corrective Exercises,
  Laser Therapy are all top-level Service rows (parent=None).
- High Power Laser / Low Power Laser are Service rows with
  parent=<Laser Therapy row>.
- Adding a new sub-service later (e.g. a third laser tier) is a data
  change, not a template/model change.

Revision (Phase 0 refinement):
- `SEOFieldsMixin` now imported from `apps.core` (the standalone `seo` app
  was cut — see core/seo_mixins.py for the reasoning).
- `has_dedicated_page` added: sub-services default to rendering as an
  in-page section on their parent (avoids thin, cannibalizing pages like
  a bare "High Power Laser" URL with near-duplicate content to its
  sibling). Only flip this to True once there's genuinely distinct,
  substantial content OR real keyword-level search demand for that
  specific sub-service — see Phase 0 §2b.
- `card_image` / `hero_image` are now ForeignKeys to `core.MediaAsset`
  instead of raw ImageFields, so alt text is enforced the same way for
  every service image, not just library uploads.
"""
from django.db import models
from django.utils.text import slugify

from apps.core.models import MediaAsset
from apps.core.seo_mixins import SEOFieldsMixin


class Service(SEOFieldsMixin, models.Model):
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.CASCADE, related_name="sub_services",
        help_text="Leave blank for a top-level service. Set this for sub-services like laser therapy tiers.",
    )
    has_dedicated_page = models.BooleanField(
        default=False,
        help_text="Sub-services default to an in-page section on their parent (avoids thin content). "
                   "Only enable this once the sub-service has genuinely distinct, substantial content "
                   "or its own real search demand — see Phase 0 §2b before flipping this on.",
    )
    title = models.CharField(max_length=150)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    icon = models.CharField(
        max_length=100, blank=True, help_text="Icon identifier/class used by the frontend."
    )
    card_image = models.ForeignKey(
        MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
        help_text="Shown on the service card / grid.",
    )
    hero_image = models.ForeignKey(
        MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
        help_text="Shown on the service detail page header, if this service has a dedicated page.",
    )

    short_description = models.CharField(
        max_length=255, help_text="Shown on the service card / grid."
    )
    intro = models.TextField(blank=True, help_text="Opening paragraph for the detail page/section.")
    benefits = models.TextField(blank=True, help_text="One benefit per line; rendered as a list.")
    indications = models.TextField(blank=True, help_text="One indication per line; rendered as a list.")
    cta_text = models.CharField(max_length=60, blank=True, default="Book an Appointment")
    cta_url = models.CharField(max_length=255, blank=True)

    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "title"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.parent.title} → {self.title}" if self.parent_id else self.title

    @property
    def is_top_level(self):
        return self.parent_id is None

    @property
    def renders_as_section(self):
        """True when this sub-service should render inline on its parent's page rather than its own URL."""
        return self.parent_id is not None and not self.has_dedicated_page

    @property
    def has_own_page(self):
        """
        True when this service should be linked to as a standalone page:
        every top-level service (Phase 3 scope), or a sub-service explicitly
        promoted via has_dedicated_page (Phase 0 §2b).
        """
        return self.is_top_level or self.has_dedicated_page

    def get_absolute_url(self):
        """
        Dormant as of the request to remove dedicated service pages —
        `apps.services.urls` is no longer included in config/urls.py, so
        calling this will raise NoReverseMatch. Left in place rather than
        deleted in case dedicated pages come back; nothing in the live
        templates calls this anymore (confirmed by audit).
        """
        from django.urls import reverse
        return reverse("services:service_detail", kwargs={"slug": self.slug})


class FAQ(models.Model):
    service = models.ForeignKey(
        Service, null=True, blank=True, on_delete=models.CASCADE, related_name="faqs",
        help_text="Leave blank for a general/site-wide FAQ entry.",
    )
    question = models.CharField(max_length=255)
    answer = models.TextField()
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]
        verbose_name_plural = "FAQs"

    def __str__(self):
        return self.question
