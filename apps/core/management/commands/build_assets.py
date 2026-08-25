"""
python manage.py build_assets

SEO/PERFORMANCE AUDIT FIX: static/css/main.css was 17 separate @import
statements. Unlike <link> tags (which browsers can fetch in parallel),
CSS @import creates a serial dependency chain — the browser must fetch
and parse main.css before it even discovers the first @import target,
then fetch that, etc. On a slow/mobile connection this can add hundreds
of milliseconds of pure network waterfall before the page can render
anything, directly hurting Largest Contentful Paint — a confirmed Google
ranking factor, and one that matters more for competitive local terms
where several competitors are otherwise similarly optimized.

This concatenates the same files (in the same ITCSS order — order is
load-bearing, see main.css's own comment) into a single bundled file, so
production serves ONE request instead of 17. Run this after any CSS edit
and before collectstatic in the deploy process (see deploy/ docs).

Kept intentionally simple — string concatenation plus light whitespace/
comment stripping, not a real minifier. That's a fine trade for a site
this size; reach for a proper JS-based build tool (esbuild, etc.) only
if a future redesign makes the CSS large enough that a naive approach
stops being enough.
"""
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

CSS_ORDER = [
    "00-settings/tokens.css",
    "02-generic/reset.css",
    "03-elements/base.css",
    "04-objects/layout.css",
    "05-components/button.css",
    "05-components/header.css",
    "05-components/hero.css",
    "05-components/service-card.css",
    "05-components/breadcrumb.css",
    "05-components/faq-accordion.css",
    "05-components/timeline.css",
    "05-components/video-block.css",
    "05-components/working-hours.css",
    "05-components/footer.css",
    "05-components/gallery.css",
    "05-components/booking-links.css",
    "05-components/maps.css",
    "05-components/banner-image.css",
    "06-utilities/utilities.css",
]


def _strip_comments_and_blank_lines(css_text):
    css_text = re.sub(r"/\*.*?\*/", "", css_text, flags=re.DOTALL)
    lines = [line for line in css_text.splitlines() if line.strip()]
    return "\n".join(lines)


class Command(BaseCommand):
    help = "Bundle the ITCSS-layered CSS files into one static/css/main.min.css (see module docstring for why)."

    def handle(self, *args, **options):
        css_dir = Path(settings.BASE_DIR) / "static" / "css"
        chunks = []
        for relative_path in CSS_ORDER:
            file_path = css_dir / relative_path
            if not file_path.exists():
                self.stdout.write(self.style.WARNING(f"Skipping missing file: {relative_path}"))
                continue
            chunks.append(f"/* {relative_path} */")
            chunks.append(_strip_comments_and_blank_lines(file_path.read_text(encoding="utf-8")))

        output_path = css_dir / "main.min.css"
        output_path.write_text("\n".join(chunks), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(
            f"Wrote {output_path} ({len(CSS_ORDER)} files bundled into 1)."
        ))
