"""
python manage.py seed_content            # safe: only fills in what's MISSING
python manage.py seed_content --force     # resets seeded fields back to demo defaults

SECURITY/DATA-SAFETY FIX: this command used to run update_or_create
unconditionally for everything — SiteSettings, HeroContent, ClinicHistory,
Services, nav, etc. That meant re-running it (e.g. to pick up a nav URL
change, as an earlier fix instructed) would silently overwrite ANY real
edits a client had since made in admin — their real phone number, address,
hours, service copy — back to these Persian demo placeholders. That's a
real data-loss risk once a site has actual client-entered content, which
this one now does.

Default behavior is now create-only (get_or_create): existing rows are
left completely untouched, only missing ones are filled in. `--force`
restores the old reset-to-defaults behavior explicitly, for the cases
that actually want it (a fresh dev database, or deliberately reverting a
specific row back to the demo copy).
"""
from datetime import time

from django.core.management.base import BaseCommand

from apps.core.models import BookingPlatformLink, NavigationItem, PageSEO, SiteSettings, SocialLink, WorkingHours
from apps.pages.models import ClinicHistory, ClinicMilestone, HeroContent
from apps.services.models import FAQ, Service


class Command(BaseCommand):
    help = "Seed the database with Phase 3 demo content (Persian, physiotherapy clinic in Fardis)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force", action="store_true",
            help="Overwrite existing rows back to demo defaults instead of only filling in missing ones. "
                 "Destructive to any real content already entered via admin — confirm that's actually "
                 "what you want before using this on a live site.",
        )

    def handle(self, *args, **options):
        self.force = options["force"]
        if self.force:
            self.stdout.write(self.style.WARNING(
                "--force: existing rows will be reset back to demo defaults. Ctrl+C now to abort."
            ))

        self.seed_site_settings()
        self.seed_navigation()
        self.seed_social_links()
        self.seed_booking_links()
        self.seed_hero()
        self.seed_clinic_history()
        self.seed_services()
        self.seed_page_seo()

        mode = "reset to defaults" if self.force else "filled in only what was missing"
        self.stdout.write(self.style.SUCCESS(f"Seed content complete ({mode})."))

    def _upsert(self, manager, lookup, defaults):
        """
        The one place that decides create-only vs. reset-to-defaults, so
        every seed_* method below stays identical either way and can't
        accidentally pick the wrong one per call site.
        """
        if self.force:
            return manager.update_or_create(defaults=defaults, **lookup)
        return manager.get_or_create(defaults=defaults, **lookup)

    def seed_site_settings(self):
        self._upsert(
            SiteSettings.objects,
            dict(id=1),
            dict(
                clinic_name="کلینیک فیزیوتراپی تعادل",
                tagline="همراه شما در مسیر بازگشت به حرکت بی‌درد",
                phone_primary="026-12345678",
                address_line="بلوار اصلی",
                city="فردیس",
                region="البرز",
                country="ایران",
                service_area="فردیس, کرج, مهرشهر",
                hours_note="همه روزه از ساعت ۱۵ (۳ عصر) با هماهنگی و وقت قبلی.\nدر تعطیلات رسمی و جمعه‌ها مجموعه تعطیل است.",
                default_meta_title="فیزیوتراپی مرکزی فردیس | الکتروتراپی و لیزرتراپی",
                default_meta_description="مرکز فیزیوتراپی در فردیس با خدمات الکتروتراپی، لیزرتراپی، مکانوتراپی، تراپی دستی و حرکات اصلاحی زیر نظر متخصص.",
            ),
        )
        site_settings = SiteSettings.objects.first()
        hours = [
            (0, time(9, 0), time(20, 0), False),
            (1, time(9, 0), time(20, 0), False),
            (2, time(9, 0), time(20, 0), False),
            (3, time(9, 0), time(20, 0), False),
            (4, time(9, 0), time(20, 0), False),
            (5, time(9, 0), time(14, 0), False),
            (6, None, None, True),
        ]
        for day, open_t, close_t, closed in hours:
            self._upsert(
                WorkingHours.objects,
                dict(site_settings=site_settings, day=day),
                dict(open_time=open_t, close_time=close_t, is_closed=closed),
            )

    def seed_navigation(self):
        # Nav is structural (URLs), not really "content" a client hand-edits
        # in the same way as phone/address — still --force-gated for
        # consistency and because a client COULD have reordered/renamed
        # these in admin already.
        items = [
            ("خانه", "/", 0),
            ("درباره ما", "/about/", 1),
            ("خدمات", "/#services", 2),
            ("ویدیو", "/#video", 3),
            ("تماس", "/contact/", 4),
        ]
        for label, url, order in items:
            self._upsert(
                NavigationItem.objects, dict(label=label), dict(url=url, order=order, is_active=True)
            )

    def seed_social_links(self):
        links = [("instagram", "https://instagram.com/example", 0), ("telegram", "https://t.me/example", 1)]
        for platform, url, order in links:
            self._upsert(
                SocialLink.objects, dict(platform=platform), dict(url=url, order=order, is_active=True)
            )

    def seed_booking_links(self):
        links = [
            ("همگام", "https://hamghadamcenter.ir/center/7481/%D9%81%DB%8C%D8%B2%DB%8C%D9%88%D8%AA%D8%B1%D8%A7%D9%BE%DB%8C-%D9%85%D8%B1%DA%A9%D8%B2%DB%8C-%D9%81%D8%B1%D8%AF%DB%8C%D8%B3/", 0),
            ("پزشکان خوب", "https://pezeshkanekhoob.com/doctor/%D9%81%DB%8C%D8%B2%DB%8C%D9%88%D8%AA%D8%B1%D8%A7%D9%BE%DB%8C-%D9%85%D8%B1%DA%A9%D8%B2%DB%8C-%D9%81%D8%B1%D8%AF%DB%8C%D8%B3/fiziotrapy-fardiss#!", 1),
        ]
        for name, url, order in links:
            self._upsert(
                BookingPlatformLink.objects, dict(name=name), dict(url=url, order=order, is_active=True)
            )

    def seed_hero(self):
        self._upsert(
            HeroContent.objects,
            dict(id=1),
            dict(
                heading="بازگشت به حرکت، با آرامش و تخصص",
                subheading="درمان تخصصی درد و آسیب‌های حرکتی با جدیدترین روش‌های فیزیوتراپی، زیر نظر متخصصان مجرب.",
                is_active=True,
            ),
        )

    def seed_clinic_history(self):
        history, _ = self._upsert(
            ClinicHistory.objects,
            dict(id=1),
            dict(
                title="داستان ما",
                body=(
                    "کلینیک فیزیوتراپی تعادل با هدف ارائه درمان‌های تخصصی و باکیفیت به ساکنان فردیس "
                    "تأسیس شد. تیم ما با بهره‌گیری از جدیدترین تجهیزات و روش‌های علمی، همراه شما در "
                    "مسیر بازگشت به حرکت بی‌درد است."
                ),
                founded_year=2019,
            ),
        )
        milestones = [
            (1398, "تأسیس کلینیک", "شروع فعالیت با یک اتاق درمان و دو متخصص فیزیوتراپی.", 0),
            (1401, "افزودن بخش لیزر تراپی", "راه‌اندازی بخش تخصصی لیزر پرتوان و کم‌توان.", 1),
            (1403, "گسترش فضای درمانی", "انتقال به فضای جدید با ظرفیت پذیرش بیشتر.", 2),
        ]
        for year, title, desc, order in milestones:
            self._upsert(
                ClinicMilestone.objects, dict(history=history, year=year, title=title),
                dict(description=desc, order=order),
            )

    def seed_services(self):
        electro, _ = self._upsert(
            Service.objects,
            dict(slug="electrotherapy"),
            dict(
                title="الکتروتراپی", order=0, is_active=True,
                short_description="کاهش درد و التهاب با استفاده از جریان‌های الکتریکی درمانی کنترل‌شده.",
                intro="الکتروتراپی با استفاده از جریان‌های الکتریکی درمانی و کنترل‌شده، به کاهش درد، کاهش التهاب و بهبود گردش خون در ناحیه آسیب‌دیده کمک می‌کند.",
                benefits="کاهش درد بدون نیاز به مصرف دارو\nکاهش التهاب موضعی\nبهبود گردش خون در ناحیه درگیر\nتسریع روند بازتوانی عضلانی",
                indications="کمردرد و گردن‌درد مزمن\nآسیب‌های ورزشی\nآرتروز زانو\nاسپاسم و گرفتگی عضلانی",
                meta_title="الکتروتراپی در فردیس | کلینیک فیزیوتراپی تعادل",
                meta_description="درمان درد و التهاب با الکتروتراپی تخصصی در کلینیک فیزیوتراپی تعادل، فردیس.",
            ),
        )
        self._upsert(
            FAQ.objects, dict(service=electro, question="آیا الکتروتراپی درد دارد؟"),
            dict(answer="خیر، این روش معمولاً بدون درد است و بسیاری از افراد آن را احساسی مانند لرزش خفیف یا گزگز توصیف می‌کنند.", order=0),
        )

        self._upsert(
            Service.objects,
            dict(slug="mechanotherapy"),
            dict(
                title="مکانوتراپی", order=1, is_active=True,
                short_description="بازسازی دامنه حرکتی مفاصل با دستگاه‌های تخصصی مکانوتراپی.",
                intro="مکانوتراپی با استفاده از دستگاه‌های مکانیکی تخصصی، به بازیابی تدریجی و ایمن دامنه حرکتی مفاصل کمک می‌کند.",
                benefits="بازیابی تدریجی و کنترل‌شده دامنه حرکتی\nکاهش خطر آسیب مجدد\nمناسب برای دوران نقاهت پس از جراحی",
                indications="محدودیت حرکتی پس از جراحی زانو یا شانه\nسفتی مفصل ناشی از بی‌تحرکی طولانی\nآسیب‌های رباط و تاندون",
                meta_title="مکانوتراپی در فردیس | کلینیک فیزیوتراپی تعادل",
                meta_description="بازسازی دامنه حرکتی مفاصل با مکانوتراپی تخصصی در فردیس.",
            ),
        )

        laser, _ = self._upsert(
            Service.objects,
            dict(slug="laser-therapy"),
            dict(
                title="لیزر تراپی", order=2, is_active=True,
                short_description="تسریع ترمیم بافت و کاهش درد با لیزر پرتوان و کم‌توان.",
                intro="لیزر تراپی با تحریک سلولی، روند ترمیم بافت را تسریع کرده و درد و التهاب را کاهش می‌دهد. کلینیک ما هر دو نوع لیزر پرتوان و کم‌توان را متناسب با نیاز شما ارائه می‌دهد.",
                meta_title="لیزر تراپی در فردیس | کلینیک فیزیوتراپی تعادل",
                meta_description="لیزر تراپی پرتوان و کم‌توان برای کاهش درد و تسریع ترمیم بافت، در فردیس.",
            ),
        )
        # Sub-services intentionally has_dedicated_page=False — Phase 0 §2b:
        # in-page sections, not thin standalone pages.
        self._upsert(
            Service.objects,
            dict(slug="laser-therapy-high-power", parent=laser),
            dict(
                title="لیزر پرتوان", has_dedicated_page=False, order=0, is_active=True,
                short_description="مناسب برای آسیب‌های عمیق‌تر بافتی.",
                intro="مناسب برای آسیب‌های عمیق‌تر بافتی مانند تاندونیت شدید یا آسیب‌های عضلانی عمیق. اثر آن معمولاً در جلسات کوتاه‌تر و با شدت بیشتر احساس می‌شود.",
            ),
        )
        self._upsert(
            Service.objects,
            dict(slug="laser-therapy-low-power", parent=laser),
            dict(
                title="لیزر کم‌توان", has_dedicated_page=False, order=1, is_active=True,
                short_description="مناسب برای ترمیم سطحی بافت.",
                intro="مناسب برای ترمیم سطحی بافت، زخم‌های سطحی و نواحی حساس‌تر بدن که به انرژی کمتر و جلسات ملایم‌تر نیاز دارند.",
            ),
        )

        self._upsert(
            Service.objects,
            dict(slug="manual-therapy"),
            dict(
                title="تراپی دستی", order=3, is_active=True,
                short_description="درمان دستی تخصصی برای رفع گرفتگی عضلانی و بهبود عملکرد مفاصل.",
                intro="تراپی دستی شامل تکنیک‌های دستی تخصصی برای رفع گرفتگی عضلانی، بهبود عملکرد مفاصل و کاهش درد است.",
                benefits="رفع مستقیم گرفتگی و اسپاسم عضلانی\nبهبود دامنه حرکتی مفاصل\nکاهش درد ناشی از فشردگی عصبی خفیف",
                indications="گرفتگی مزمن عضلات گردن و کمر\nسردردهای تنشی ناشی از گرفتگی گردن\nمحدودیت حرکتی مفاصل شانه",
                meta_title="تراپی دستی در فردیس | کلینیک فیزیوتراپی تعادل",
                meta_description="درمان دستی تخصصی برای رفع گرفتگی عضلانی و بهبود عملکرد مفاصل، در فردیس.",
            ),
        )

        self._upsert(
            Service.objects,
            dict(slug="corrective-exercises"),
            dict(
                title="حرکات اصلاحی", order=4, is_active=True,
                short_description="برنامه‌های تمرینی اختصاصی برای اصلاح الگوهای حرکتی نادرست.",
                intro="حرکات اصلاحی، برنامه‌ای تمرینی و اختصاصی برای بازگرداندن الگوهای حرکتی صحیح، تقویت عضلات ضعیف و پیشگیری از آسیب‌های آینده است.",
                benefits="اصلاح تدریجی الگوهای حرکتی نادرست\nتقویت عضلات حمایتی ضعیف\nکاهش احتمال بازگشت آسیب",
                indications="ناهنجاری‌های وضعیتی\nضعف عضلانی پس از دوران بی‌تحرکی\nپیشگیری در ورزشکاران در معرض آسیب تکراری",
                meta_title="حرکات اصلاحی در فردیس | کلینیک فیزیوتراپی تعادل",
                meta_description="برنامه تمرینی اختصاصی برای اصلاح الگوهای حرکتی نادرست و پیشگیری از آسیب، در فردیس.",
            ),
        )

    def seed_page_seo(self):
        """
        SEO AUDIT FIX: without this, Home/About/Contact all fell through
        to the exact same SiteSettings default title/description — a real
        duplicate-title problem. NOTE: "کلینیک فیزیوتراپی تعادل" below is
        this project's long-standing PLACEHOLDER brand name — if your
        real SiteSettings.clinic_name is different (e.g. "فیزیوتراپی
        مرکزی فردیس"), edit these three rows in admin (Core > Static Page
        SEO) to match your real name exactly. The target keyword phrase
        itself ("فیزیوتراپی مرکزی فردیس") is kept as-is either way since
        that's what you said you're targeting.
        """
        pages = [
            ("/", "فیزیوتراپی مرکزی فردیس | الکتروتراپی و لیزرتراپی",
             "مرکز فیزیوتراپی در فردیس با خدمات الکتروتراپی، لیزرتراپی، مکانوتراپی، تراپی دستی و حرکات اصلاحی زیر نظر متخصص. نوبت‌دهی و تماس."),
            ("/about/", "فیزیوتراپی فردیس | معرفی مرکز و خدمات درمانی",
             "با مرکز فیزیوتراپی فردیس آشنا شوید؛ معرفی تیم، سابقه فعالیت و رویکرد ما در درمان درد و آسیب‌های حرکتی."),
            ("/contact/", "مرکز فیزیوتراپی در فردیس | آدرس و نوبت‌دهی",
             "آدرس، شماره تماس، نقشه و روش دریافت نوبت از مرکز فیزیوتراپی در فردیس؛ برای مشاوره با ما تماس بگیرید."),
        ]
        for path, title, description in pages:
            self._upsert(
                PageSEO.objects, dict(path=path), dict(meta_title=title, meta_description=description)
            )
