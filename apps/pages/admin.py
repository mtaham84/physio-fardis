from django.contrib import admin

from .models import ClinicHistory, ClinicMilestone, GalleryImage, HeroContent, VideoMedia


class SingletonAdminMixin:
    """Shared behavior for HeroContent / ClinicHistory: only one row allowed."""

    def has_add_permission(self, request):
        return not self.model.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(HeroContent)
class HeroContentAdmin(SingletonAdminMixin, admin.ModelAdmin):
    autocomplete_fields = ["background_image"]
    fieldsets = (
        (None, {
            "fields": (
                "heading", "subheading", "background_image", "background_video_url",
                "cta_text", "cta_url", "is_active",
            ),
        }),
    )


class ClinicMilestoneInline(admin.TabularInline):
    model = ClinicMilestone
    extra = 0
    fields = ("year", "title", "description", "order")


@admin.register(ClinicHistory)
class ClinicHistoryAdmin(SingletonAdminMixin, admin.ModelAdmin):
    inlines = [ClinicMilestoneInline]
    autocomplete_fields = ["image"]
    fields = ("title", "body", "founded_year", "image")


@admin.register(VideoMedia)
class VideoMediaAdmin(admin.ModelAdmin):
    list_display = ("title", "is_active", "order")
    list_editable = ("order", "is_active")
    autocomplete_fields = ["poster_image"]


@admin.register(GalleryImage)
class GalleryImageAdmin(admin.ModelAdmin):
    list_display = ("__str__", "order", "is_active")
    list_editable = ("order", "is_active")
    autocomplete_fields = ["image"]
