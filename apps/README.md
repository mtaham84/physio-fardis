# Phase 1 — Backend Architecture Notes (Revised)

This is the revised Phase 1 pass, applying the changes flagged across the
Phase 0 refinement and panel review. If you have the original Phase 1
delivery, treat this as a full replacement of the `apps/` folder, not a
patch — several models changed shape (see "What changed" below).

## Why 4 apps now (not 5)

- **core** — global data (NAP, working hours, social links, header nav,
  redirects), **plus** what used to be a standalone `seo` app (SEO mixin,
  `PageSEO`, fallback utilities, template tags), **plus** the reusable
  `MediaAsset` image library, `IntegrationSettings` (analytics toggles),
  and `ContactSubmission` (lead log). Everything here is either truly
  global or is depended on by every other app — nothing in `core` depends
  back on `pages`, `services`, or `blog` (with one documented, deliberate
  exception — see `ContactSubmission.service_interest` in `core/models.py`).
- **pages** — homepage-only content: Hero, ClinicHistory (+ milestones),
  VideoMedia. No longer holds `MediaAsset` — see below.
- **services** — the service tree, now with a `has_dedicated_page` gate
  (see below) and FAQ.
- **blog** — scaffolded, not launched.

## What changed from the original Phase 1 pass

1. **The standalone `seo` app is gone.** `SEOFieldsMixin` moved to
   `core/seo_mixins.py`; `PageSEO` moved to `core/models.py`. A dedicated
   app bought no real decoupling for a single-site project — `services`,
   `pages`, and `blog` all depended on it anyway, so it was one extra app
   to migrate and import for no isolation benefit.
2. **`MediaAsset` moved from `pages` to `core`.** It needed to be
   referenced by `SEOFieldsMixin` (for `og_image`) and by `services`,
   `pages`, and `blog` alike — leaving it in `pages` would have forced
   `core` to import from `pages`, inverting the intended dependency
   direction. It also gained file-size validation and cached
   width/height (set on save, so responsive-image logic in Phase 2/5
   doesn't need to re-open the file per render).
3. **Every content image is now a ForeignKey to `MediaAsset`, not a raw
   `ImageField`.** This was the actual gap in the original pass: alt text
   was required on `MediaAsset`, but `Service.card_image`,
   `HeroContent.background_image`, `ClinicHistory.image`,
   `VideoMedia.poster_image`, and `Article.cover_image` were all raw
   `ImageField`s that bypassed that requirement entirely. Branding assets
   on `SiteSettings` (logo, favicon, default OG image) are deliberately
   **not** routed through `MediaAsset` — see the comment on `MediaAsset`
   in `core/models.py` for why that's a reasoned exception, not an
   oversight.
4. **`Service.has_dedicated_page` added.** Sub-services (e.g. High/Low
   Power Laser) default to rendering as an in-page section on their
   parent rather than getting their own thin URL — see the model
   docstring and Phase 0 §2b for the reasoning. Flip this per-row once a
   sub-service has genuinely distinct content or real keyword demand.
5. **New models in `core`:** `IntegrationSettings` (singleton, toggleable
   GTM/GA4/GSC/Meta Pixel IDs — nothing hardcoded in templates),
   `ContactSubmission` (lead log, DB-write-first so a failed email never
   loses a lead), and a `service_area` field on `SiteSettings` (feeds
   `areaServed` in local business schema).
6. **`core/seo_utils.py`** centralizes the SEO fallback chains (meta
   title/description/OG image/canonical) so both the admin "SEO
   completeness" badge and future template tags call the same functions
   instead of re-implementing the logic per view.
7. **`core/templatetags/seo_tags.py`** provides `{% seo_meta %}` (renders
   title/meta/canonical tags using the fallback chain) and
   `{% schema_local_business %}` (JSON-LD from `SiteSettings`, omitting
   any field that isn't set rather than publishing a hollow schema
   block). Kept as simple, self-contained tags — no dependency on Phase 2
   template partials that don't exist yet.

## Data flow into templates (Phase 2 preview — unchanged in spirit)

1. A context processor loads `SiteSettings`, `IntegrationSettings`,
   active `NavigationItem`s, active `SocialLink`s, and `WorkingHours` —
   available in every template.
2. The homepage view loads `HeroContent`, top-level
   `Service.objects.filter(parent=None, is_active=True)` with
   `sub_services` prefetched, `ClinicHistory` with `milestones`, and
   active `VideoMedia`.
3. Service detail views load a `Service` by slug plus its `sub_services`
   and `faqs`. Template logic branches on `sub_service.renders_as_section`
   to decide inline-section vs. its-own-page rendering — the exact same
   `service_detail` component either way (Phase 0 §12).
4. `{% seo_meta object=service %}` resolves per-page meta tags; for
   model-less pages (home, contact) it falls back through `PageSEO` then
   `SiteSettings` defaults.

## Migration-ready — suggested app order

```
apps.core
apps.pages
apps.services
apps.blog
```

`core` has zero dependency on the other three (aside from the one
documented, nullable `ContactSubmission.service_interest` FK, resolved
lazily by Django's app registry — not a circular Python import).

## requirements/base.txt (minimum for Phase 1)

```
Django>=5.0,<5.1
Pillow>=10.0
```

(PostgreSQL driver `psycopg[binary]` gets added in `requirements/production.txt`
in Phase 6; `django-ratelimit` gets added when the contact form view is
built in Phase 2/3.)

## Still outstanding

None from the previous review — this pass closes the `MediaAsset`
migration debt, the `seo` app merge, and the `has_dedicated_page` gate
that were flagged across §21/§22/§23 of the Phase 0 document. Phase 2 can
now be built against this model shape without expecting further changes
to it.
