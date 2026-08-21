# Phase 4 — Technical SEO, Local SEO, Schema, Indexing

What's implemented in code vs. what remains a checklist item for launch.

## 1. Implemented this phase

- **Unique meta title/description** — already existed (Phase 1 fallback chain); unchanged.
- **Open Graph + Twitter Card tags** — added to `{% seo_meta %}` (`og:type`, `og:locale=fa_IR`, `og:title`, `og:description`, `og:url`, `og:site_name`, `og:image`, `twitter:card`, `twitter:title`, `twitter:description`).
- **Canonical URLs** — already existed; unchanged.
- **Robots.txt** — dynamic view (`apps/core/views.robots_txt`), not a static file, so the sitemap URL is always built from the real request/domain rather than risking drift after a domain change.
- **Dynamic XML sitemap** — `apps/core/sitemaps.py`. Two sections: `static` (homepage, extendable to future static pages by name) and `services` (every `Service` where `has_own_page` is True — sub-services rendered inline per §2b are correctly excluded, since they have no URL to list).
- **Structured data (JSON-LD)**:
  - `LocalBusiness`/`MedicalBusiness` — existed since Phase 1, on the homepage now (`schema_local_business` was written but not actually called anywhere until this phase).
  - `BreadcrumbList` — new (`schema_breadcrumb`), on service detail pages.
  - `FAQPage` — new (`schema_faq`), on service detail pages, only emitted if the service has active FAQs.
  - `VideoObject` — new (`schema_video`), per video in the video block. Surfaced a real gap while building this: `VideoMedia` had no timestamp field, so there was nothing to source `uploadDate` from — a missing `uploadDate` is a common reason Google rejects `VideoObject` rich results. Added `VideoMedia.created_at` to fix this properly rather than omitting the field or faking a date.
- **Redirect strategy** — the `Redirect` model existed since Phase 1 but nothing checked it. Added `RedirectMiddleware`, which intercepts a would-be 404 and issues the configured 301/302 instead.
- **404 handling** — custom `templates/404.html` + `apps/core/views.handler404`, wired via `handler404` in `config/urls.py`. Replaces Django's blank default with an on-brand page.
- **Clean URLs/slugs** — already existed (`Service.slug`, auto-generated).

## 2. Deliberately NOT implemented — and why

- **410 handling** — a 410 (Gone) is only meaningful for content that existed, got indexed, and was permanently removed with no replacement. Nothing on this site is at that stage yet (it hasn't launched). Adding a 410 path now would be speculative; a `Redirect` row with a 404 target (or simply letting it 404) covers today's actual needs. Revisit if/when a real page is retired post-launch.
- **Duplicate content checks / indexability audits** — these are *audits to run*, not code to ship; they belong in Phase 7 (QA), against the real, deployed site, not against local dev data.
- **Fake `Review`/`AggregateRating` schema** — still explicitly out of scope (Phase 0 Local SEO section) — a policy violation risk, not a shortcut, regardless of how tempting it is once a site has zero reviews at launch.

## 3. Schema markup reference (what actually gets emitted)

**LocalBusiness/MedicalBusiness** (homepage) — sourced entirely from `SiteSettings`; any unset field (email, geo, service area) is omitted rather than published empty.

**BreadcrumbList** (service pages) — three levels: Home → Services → {service name}, each with an absolute URL, including the current page (per Google's own guidance — omitting the last item's URL is a common but incorrect pattern).

**FAQPage** (service pages) — only emitted when `service.faqs` is non-empty; an empty `FAQPage` block is worse than none.

**VideoObject** (video block) — `name`, `description` (falls back to title if no caption), `thumbnailUrl`, `uploadDate`, and either `contentUrl` or `embedUrl` depending on which the `VideoMedia` row uses.

## 4. Local SEO checklist (for launch, not code)

- [ ] Google Business Profile listing created, using the **exact** NAP text block from `SiteSettings` (address spelling, phone formatting) — verbatim, not re-typed from memory.
- [ ] GBP category set to a physiotherapy-specific category, not generic "Medical Clinic."
- [ ] GBP primary phone matches `SiteSettings.phone_primary` exactly (including formatting).
- [ ] `SiteSettings.service_area` populated with real neighborhoods, feeding both the GBP service-area setting and this site's `areaServed` schema.
- [ ] Google Search Console property verified (DNS TXT preferred per Phase 0 §15) and `sitemap.xml` submitted.
- [ ] Rich Results Test run against a live service page (breadcrumb + FAQ) and the homepage (LocalBusiness) before launch — schema that validates in isolation can still fail once real data (a genuinely empty field, an unescaped character) is in it.

## 5. Google Maps / GBP alignment checklist

- [ ] `SiteSettings.google_maps_embed_url` points to the same location pin as the GBP listing — a mismatch here is a real, if minor, local-ranking signal.
- [ ] "Get Directions" link (already in the homepage contact card) uses `latitude`/`longitude`, not the embed URL — confirmed working once real coordinates are entered.
- [ ] No location landing pages built — correctly out of scope per Phase 0 §6c (single-branch clinic); revisit only if a second branch opens.
