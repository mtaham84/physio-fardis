from django.contrib import admin
from django.utils.html import format_html

from .models import (
    BookingPlatformLink,
    ContactSubmission,
    IntegrationSettings,
    MediaAsset,
    NavigationItem,
    PageSEO,
    Redirect,
    SiteSettings,
    SocialLink,
    WorkingHours,
)


class SingletonAdminMixin:
    def has_add_permission(self, request):
        return not self.model.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


class WorkingHoursInline(admin.TabularInline):
    model = WorkingHours
    extra = 0
    max_num = 7
    can_delete = False


@admin.register(SiteSettings)
class SiteSettingsAdmin(SingletonAdminMixin, admin.ModelAdmin):
    inlines = [WorkingHoursInline]

    fieldsets = (
        ("Clinic Identity", {
            "fields": ("clinic_name", "tagline", "logo", "favicon"),
        }),
        ("Contact / NAP (single source of truth)", {
            "fields": (
                "phone_primary", "phone_secondary", "email",
                "address_line", "city", "region", "postal_code", "country",
                "latitude", "longitude", "google_maps_embed_url", "neshan_map_embed_url", "service_area",
            ),
            "description": "service_area feeds LocalBusiness schema's areaServed — see Phase 0 §6c.",
        }),
        ("SEO Defaults", {
            "fields": ("default_meta_title", "default_meta_description", "default_og_image"),
            "description": "Used as the final fallback when a page has no SEO fields of its own — see Phase 0 §4.",
        }),
        ("Working Hours Note (shown on the site)", {
            "fields": ("hours_note",),
            "description": "Free text — e.g. 'By appointment only, closed Fridays and holidays.' The "
                           "structured per-day hours below are kept for potential future schema use, but "
                           "THIS field is what visitors actually see.",
        }),
    )


@admin.register(SocialLink)
class SocialLinkAdmin(admin.ModelAdmin):
    list_display = ("platform", "icon_preview", "url", "order", "is_active")
    list_editable = ("order", "is_active")
    list_filter = ("platform", "is_active")
    autocomplete_fields = ["icon_image"]

    @admin.display(description="Icon")
    def icon_preview(self, obj):
        if obj.icon_image:
            return format_html('<img src="{}" style="height:24px;width:24px;object-fit:contain;">', obj.icon_image.image.url)
        return "—"


@admin.register(BookingPlatformLink)
class BookingPlatformLinkAdmin(admin.ModelAdmin):
    list_display = ("name", "url", "order", "is_active")
    list_editable = ("order", "is_active")


@admin.register(NavigationItem)
class NavigationItemAdmin(admin.ModelAdmin):
    list_display = ("label", "url", "order", "is_active", "open_in_new_tab")
    list_editable = ("order", "is_active")
    search_fields = ("label", "url")


@admin.register(Redirect)
class RedirectAdmin(admin.ModelAdmin):
    list_display = ("old_path", "new_path", "status_code", "is_active", "created_at")
    list_editable = ("is_active",)
    search_fields = ("old_path", "new_path")
    list_filter = ("status_code", "is_active")


@admin.register(MediaAsset)
class MediaAssetAdmin(admin.ModelAdmin):
    list_display = ("alt_text", "caption", "width", "height", "uploaded_at")
    search_fields = ("alt_text", "caption")
    readonly_fields = ("width", "height", "uploaded_at")


@admin.register(PageSEO)
class PageSEOAdmin(admin.ModelAdmin):
    list_display = ("path", "meta_title", "noindex")
    search_fields = ("path", "meta_title")
    list_filter = ("noindex",)
    autocomplete_fields = ["og_image"]
    fieldsets = (
        (None, {"fields": ("path",)}),
        ("SEO", {"fields": ("meta_title", "meta_description", "og_image", "canonical_url", "noindex")}),
    )


@admin.register(IntegrationSettings)
class IntegrationSettingsAdmin(SingletonAdminMixin, admin.ModelAdmin):
    fieldsets = (
        ("Google Tag Manager (preferred single entry point — see Phase 0 §15)", {
            "fields": ("gtm_container_id", "gtm_enabled"),
        }),
        ("Google Analytics 4 (only if not already configured as a GTM tag)", {
            "fields": ("ga4_measurement_id", "ga4_enabled"),
        }),
        ("Google Search Console", {
            "fields": ("gsc_verification_meta",),
            "description": "DNS TXT verification is preferred long-term; this is a fallback.",
        }),
        ("Meta Pixel (optional)", {
            "fields": ("meta_pixel_id", "meta_pixel_enabled"),
        }),
    )


@admin.register(ContactSubmission)
class ContactSubmissionAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "service_interest", "status", "is_spam", "created_at")
    list_filter = ("status", "is_spam")
    list_editable = ("status",)
    search_fields = ("name", "phone", "email", "message", "service_interest")
    readonly_fields = ("ip_address", "user_agent", "created_at")
    fieldsets = (
        ("Submission", {
            "fields": ("name", "phone", "email", "message", "service_interest"),
        }),
        ("Lead Management", {
            "fields": ("status", "notes", "is_spam"),
        }),
        ("Metadata", {
            "fields": ("ip_address", "user_agent", "created_at"),
        }),
    )
