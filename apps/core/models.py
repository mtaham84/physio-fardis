"""
core app
--------
Holds everything that is truly global / site-wide, plus (per the Phase 0
refinement) SEO and media-asset responsibilities that used to live in a
standalone `seo` app:

- SiteSettings: single source of truth for NAP (Name, Address, Phone) + defaults
- WorkingHours: clinic open/close schedule
- SocialLink: footer/header social icons
- NavigationItem: header nav (kept DB-driven so client can reorder/rename without a deploy)
- Redirect: manual old->new URL redirects (SEO safety net)
- MediaAsset: reusable image asset with REQUIRED alt text (moved here from `pages`,
  since every app — pages, services, blog — needs to reference it; keeping it in
  `core` avoids a backwards dependency where `core` would otherwise have to
  import from `pages`)
- PageSEO: SEO metadata for model-less pages (home, about, contact) — see
  core/seo_mixins.py for the sibling mechanism used by real content models
- IntegrationSettings: toggleable analytics/tracking IDs (GTM/GA4/GSC/Meta Pixel)
- ContactSubmission: lightweight lead log for the contact form
"""
import io

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import models


DAY_CHOICES = [
    (0, "Monday"),
    (1, "Tuesday"),
    (2, "Wednesday"),
    (3, "Thursday"),
    (4, "Friday"),
    (5, "Saturday"),
    (6, "Sunday"),
]


