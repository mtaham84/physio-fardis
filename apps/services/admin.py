from django.contrib import admin
from django.utils.html import format_html

from apps.core.seo_utils import seo_completeness

from .models import FAQ, Service


class SubServiceInline(admin.TabularInline):
    """Lets you add e.g. High Power / Low Power Laser directly under Laser Therapy."""
    model = Service
    fk_name = "parent"
    extra = 0
    fields = ("title", "slug", "short_description", "has_dedicated_page", "order", "is_active")
    prepopulated_fields = {"slug": ("title",)}
    show_change_link = True


class FAQInline(admin.TabularInline):
    model = FAQ
    extra = 0
    fields = ("question", "answer", "order", "is_active")


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("title", "parent", "has_dedicated_page", "seo_badge", "is_active", "order")
    list_editable = ("order", "is_active")
    list_filter = ("is_active", "parent", "has_dedicated_page")
    search_fields = ("title", "short_description")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ["card_image", "hero_image", "og_image"]
    inlines = [SubServiceInline, FAQInline]

    fieldsets = (
        ("Content", {
            "fields": (
                "parent", "has_dedicated_page", "title", "slug", "icon", "card_image", "hero_image",
                "short_description", "intro", "benefits", "indications",
                "cta_text", "cta_url", "is_active", "order",
            ),
        }),
        ("SEO", {
            "fields": ("meta_title", "meta_description", "og_image", "canonical_url", "noindex"),
            "description": "Leave blank to use the auto-generated fallback — see the SEO badge in the "
                           "changelist to check whether a page is relying on a fallback before publishing.",
        }),
    )

    @admin.display(description="SEO")
    def seo_badge(self, obj):
        status = seo_completeness(obj)
        colors = {"complete": "#2E7D5B", "fallback": "#C79A4B", "missing": "#B3403A"}
        labels = {"complete": "Complete", "fallback": "Fallback", "missing": "Missing"}
        return format_html(
            '<span style="color:{}; font-weight:600;">● {}</span>', colors[status], labels[status]
        )


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question", "service", "order", "is_active")
    list_editable = ("order", "is_active")
    list_filter = ("is_active", "service")
    search_fields = ("question", "answer")
