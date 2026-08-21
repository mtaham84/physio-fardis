from django.contrib import admin

from .models import Article, ArticleCategory


@admin.register(ArticleCategory)
class ArticleCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "is_published", "published_at")
    list_filter = ("is_published", "category")
    search_fields = ("title", "excerpt", "body")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ["cover_image", "og_image"]
    fieldsets = (
        ("Content", {
            "fields": ("category", "title", "slug", "cover_image", "excerpt", "body", "is_published", "published_at"),
        }),
        ("SEO", {
            "fields": ("meta_title", "meta_description", "og_image", "canonical_url", "noindex"),
        }),
    )
