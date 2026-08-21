"""
pages app
---------
Homepage-specific and reusable content blocks that don't belong to
`services` or `core`: hero, clinic history/timeline, clinic video.

Revision (Phase 0 refinement): the reusable media library (`MediaAsset`)
moved to `core` — every app needs it, and having it live in `pages` meant
`core` would have had to import from `pages` to reference it from
`SEOFieldsMixin`, an inverted dependency. Every image field below is now a
ForeignKey to `core.MediaAsset` instead of a raw ImageField, so alt text is
enforced uniformly instead of only inside the library.
"""
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import MediaAsset


class HeroContent(models.Model):
    """Singleton — the homepage hero section."""

    heading = models.CharField(max_length=150)
    subheading = models.CharField(max_length=255, blank=True)
    background_image = models.ForeignKey(
        MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    background_video_url = models.URLField(
        blank=True, help_text="Optional. If set, takes priority over background_image."
    )
    cta_text = models.CharField(max_length=60, blank=True, default="Book an Appointment")
    cta_url = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Hero Content"
        verbose_name_plural = "Hero Content"

    def clean(self):
        if not self.pk and HeroContent.objects.exists():
            raise ValidationError("Hero Content already exists. Edit the existing row instead.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.heading


class ClinicHistory(models.Model):
    """Singleton — the "about / our story" narrative block."""

    title = models.CharField(max_length=150, default="Our Story")
    body = models.TextField()
    founded_year = models.PositiveIntegerField(null=True, blank=True)
    image = models.ForeignKey(
        MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Clinic History"
        verbose_name_plural = "Clinic History"

    def clean(self):
        if not self.pk and ClinicHistory.objects.exists():
            raise ValidationError("Clinic History already exists. Edit the existing row instead.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class ClinicMilestone(models.Model):
    history = models.ForeignKey(ClinicHistory, on_delete=models.CASCADE, related_name="milestones")
    year = models.PositiveIntegerField()
    title = models.CharField(max_length=150)
    description = models.CharField(max_length=255, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "year"]

    def __str__(self):
        return f"{self.year} — {self.title}"


class VideoMedia(models.Model):
    title = models.CharField(max_length=150)
    video_file = models.FileField(upload_to="videos/", blank=True, null=True)
    embed_url = models.URLField(
        blank=True, help_text="Use this OR video_file, not both. YouTube/Aparat embed link."
    )
    poster_image = models.ForeignKey(
        MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    caption = models.CharField(
        max_length=255, blank=True, help_text="Visible caption/credit line shown near the video."
    )
    transcript = models.TextField(
        blank=True,
        help_text="Shown as a visible, collapsible transcript near the video (accessibility), "
                   "and used for VideoObject schema — not hidden-only.",
    )
    is_active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Used as VideoObject schema's uploadDate (Phase 4) — missing uploadDate is a "
                   "common reason Google rejects VideoObject rich results.",
    )

    class Meta:
        ordering = ["order"]
        verbose_name_plural = "Video Media"

    def clean(self):
        if self.video_file and self.embed_url:
            raise ValidationError("Set either video_file or embed_url, not both.")
        if not self.video_file and not self.embed_url:
            raise ValidationError("Provide either a video_file or an embed_url.")

    def __str__(self):
        return self.title


class GalleryImage(models.Model):
    """
    Clinic office photo gallery, shown on the homepage. A thin wrapper
    around MediaAsset (order + active toggle) rather than reusing
    MediaAsset directly for display, since MediaAsset is the shared
    library used by hero/service/history images too — without this,
    there'd be no way to curate which uploads belong in the public
    gallery versus images used elsewhere on the site.
    """

    image = models.ForeignKey(MediaAsset, on_delete=models.CASCADE, related_name="+")
    caption = models.CharField(max_length=255, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.caption or self.image.alt_text