class SiteSettings(models.Model):
    """
    Singleton model. Exactly one row should ever exist.
    Every template/schema/meta-tag pulls NAP + defaults from here so the
    client only ever updates the address/phone in ONE place.
    """

    clinic_name = models.CharField(max_length=200)
    tagline = models.CharField(max_length=255, blank=True)

    # NAP — single source of truth
    phone_primary = models.CharField(max_length=32)
    phone_secondary = models.CharField(max_length=32, blank=True)
    email = models.EmailField(blank=True)
    address_line = models.CharField(max_length=255)
    city = models.CharField(max_length=100, default="Fardis")
    region = models.CharField(max_length=100, default="Alborz")
    postal_code = models.CharField(max_length=20, blank=True)
    country = models.CharField(max_length=100, default="Iran")
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    google_maps_embed_url = models.URLField(
        blank=True, help_text="Embed URL for the first map (e.g. Balad). Despite the field name, any provider's embed URL works here."
    )
    neshan_map_embed_url = models.URLField(blank=True, help_text="Embed URL for a second map (e.g. Neshan).")
    service_area = models.CharField(
        max_length=255, blank=True,
        help_text="Comma-separated neighborhoods/cities served, e.g. 'Fardis, Karaj, Mehrshahr'. Used in LocalBusiness schema's areaServed.",
    )
    hours_note = models.TextField(
        blank=True,
        help_text="Free-text working-hours description shown on the site (e.g. 'by appointment only'). "
                   "Added because the clinic doesn't run fixed identical daily hours — the structured "
                   "WorkingHours model below is kept for potential future schema.org openingHours use, "
                   "but this text is what's actually displayed to visitors.",
    )

    # Branding
    logo = models.ImageField(upload_to="branding/", blank=True, null=True)
    favicon = models.ImageField(upload_to="branding/", blank=True, null=True)

    # SEO defaults (fallback when a page doesn't define its own)
    default_meta_title = models.CharField(max_length=70, blank=True)
    default_meta_description = models.CharField(max_length=160, blank=True)
    default_og_image = models.ImageField(upload_to="seo/", blank=True, null=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Site Settings"
        verbose_name_plural = "Site Settings"

    def clean(self):
        # Enforce singleton at the model level, not just in admin.
        if not self.pk and SiteSettings.objects.exists():
            raise ValidationError("Site Settings already exists. Edit the existing row instead of creating a new one.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.clinic_name or "Site Settings"


class WorkingHours(models.Model):
    site_settings = models.ForeignKey(
        SiteSettings, on_delete=models.CASCADE, related_name="working_hours"
    )
    day = models.IntegerField(choices=DAY_CHOICES)
    open_time = models.TimeField(null=True, blank=True)
    close_time = models.TimeField(null=True, blank=True)
    is_closed = models.BooleanField(default=False)

    class Meta:
        ordering = ["day"]
        unique_together = ("site_settings", "day")
        verbose_name_plural = "Working Hours"

    def clean(self):
        if not self.is_closed and (not self.open_time or not self.close_time):
            raise ValidationError("Provide both open and close time, or mark the day as closed.")
        if not self.is_closed and self.open_time and self.close_time and self.open_time >= self.close_time:
            raise ValidationError("Open time must be before close time.")

    def __str__(self):
        label = dict(DAY_CHOICES).get(self.day, self.day)
        return f"{label}: {'Closed' if self.is_closed else f'{self.open_time}–{self.close_time}'}"


class SocialLink(models.Model):
    PLATFORM_CHOICES = [
        ("instagram", "Instagram"),
        ("telegram", "Telegram"),
        ("whatsapp", "WhatsApp"),
        ("linkedin", "LinkedIn"),
        ("aparat", "Aparat"),
        ("other", "Other"),
    ]

    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    url = models.URLField()
    # Real uploaded icon — routed through MediaAsset like every other image
    # in the project (Media Assets library) rather than repurposing
    # `icon_class` for an upload, so it gets the same alt-text requirement,
    # auto-generated WebP (Phase 5), and cached width/height for free.
    # Falls back to `icon_class` (a CSS/sprite class, for a font-icon setup)
    # and then to a plain bullet if neither is set — see footer.html.
    icon_image = models.ForeignKey(
        "MediaAsset", null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
        help_text="Preferred: upload a small square icon (from the Media Assets library). "
                   "Takes priority over Icon Class below if both are set.",
    )
    icon_class = models.CharField(
        max_length=100, blank=True,
        help_text="Fallback if no Icon Image is set — a CSS/SVG-sprite class for a font-icon setup. "
                   "Most clinics should just use Icon Image instead.",
    )
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return f"{self.get_platform_display()}"


class BookingPlatformLink(models.Model):
    """
    Third-party appointment/directory platforms this clinic is listed on
    (e.g. hamghadamcenter.ir, pezeshkanekhoob.com) — shown on the
    homepage ("دریافت نوبت و اطلاعات مرکز") and the contact page, so
    visitors can book through whichever platform they already use.
    Admin-manageable and open-ended (not a fixed two fields on
    SiteSettings) so adding a third platform later needs no code change.
    """

    name = models.CharField(max_length=100, help_text="e.g. همگام, پزشکان خوب")
    url = models.URLField()
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order"]
        verbose_name = "Booking Platform Link"
        verbose_name_plural = "Booking Platform Links"

    def __str__(self):
        return self.name


class NavigationItem(models.Model):
    """Header nav links. Kept DB-driven so reordering/renaming needs no deploy."""

    label = models.CharField(max_length=50)
    url = models.CharField(
        max_length=255, help_text="Relative path (e.g. /services/) or full URL."
    )
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    open_in_new_tab = models.BooleanField(default=False)

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.label


class Redirect(models.Model):
    """
    Manual redirects — SEO safety net for renamed/removed URLs.
    Kept separate from django.contrib.redirects so we can add our own
    validation/reporting later without touching a third-party app's model.
    """

    old_path = models.CharField(max_length=255, unique=True, help_text="e.g. /old-service-page/")
    new_path = models.CharField(max_length=255)
    status_code = models.PositiveSmallIntegerField(
        choices=[(301, "301 Permanent"), (302, "302 Temporary")], default=301
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["old_path"]

    def clean(self):
        if self.old_path == self.new_path:
            raise ValidationError("old_path and new_path must differ.")

    def __str__(self):
        return f"{self.old_path} → {self.new_path}"


def validate_image_upload(image):
    """
    Two checks, both load-bearing:

    1. Size cap (unchanged from before).
    2. Structural verification via Pillow's verify() — confirms the file
       is actually a decodable image, not an arbitrary file renamed with
       a .jpg/.png extension. Django's admin already gets this validation
       for free (django.forms.ImageField does the same Image.open() check
       before a ModelForm's save() is ever called), so this is deliberate
       redundancy: it becomes the ONLY safety net the moment any code path
       creates a MediaAsset without going through a Django form (a future
       API endpoint, a script, a data migration) — cheap to add now,
       expensive to remember to add later exactly when it'd matter most.
    """
    max_size_mb = 8
    if image.size > max_size_mb * 1024 * 1024:
        raise ValidationError(f"Image file too large. Max size is {max_size_mb}MB.")

    from PIL import Image as PILImage
    from PIL import UnidentifiedImageError

    try:
        image.seek(0)
        PILImage.open(image).verify()
        image.seek(0)
    except (UnidentifiedImageError, OSError):
        raise ValidationError("File is not a valid image.")


# Old name kept as an alias — MediaAsset.image below references this by
# name in an existing migration's validators list; renaming the function
# without this would mismatch on the next makemigrations. Not code that's
# ever called directly.
validate_image_file_size = validate_image_upload


class MediaAsset(models.Model):
    """
    Reusable image library — moved here from `pages` (see module docstring).

    The point of this model, separate from letting every content model have
    its own raw ImageField, is to make alt text and basic validation
    IMPOSSIBLE to skip for any content image (service cards, hero, history,
    video posters). Every content ImageField in `pages`, `services`, and
    `blog` should be a ForeignKey to this model rather than its own
    ImageField — that was the actual gap in the original Phase 1 pass:
    alt text was required on MediaAsset, but Service/HeroContent used raw
    ImageFields that bypassed it entirely.

    Branding assets on SiteSettings (logo, favicon, default_og_image) are
    deliberately NOT routed through this model — they're single, fixed,
    admin-managed images where a hardcoded alt text in the template
    ("{{ site_settings.clinic_name }} logo") is sufficient and simpler.
    Routing truly one-off branding assets through a shared library model
    would be over-engineering; routing repeated CONTENT images through it
    is what actually closes the accessibility gap.
    """

    image = models.ImageField(
        upload_to="library/", validators=[validate_image_file_size]
    )
    # Phase 5: auto-derived WebP sibling of `image`, same pixel dimensions,
    # generated on save via Pillow. Kept as a SEPARATE field (not a
    # replacement for `image`) because og:image/Twitter Card meta tags
    # (Phase 4, seo_tags.py) need a universally-supported format — WebP is
    # only for the <picture><source> path via {% responsive_image %}
    # (core/templatetags/media_tags.py), where an unsupporting browser
    # transparently falls back to `image`.
    webp = models.ImageField(
        upload_to="library/webp/", null=True, blank=True, editable=False
    )
    alt_text = models.CharField(max_length=255)
    caption = models.CharField(max_length=255, blank=True)
    width = models.PositiveIntegerField(null=True, blank=True, editable=False)
    height = models.PositiveIntegerField(null=True, blank=True, editable=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def save(self, *args, **kwargs):
        regenerate_webp = self.pk is None or "image" in (kwargs.get("update_fields") or ["image"])
        super().save(*args, **kwargs)
        update_fields = []

        # Cache dimensions at save time so templates/srcset logic (Phase 5)
        # don't need to open the file on every render.
        if self.image and (not self.width or not self.height):
            self.width, self.height = self.image.width, self.image.height
            update_fields += ["width", "height"]

        # Generate the WebP sibling once per uploaded image. GIFs are
        # skipped (animation would be lost); everything else Pillow can
        # open gets re-encoded at quality 82 — a long-standing sweet spot
        # for photographic clinic/service imagery (small file size,
        # no visible banding).
        if self.image and not self.webp and regenerate_webp:
            try:
                from PIL import Image

                # super().save() above already committed `image` to
                # storage and closed the file handle — reopen it from
                # storage rather than seek()ing a closed file.
                self.image.open("rb")
                with Image.open(self.image) as im:
                    if im.format != "GIF":
                        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                            im = im.convert("RGBA")
                        else:
                            im = im.convert("RGB")
                        buffer = io.BytesIO()
                        im.save(buffer, format="WEBP", quality=82, method=6)
                        webp_name = self.image.name.rsplit("/", 1)[-1].rsplit(".", 1)[0] + ".webp"
                        self.webp.save(webp_name, ContentFile(buffer.getvalue()), save=False)
                        update_fields.append("webp")
            except Exception:
                # Never let a corrupt upload or missing WebP codec support
                # break the admin save — the <picture> tag already falls
                # back to `image` cleanly when `webp` is empty.
                pass
            finally:
                self.image.close()

        if update_fields:
            super().save(update_fields=update_fields)

    def __str__(self):
        return self.alt_text


class PageSEO(models.Model):
    """SEO metadata for static, model-less pages (home, about, contact, faq)."""

    path = models.CharField(
        max_length=255, unique=True,
        help_text="Exact URL path this metadata applies to, e.g. / or /contact/",
    )
    meta_title = models.CharField(max_length=70, blank=True)
    meta_description = models.CharField(max_length=160, blank=True)
    og_image = models.ForeignKey(
        MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    canonical_url = models.URLField(blank=True)
    noindex = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Static Page SEO"
        verbose_name_plural = "Static Page SEO"

    def __str__(self):
        return self.path


class IntegrationSettings(models.Model):
    """
    Singleton. Toggleable analytics/tracking IDs so the client can turn
    tools on/off from the admin — no template edit or deploy required.
    Per Phase 0: everything routes through GTM as the single script tag;
    GA4/Meta Pixel are configured as tags INSIDE GTM, not hardcoded here.
    """

    gtm_container_id = models.CharField(max_length=20, blank=True, help_text="e.g. GTM-XXXXXXX")
    gtm_enabled = models.BooleanField(default=False)

    ga4_measurement_id = models.CharField(
        max_length=20, blank=True,
        help_text="Only needed if NOT already configured as a GTM tag.",
    )
    ga4_enabled = models.BooleanField(default=False)

    gsc_verification_meta = models.CharField(
        max_length=255, blank=True,
        help_text="Only needed if verifying via meta tag instead of DNS TXT record (DNS is preferred).",
    )

    meta_pixel_id = models.CharField(max_length=30, blank=True)
    meta_pixel_enabled = models.BooleanField(default=False)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Integration Settings"
        verbose_name_plural = "Integration Settings"

    def clean(self):
        if not self.pk and IntegrationSettings.objects.exists():
            raise ValidationError("Integration Settings already exists. Edit the existing row instead.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return "Integration Settings"


class ContactSubmission(models.Model):
    """
    Lightweight lead log — deliberately NOT a full CRM. `status` and `notes`
    make it exportable/API-ready if a real CRM integration is scoped later.
    Saved to the DB before any email notification is attempted, so a slow
    or failing mail server never costs the clinic a lead.
    """

    STATUS_CHOICES = [
        ("new", "New"),
        ("contacted", "Contacted"),
        ("closed", "Closed"),
    ]

    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=32)
    email = models.EmailField(blank=True)
    message = models.TextField(max_length=2000)
    # This field used to be a ForeignKey to services.Service ("which
    # service was this lead interested in") — see the fix note below.
    # Fixed: a real ForeignKey here created a genuine circular migration
    # dependency between core and services (core -> services via this
    # field, services -> core via MediaAsset). Plain CharField instead —
    # no FK, no cycle. The admin can still search/display this text.
    service_interest = models.CharField(
        max_length=150, blank=True,
        help_text="Which service the lead is interested in (free text, not a strict reference).",
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="new")
    notes = models.TextField(blank=True, help_text="Internal notes, not shown to the submitter.")

    is_spam = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} — {self.get_status_display()}"
