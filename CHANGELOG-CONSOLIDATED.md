# تجمیع کامل تغییرات — Phase 3 + Phase 4 + رفع باگ‌ها

این زیپ نسبت به همون `clinic-project-full.zip` که آپلود کردی هست —
یعنی همون نسخه پایه، فقط با این ۲۷ فایل (۱۱ اصلاح‌شده + ۱۶ جدید) جایگزین/اضافه.

## نکته مهم: باگ حلقه‌ی وابستگی (Circular Dependency)

فایل `apps/core/models.py` یک باگ واقعی داشت: مدل `ContactSubmission` یک
ForeignKey به `services.Service` داشت، در حالی که `services` هم به
`core` (برای `MediaAsset`) وابسته بود — این حلقه باعث ارور
`CircularDependencyError` توی `makemigrations` می‌شد. توی این نسخه،
`service_interest` از ForeignKey به یک `CharField` ساده (متن آزاد) تبدیل
شده — دیگه اصلاً وابستگی‌ای بین دو اپ وجود نداره.

## مراحل دقیق (از صفر و تمیز)

چون migration های قبلی‌ت خراب/ناقص بودن، بهتره کاملاً از صفر شروع کنی:

```bash
cd ~/Downloads/clinic-project-full/clinic_project

# ۱. اول همه چی رو پاک کن (migration های قبلی و دیتابیس خراب)
find apps -path "*/migrations/*.py" ! -name "__init__.py" -delete
rm -f db.sqlite3

# ۲. فایل‌های این زیپ رو (new_files و modified_files) دقیقاً با همین
#    مسیرها جایگزین/اضافه کن داخل پوشه clinic_project

# ۳. حالا از صفر migration بساز
python manage.py makemigrations

# ۴. اعمال کن
python manage.py migrate

# ۵. محتوای نمونه رو پر کن
python manage.py seed_content

# ۶. اکانت ادمین بساز (اگه قبلاً نساختی)
python manage.py createsuperuser

# ۷. اجرا کن
python manage.py runserver
```

## چک‌لیست تست بعد از اجرا

- `http://127.0.0.1:8000/` — باید هوم‌پیج با محتوای فارسی نمونه رو ببینی
- `http://127.0.0.1:8000/services/electrotherapy/` — صفحه اختصاصی یک خدمت
- `http://127.0.0.1:8000/services/laser-therapy-high-power/` — باید ۴۰۴ بده (عمدی — این زیرسرویس صفحه‌ی مستقل نداره)
- `http://127.0.0.1:8000/sitemap.xml` و `/robots.txt`
- `http://127.0.0.1:8000/admin/` — پنل ادمین

## لیست کامل فایل‌ها

**اصلاح‌شده (۱۱):**
`apps/core/admin.py`, `apps/core/models.py`, `apps/core/templatetags/seo_tags.py`,
`apps/pages/models.py`, `apps/services/models.py`, `config/settings/base.py`,
`config/urls.py`, `static/css/main.css`, `templates/includes/service_detail.html`,
`templates/includes/video_block.html`, `templates/pages/home.html`

**جدید (۱۶):**
`apps/core/management/` (کامل), `apps/core/middleware.py`, `apps/core/sitemaps.py`,
`apps/core/views.py`, `apps/services/urls.py`, `apps/services/views.py`,
`docs/phase3-service-copy.md`, `docs/phase4-technical-seo.md`,
`static/css/05-components/breadcrumb.css`, `static/css/05-components/faq-accordion.css`,
`templates/404.html`, `templates/includes/breadcrumb.html`,
`templates/includes/faq_accordion.html`, `templates/pages/service_detail.html`

## چیزی که هنوز توش نیست

فاز ۵ (بهینه‌سازی تصاویر WebP/AVIF، LQIP، فشرده‌سازی CSS/JS) هنوز کامل
نشده — جدا در ادامه می‌فرستم.
