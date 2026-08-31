"""Update only the public-page SEO fields; never touch clinic content."""
from django.core.management.base import BaseCommand

from apps.core.models import PageSEO, SiteSettings


SEO_ROWS = {
    "/": {
        "meta_title": "فیزیوتراپی مرکزی فردیس | الکتروتراپی و لیزرتراپی",
        "meta_description": "مرکز فیزیوتراپی در فردیس با خدمات الکتروتراپی، لیزرتراپی، مکانوتراپی، تراپی دستی و حرکات اصلاحی زیر نظر متخصص. نوبت‌دهی و تماس.",
    },
    "/about/": {
        "meta_title": "فیزیوتراپی فردیس | معرفی مرکز و خدمات درمانی",
        "meta_description": "با مرکز فیزیوتراپی فردیس آشنا شوید؛ معرفی تیم، سابقه فعالیت و رویکرد ما در درمان درد و آسیب‌های حرکتی.",
    },
    "/contact/": {
        "meta_title": "مرکز فیزیوتراپی در فردیس | آدرس و نوبت‌دهی",
        "meta_description": "آدرس، شماره تماس، نقشه و روش دریافت نوبت از مرکز فیزیوتراپی در فردیس؛ برای مشاوره با ما تماس بگیرید.",
    },
}


class Command(BaseCommand):
    help = "Update SEO metadata for the public static pages without changing other content."

    def handle(self, *args, **options):
        for path, values in SEO_ROWS.items():
            page, _ = PageSEO.objects.update_or_create(path=path, defaults=values)
            self.stdout.write(self.style.SUCCESS(f"Updated SEO: {page.path}"))

        site = SiteSettings.objects.first()
        if site:
            site.default_meta_title = SEO_ROWS["/"]["meta_title"]
            site.default_meta_description = SEO_ROWS["/"]["meta_description"]
            site.save(update_fields=["default_meta_title", "default_meta_description", "updated_at"])
            self.stdout.write(self.style.SUCCESS("Updated site-wide SEO fallback"))
