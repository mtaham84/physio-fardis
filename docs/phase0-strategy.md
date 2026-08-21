# Phase 0 — Master Product Strategy
## Physiotherapy Clinic Website — Fardis, Iran

---

## 1. Architecture Decision

**Stack:** Django (server-rendered templates) + vanilla HTML/CSS/JS. No SPA framework — this is a content/marketing site, not an app; server-side rendering is best for SEO and speed.

**App split (Django apps) — revised:**
- `core` — site settings, header/footer, working hours, contact, social links, redirects, **and now SEO** (mixins, utilities, template tags, `PageSEO` model)
- `pages` — homepage sections, hero, clinic history, media library
- `services` — service categories, services, sub-services (laser therapy tree), FAQs
- `blog` (scaffolded now, populated later) — articles, categories, tags

**Revision — the dedicated `seo` app is cut.** A separate app is justified when SEO logic is genuinely large and reused across *many independent products/sites*, or when it owns its own complex domain (e.g. a redirect-mapping service, a rank-tracking integration, multi-tenant schema variants). None of that applies here: this is one site, with a handful of SEO fields, a mixin, a couple of template tags, and a sitemap. Splitting it into its own app buys **zero** real decoupling — `services`, `pages`, and `blog` all depend on it anyway — and costs an extra migration app, an extra import path, and one more place a junior dev (or future-you) has to remember to look.

*Trade-off, stated plainly:* a dedicated `seo` app scales better if this ever becomes a multi-site platform (e.g. templated for other clinics) where SEO logic needs to be a swappable, independently-versioned package. For a single production clinic site, that benefit is theoretical and the cost (indirection) is real today. **Decision: merge into `core`** as:
- `core/seo_mixins.py` → `SEOFieldsMixin` (abstract, inherited by `Service`, `Article`)
- `core/models.py` → adds `PageSEO` (for model-less pages: home, about, contact)
- `core/seo_utils.py` → fallback-resolution functions (see §4 below)
- `core/templatetags/seo_tags.py` → `{% seo_meta %}`, `{% schema_jsonld %}`

**Rendering approach (unchanged):** Django templates + template tags/context processors for global data (NAP, social links, working hours) so every template automatically has access without repeating queries.

**Language/i18n — revised, simplified for V1.** The earlier recommendation to add bilingual parallel fields to every model from day one was over-engineering for a Persian-only launch — it adds admin clutter and doubles content-entry effort for a need that doesn't exist yet. **V1 decision: plain Persian text fields, no language field, no parallel columns.** Two things are worth doing now *specifically because they cost nothing today but would be annoying to bolt on blind later*:
1. Keep `USE_I18N = True` and Persian as `LANGUAGE_CODE` in settings from the start — this is a one-line default, not a design commitment.
2. Don't hardcode Persian strings inside Python logic (validation messages, admin labels) — wrap them in Django's `gettext` (`_()`) even though only one `.po` file will ever exist for now. This is a habit, not an architecture.

Everything else — `django-modeltranslation`, per-field language variants, `/en/` URL prefixes — is **deliberately deferred**. `django-modeltranslation` in particular adds its fields to existing models via schema migration *without* requiring the base fields to have been "language-ready" in advance. Pre-building that complexity now would be paying interest on a loan you haven't taken out.

---

## 2. Page Map

- `/` — Homepage
- `/about/` — About / clinic history (can also live as homepage section + own page)
- `/services/` — Services index
- `/services/<slug>/` — Service detail (electrotherapy, mechanotherapy, manual-therapy, corrective-exercises)
- `/services/laser-therapy/` — Laser therapy page, **with High Power / Low Power as in-page sections (anchored, not separate URLs)** — see §Laser Therapy Content Strategy below for reasoning
- `/contact/` — Contact + map
- `/faq/` — Aggregated FAQ (optional, pulls from per-service FAQs)
- `/blog/` (future) — Article list + detail
- `/sitemap.xml`, `/robots.txt`

---

## 2b. Laser Therapy Content Strategy — Challenging the Original Assumption

The original plan gave High Power Laser and Low Power Laser their own dedicated pages by default. **That's a thin-content risk and should not be the default.**

Why: two sub-services under the same modality, aimed at the same audience, in the same city, will share most of their content — same equipment category, overlapping indications, similar benefit language. Unless there's real, distinct depth to write for each (distinct clinical indications, distinct protocols, distinct FAQs — realistically 400+ words of genuinely non-overlapping content each), splitting them into separate URLs creates two weak pages that:
- cannibalize each other for the same "laser therapy Fardis" search intent instead of consolidating ranking signal onto one strong page,
- read as padded/templated to both users and Google,
- double the SEO maintenance surface (two meta titles, two descriptions, two schema blocks) for content that isn't actually two ideas.

**Recommendation:** Laser Therapy ships as **one page** with High Power and Low Power as clearly headed, anchor-linked sections (`#high-power`, `#low-power`) — each still gets its own image, short description, and indications list, just not its own `<title>`/URL/meta description. This keeps the content model flexible (the `Service.parent` tree from Phase 1 is unchanged) but adds a simple gate:

- Add a boolean, e.g. `has_dedicated_page`, on sub-service rows. Default `False` → renders as an in-page section on the parent. If a client later has genuinely distinct, substantial content for a sub-service (or keyword research shows real distinct search volume for "high power laser therapy Fardis" specifically), flip it to `True` and the sub-service gets its own URL/detail page — no model or template rewrite, just a data + template-routing change.

This same gate should apply to *any* future sub-service, not just laser — it's the general rule: **default to consolidation, promote to a dedicated page only when the content and the keyword data both justify it.**

---

## 3. Content Model Outline (high-level — full models.py in Phase 1)

- **SiteSettings** (singleton): clinic name, NAP, default SEO, logo, favicon
- **WorkingHours**: day, open_time, close_time, is_closed
- **SocialLink**: platform, url, icon, order
- **HeroContent**: heading, subheading, image/video, CTA text/link
- **ServiceCategory / Service**: title, slug, icon, image, short_desc, is_active, order, **parent (self-FK, for sub-services), `has_dedicated_page` (bool, default False — see §2b)**
- **ServiceDetail** (or fields on Service): full body, benefits, indications, FAQs
- **ClinicHistory**: rich narrative block, founding info, milestones
- **VideoMedia**: title, video file/embed url, poster image, transcript, **caption** (for schema + accessibility)
- **MediaAsset** (revised): reusable image asset — `image`, `alt_text` (required), `caption`, dimensions/size validated on upload. **Revision:** every content model that displays an image (`Service.card_image`, `HeroContent.background_image`, etc.) should reference `MediaAsset` via FK rather than a raw `ImageField`. A raw `ImageField` on `Service` has no way to *require* alt text at the point of upload — only `MediaAsset` enforces it. Routing all images through one asset model closes that gap consistently instead of only in the library.
- **FAQ**: question, answer, FK to Service (nullable = general FAQ)
- **SEOFieldsMixin** (abstract, lives in `core`, no longer a separate app): meta_title, meta_description, og_image, canonical_url, noindex — inherited directly by `Service` / `Article`
- **PageSEO** (lives in `core`): path-keyed SEO metadata for model-less pages (home, about, contact)
- **Redirect**: old_path, new_path, status_code

---

## 4. SEO Strategy (summary — full plan in Phase 4)

- Local intent baked into content naturally (service pages, FAQ, footer), not stuffed into every heading.
- Sitemap generated dynamically from active Service/Article querysets.
- Image ALT text is a required field, not optional, at the model level (via `MediaAsset`, see §3).

**Revision — explicit fallback chains.** "DB-backed with a sane default" was too vague to actually prevent a client from publishing an incomplete page. Each SEO field now has a *defined, ordered* resolution chain, implemented once in `core/seo_utils.py` and reused everywhere (not duplicated per view):

| Field | Fallback order |
|---|---|
| `meta_title` | 1) page's own `meta_title` → 2) auto-generated `"{title} in Fardis \| {ClinicName}"` → 3) `SiteSettings.default_meta_title` |
| `meta_description` | 1) page's own `meta_description` → 2) auto-truncated (≤155 chars) from `short_description`/`intro` → 3) `SiteSettings.default_meta_description` |
| `og_image` | 1) page's own `og_image` → 2) page's own `card_image`/`hero_image` → 3) `SiteSettings.default_og_image` → 4) static logo |
| `canonical_url` | 1) explicit `canonical_url` if set → 2) auto-built absolute URL of the current path (query params stripped) |
| Schema NAP/geo fields | Sourced **only** from `SiteSettings` — never per-page overrides, so there is structurally no way for two pages to disagree on the clinic's address |

**Publish-safety, not just fallback.** A fallback chain still means a real title never gets *written*, just silently patched over. To close that: the `Service`/`Article` admin change-list gets a computed "SEO completeness" column (🟢 complete / 🟡 using fallback / 🔴 missing critical field like a title over 60 chars or an unpublishable schema gap) so the client sees the gap before publishing, not after. This is a `list_display` method, not a blocker on save — the client can still publish with a fallback (better than blocking them entirely), but they can no longer publish *unaware*.

- LocalBusiness + MedicalBusiness JSON-LD driven entirely by `SiteSettings` fields (unchanged — this was already correct: single source of truth for schema).

---

## 5. Component Breakdown (Phase 2 preview)

- Sticky header w/ logo + nav + CTA button
- Hero (image/video background, heading, CTA)
- Service cards grid (icon, image, title, short desc, "view details" expand/link)
- Laser therapy sub-panel (nested cards or accordion)
- Clinic history section (timeline or narrative + image)
- Video section (self-hosted or embed, lazy-loaded)
- Working hours widget (auto-highlights "open now")
- Footer (social, quick links, NAP, map snippet)

---

## 6. Admin Editing Strategy

- Singleton pattern for `SiteSettings` (no add/delete permissions, one row only).
- Inlines for WorkingHours, SocialLinks, FAQs, LaserSubServices under their parent.
- `list_display`, `search_fields`, `list_filter`, `ordering` on every model with >5 rows.
- `prepopulated_fields` for slug generation.
- Fieldsets grouping "Content" vs "SEO" vs "Media" so a non-technical client isn't overwhelmed.

---

## 6b. Media & Accessibility Strategy (expanded)

The original plan only said "alt text required." That's necessary but not sufficient for a medical site where accessibility and SEO both hinge on media handling. Full strategy:

- **Required ALT text** — enforced at the `MediaAsset` model level (§3), not just an admin convention.
- **Image validation** — custom validators reject uploads outside sane bounds (e.g. max 8MB, min 600px width for hero/card images) so the client can't accidentally upload a 40MB phone photo that tanks LCP.
- **Responsive images** — generate 2–3 size variants per upload (e.g. via `django-imagekit` or `easy-thumbnails`) and serve with `srcset`/`sizes`, so mobile doesn't download the desktop-hero-sized file.
- **WebP + AVIF** — serve via `<picture>` with AVIF → WebP → JPEG fallback, generated at upload time alongside the responsive variants. This is a real Core Web Vitals win for image-heavy sections (services grid, hero) and costs nothing at request time since it's pre-generated.
- **Lazy loading** — native `loading="lazy"` on every below-the-fold image/video; hero image (LCP element) is explicitly *excluded* from lazy-loading and preloaded instead.
- **Video** — poster image (already modeled), transcript (already modeled, now also exposed as a visible, collapsible "Transcript" toggle near the video — not just hidden schema text, since a hidden-only transcript helps schema but not an actual screen-reader or hard-of-hearing user), and a `caption` field added to `VideoMedia` for burned-in or WebVTT captions.

## 6c. Local SEO & Google Business Profile Readiness (expanded)

The original plan mentioned LocalBusiness schema and Maps embed but wasn't a full GBP-alignment strategy. Expanded:

- **NAP consistency** — `SiteSettings` remains the single DB source, but add a documented "canonical NAP text block" (exact phone formatting, exact address spelling) that gets copy-pasted verbatim into the Google Business Profile listing and any citation sites — inconsistent formatting across listings (not just wrong data) hurts local ranking.
- **Editable clinic info, hours, geo** — already modeled (`SiteSettings`, `WorkingHours`, `latitude`/`longitude`). No change needed.
- **Embedded Google Maps** — keep, but add a separate **"Get Directions" link** built from `latitude`/`longitude` (`https://www.google.com/maps/dir/?api=1&destination={lat},{lng}`) rather than relying on the embed alone — this is what actually drives the one-tap "navigate here" action GBP visitors expect.
- **LocalBusiness + MedicalBusiness schema** — unchanged, sourced from `SiteSettings` (§4).
- **Service area** — add a `service_area` text/array field to `SiteSettings` (e.g. "Fardis, Karaj, Mehrshahr") used in schema's `areaServed` — this supports discovery in the Local Pack for nearby neighborhoods without creating separate location pages for each.
- **Review readiness** — do **not** embed fabricated or hand-picked testimonials as if they were schema-marked reviews (Google guideline risk). Instead: a CTA linking to the clinic's actual Google review link, and optionally a live Google Places API–sourced review widget in a later phase. Fake `Review`/`AggregateRating` schema is explicitly out of scope — it's a policy violation risk, not a shortcut.
- **Driving directions support** — covered above.
- **Location landing page strategy — not needed.** This is a single-location clinic. A dedicated "location page" separate from the homepage/contact page would just duplicate NAP content and create near-duplicate-content risk for no ranking benefit. **Only revisit this if the clinic opens a second physical branch** — at that point each branch gets its own location page with its own NAP/schema, and the current single-branch assumption in `SiteSettings` would need to become a `Location` model (see §7 below).

---

## 7. Folder Structure

```
clinic_project/
├── manage.py
├── config/                  # settings, urls, wsgi/asgi
│   ├── settings/
│   │   ├── base.py
│   │   ├── local.py
│   │   └── production.py
├── apps/
│   ├── core/         # settings, NAP, nav, redirects, SEO mixins/utils/models
│   ├── pages/
│   ├── services/
│   └── blog/         # scaffolded; also home for future landing pages (see §7)
├── templates/
│   ├── base.html
│   ├── includes/
│   └── pages/
├── static/
│   ├── css/
│   ├── js/
│   └── img/
├── media/
└── requirements/
    ├── base.txt
    ├── local.txt
    └── production.txt
```

---

## 8. Deployment Plan (preview — full detail in Phase 6)

SQLite locally → PostgreSQL in production. Gunicorn + Nginx. Static via `collectstatic` + Nginx serve (or whitenoise as fallback). Media on disk initially; S3-compatible storage if the client's media grows.

---

## 9. Risk List (revised)

| Risk | Mitigation |
|---|---|
| Client edits break layout (huge images, no alt text) | Validators + required alt text via `MediaAsset` (§6b) |
| Laser therapy (or future sub-services) shipped as thin dedicated pages | Default to in-page sections; gate dedicated pages behind `has_dedicated_page` + real content/keyword justification (§2b) |
| SEO regressions from client edits | Explicit fallback chains + visible "SEO completeness" indicator in admin, not just a silent default (§4) |
| Second physical branch opens later | `SiteSettings` singleton assumption breaks — plan is to promote it to a `Location` model at that point, not before (§6c, §7) |
| Blog/marketing pages scope creep | `blog` app scaffolded but gated; landing-page model (§7) also scaffolded-only until a campaign actually needs it |
| Premature abstraction (separate `seo` app, bilingual fields) | Removed in this revision — simplicity now, documented upgrade path later |

---

## 7b. Future-Proofing (2–3 year horizon)

Reviewing the architecture again, specifically for what gets painful later if ignored now:

- **Second location risk.** `SiteSettings` is designed as a singleton assuming one clinic address. If a second branch ever opens, this needs to become a `Location` model (NAP + hours + geo per location) with `SiteSettings` holding only brand-level defaults. Not needed now — but worth naming explicitly so nobody "temporarily" hacks a second address into the singleton later.
- **Landing pages for campaigns.** Marketing will eventually want a one-off page (a seasonal promo, a referral campaign) that doesn't fit `Service` or `Article`. Rather than build a page-builder now (over-engineering for today), scaffold a minimal `LandingPage` model alongside `blog` — title, slug, a single flexible `body` field, its own SEO fields — good enough for 90% of campaign asks without inventing a block-based CMS nobody needs yet.
- **Blog → topical SEO clusters.** When the blog activates, add a `tags` M2M and "related articles by category/tag" now rather than later — this is cheap today and expensive to retrofit once dozens of articles exist without any cross-linking structure.
- **Admin usability at scale.** `order` fields as manual integers work fine at 5–10 services; once services + FAQs + articles + landing pages are all in play, manual reordering gets tedious. Worth budgeting for `django-admin-sortable2` (drag-to-reorder) rather than leaving it as a plain integer field indefinitely.
- **Reusable components, not one-off templates.** Service cards, FAQ accordions, and CTA blocks should be built once as includable template partials (Phase 2) so a future landing page or blog post can reuse them instead of a developer copy-pasting markup.
- **SEO field flexibility.** `SEOFieldsMixin` fields are plain `CharField`/`URLField` — deliberately not over-typed — so adding `hreflang` or structured "primary keyword" fields later is an additive migration, not a rewrite.

---

## 11. Design System

**Design philosophy:** premium-calm, not premium-cold. The failure mode for a "medical + modern" brief is defaulting to sterile blue-on-white that reads like every other clinic template. The intended feel is closer to a boutique wellness brand that happens to be clinically credible: warm neutrals, one confident accent color used sparingly (not a rainbow of "friendly" pastel icons), generous whitespace, and restraint in motion. Nothing should feel decorative for its own sake — this is a direct extension of the Core UX Principles (§20) below, not a separate mandate.

**Color tokens** (CSS custom properties, defined once at `:root`):
```css
--color-bg: #FAF8F5;          /* warm off-white, not stark #FFF */
--color-surface: #FFFFFF;
--color-text-primary: #23262B; /* near-black, not pure #000 */
--color-text-secondary: #5B6169;
--color-primary: #0F5C56;      /* deep teal — medical + calm, not generic Bootstrap blue */
--color-primary-hover: #0B4742;
--color-accent: #C79A4B;       /* muted gold — used ONLY for CTA emphasis, never decoration */
--color-border: #E4E0D9;
--color-success: #2E7D5B;
--color-danger: #B3403A;
```
The rule that matters more than the exact hex values: **one primary, one accent, used consistently** — not a palette of five "brand colors" that all compete for attention.

**Typography:** a single humanist sans that covers Persian + Latin well (e.g. Vazirmatn, which has a proper Latin companion) rather than pairing a Farsi webfont with an unrelated Latin one — mismatched pairs are a common tell of a non-premium bilingual-adjacent site even when V1 is Persian-only (Latin still appears in phone numbers, emails, "2026"). Type scale (1.25 ratio, rem-based):

| Token | Mobile | Desktop | Weight |
|---|---|---|---|
| `--text-h1` | 32px/1.2 | 48px/1.15 | 700 |
| `--text-h2` | 26px/1.25 | 36px/1.2 | 600 |
| `--text-h3` | 20px/1.3 | 24px/1.3 | 600 |
| `--text-body` | 16px/1.6 | 17px/1.6 | 400 |
| `--text-small` | 14px/1.5 | 14px/1.5 | 400 |

**Spacing (8px grid):** `--space-1: 4px` (the one deliberate half-step, for icon-to-label gaps) → `--space-2: 8px` → `--space-3: 16px` → `--space-4: 24px` → `--space-6: 32px` → `--space-8: 48px` → `--space-12: 64px` → `--space-16: 96px`. Section vertical rhythm: 64px mobile, 96–128px desktop between major homepage sections — this is what actually produces the "premium, not cluttered" feel; it's spacing discipline more than any single visual choice.

**Border radius:** `--radius-sm: 6px` (inputs, small buttons) · `--radius-md: 12px` (cards) · `--radius-lg: 20px` (hero panels, modals) · `--radius-full: 999px` (pills, avatars). Moderate, not sharp (cold) and not overly rounded (playful/consumer-app) — sits deliberately between those two.

**Shadows:** soft, neutral-tinted (never pure black) at low opacity — `--shadow-sm` for resting cards, `--shadow-md` on hover, `--shadow-lg` for elevated overlays only. Shadows here signal depth for interaction, not decoration — a card that never gets interacted with (e.g. a static stat block) doesn't need one.

**Iconography:** one icon set only (Lucide or Phosphor, line-style, consistent 1.5–2px stroke, 24px grid). Line icons read calmer/more clinical than filled icons; mixing icon sets is another common non-premium tell.

**Buttons:** `primary` (solid `--color-primary`, white text), `secondary` (outline, `--color-primary` text/border), `ghost` (text-only, for tertiary actions), each with a visible focus-ring state (accessibility, not optional) and `sm`/`md`/`lg` sizes. No more than one `primary` button visible per viewport — a page with five competing "primary" CTAs undermines all of them.

**Forms, cards, containers, grid:** label-above inputs with visible focus states and RTL-correct alignment; cards use a fixed internal padding scale (`--space-4`/`--space-6`) and locked image aspect ratios (no layout jump when an image loads — ties to CLS in §16); container max-width 1280px with 16px mobile / 32px desktop gutters; 4-column mobile / 12-column desktop grid.

**Breakpoints:** `<640px` mobile · `640–1024px` tablet · `1024–1440px` desktop · `1440px+` wide.

---

## 12. Component Library

Every repeated UI element is a Django template include under `templates/includes/`, each documented with the context variables it expects (so a component is reusable via `{% include "includes/service_card.html" with service=item %}`, not copy-pasted with values hardcoded in).

**Build now:** header, navigation, hero, CTA button/block, service card, expandable service detail, laser-therapy subsection (see note below), timeline (clinic history milestones), gallery, video block, FAQ accordion, section header, working-hours card, contact card, breadcrumb, footer, social links, map section.

**A structural note tying back to §2b:** the "laser therapy subsection" is not a special component — it's the *same* service-detail component used for a full service page, just rendered inline without its own `<title>`/route. This means promoting a sub-service to a dedicated page later (per the `has_dedicated_page` gate) requires **zero new component work** — only a routing change. If this were built as a bespoke "laser subsection" component instead, promoting it later would mean rebuilding it to match the full-page component — exactly the kind of throwaway work good component architecture avoids.

**Build sparingly, only where a real use exists today:** empty/error/loading states. For a mostly static, server-rendered marketing site there's exactly one place these earn their cost right now — the contact form (submitting/success/error). Building generic empty/error/loading components for pages that don't have dynamic states yet (e.g. an "empty state" for a service grid that always has content) is speculative work with no current payoff; the pattern is documented so it's trivial to add when the blog or a future search feature actually needs it.

**Identified for future versions, deliberately not built yet:**
- **Doctor/Practitioner Card** — blocked on a `Practitioner` model not yet in scope; building the card before the data model exists risks designing around placeholder content.
- **Testimonial Card** — only ever populated with genuine reviews (ties to the no-fake-reviews stance in §Local SEO); building the component now doesn't unblock anything since there's no legitimate content source yet.
- **Statistics Counter** — only if the client can honestly provide a number (years operating, patients treated); this is a content/data question before it's a component question.
- **Blog Card** — trivial once the blog activates; reuses the existing card CSS component, just repointed at `Article`.
- **Landing Page Blocks** — ties directly to the `LandingPage` model scaffolded in §7b; same reasoning — no point building presentational blocks for a content model with zero real campaigns behind it yet.

---

## 13. CSS Architecture

**Comparing BEM, CUBE CSS, and ITCSS — and why none of them alone is the right answer.** They solve different problems and the common mistake is picking one as if the others were competitors:
- **BEM** gives naming discipline (`.block__element--modifier`) — great for components, says nothing about *file/layer organization* or utility classes.
- **ITCSS** gives layer *ordering* (settings → tools → generic → elements → objects → components → utilities, increasing specificity) — solves "why is my CSS fighting itself," says nothing about naming.
- **CUBE CSS** gives a *mental model* (Composition, Utility, Block, Exception) for deciding where a given style belongs — closer to a philosophy than a file structure.

**Decision: use all three, each for what it's actually good at**, rather than force a single-label choice that leaves a gap:
- **ITCSS as the file/folder structure** — this maps cleanly onto a Django project since each layer becomes its own file included in a fixed order (`static/css/00-settings/`, `01-tools/`, `02-generic/`, `03-elements/`, `04-objects/`, `05-components/`, `06-utilities/`), so specificity conflicts (the single most common reason server-rendered CSS rots into `!important` soup over 2–3 years) can't happen by construction.
- **CUBE's thinking model for where new styles go** — "is this composition (layout), a utility (single-property helper), a block (component), or an exception (one-off override)?" is a fast, teachable decision rule for whoever touches this CSS after launch, including future-you.
- **BEM-style naming only at the component (Block) layer** — `.service-card`, `.service-card__title`, `.service-card--featured` — because each Block maps 1:1 to a Django include (§12); the naming convention and the component architecture reinforce each other.

**Why this fits a Django server-rendered project specifically:** there's no component-scoped CSS (no CSS Modules/Shadow DOM/styled-components) available, so global-namespace collisions are the real risk over a multi-year lifespan — ITCSS's ordering discipline is the direct mitigation for that risk, more so than it would matter in a framework with automatic style scoping.

**CSS Variables:** every token from §11 (color, spacing, radius, shadow, type scale) lives as a custom property at `:root` — consumed identically by hand-written CSS and any inline style that needs a token. No Sass/LESS variable layer is needed; native CSS custom properties are sufficient for this project's scale, and skipping a Sass build step is one less toolchain to maintain for a small-to-medium marketing site (a light bundler/minifier is enough, introduced in Phase 5).

---

## 14. Security Architecture

**Split cleanly between Django and Nginx — each layer should only own what it's actually positioned to enforce:**

| Concern | Owner | Notes |
|---|---|---|
| CSRF | Django | `CsrfViewMiddleware` + `{% csrf_token %}` on the contact form; nothing extra needed |
| XSS | Django | Template auto-escaping by default; **never** use `|safe` on any client-submitted or admin-free-text field without sanitizing (e.g. `bleach`) first |
| CSP | Nginx (preferred) or `django-csp` | Explicit allowlist only — self + named CDN/analytics/maps domains, no wildcards |
| HSTS | Nginx | Enabled only after HTTPS is confirmed stable across all subdomains; `preload` flag added later, not on day one (hard to reverse) |
| Referrer-Policy | Nginx | `strict-origin-when-cross-origin` |
| Permissions-Policy | Nginx | Deny camera/microphone/geolocation outright — "get directions" uses static lat/long (§Local SEO), never the browser geolocation API, so nothing legitimate needs these |
| Secure cookies | Django | `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SESSION_COOKIE_HTTPONLY`, `SameSite=Lax` |
| Session security | Django | Short session timeout for `/admin/`; `SESSION_EXPIRE_AT_BROWSER_CLOSE` for admin sessions specifically |
| Admin protection | Django + Nginx | Non-default admin URL; login throttling (`django-axes`); optionally IP-allowlist `/admin/` at the Nginx layer if the client's team has stable IPs |
| Upload/MIME validation | Django | Validate actual file content (Pillow open/verify), not just the extension; reject mismatches |
| File size validation | Django (already specified in §6b) | Enforced at model `clean()`, not just a frontend hint |
| Safe media handling | Nginx + Django | Re-encode images on upload (strips any malicious payload disguised as image data — also serves the compression goal in §18); Nginx serves `/media/` with `X-Content-Type-Options: nosniff` and no script execution permitted in that path |

The general principle: **Nginx owns HTTP-layer headers and static/media serving hardening; Django owns anything that requires application logic or database context** (CSRF tokens, session state, per-upload validation). Neither layer should try to do the other's job — e.g. don't rely on a Django middleware to set HSTS when Nginx is already terminating TLS and can do it once, correctly, for every response including ones Django never touches.

---
- Service tree (self-FK) correctly avoids hardcoding the Laser Therapy special case — this holds up well under the added scrutiny.
- Fallback-based SEO with a visible completeness signal, rather than silent defaults, is a genuinely production-grade safeguard most agency builds skip.
- Deferring i18n and dropping the standalone `seo` app both correct real over-engineering in the original plan — simpler is more maintainable here, not less capable.

**Weaknesses (in the original plan, now corrected)**
- The original SEO app split and bilingual-by-default stance were premature abstractions with no near-term payoff — addressed above.
- The original plan risked thin content on laser sub-pages without any content/keyword gate — addressed via `has_dedicated_page`.
- The original media strategy said "alt text required" but didn't enforce it uniformly (raw `ImageField`s bypassed it) — addressed via routing content images through `MediaAsset`.

**Remaining risks worth naming, not solving now**
- `MediaAsset`-via-FK is a bigger Phase 1 model change than it sounds — every `ImageField` on `Service`/`HeroContent`/etc. becomes a FK. This should be applied *before* Phase 2 templates are built against the models, not after — worth revisiting the already-delivered Phase 1 code before continuing.
- No fake reviews / schema is a hard line — make sure this is understood by whoever manages the GBP listing later, since the temptation to "just add testimonials with star schema" is common and is a guideline violation.

**Suggested next step:** given the `MediaAsset` and `has_dedicated_page` changes touch models already delivered in Phase 1, revisit those files before moving to Phase 2 templates, so templates aren't built against a model shape that's about to change.

**Final architecture score: 8.5/10** — production-grade and appropriately scoped for a single-location clinic site, with a clear, cheap upgrade path for i18n, a second location, and campaign landing pages if/when they're actually needed. The half-point held back is entirely the `MediaAsset` migration debt called out above — real, but small and known.

---

## 15. Analytics & Tracking

**Architecture: one injection point, not four hardcoded snippets.** Add a small `IntegrationSettings` singleton in `core` (same pattern as `SiteSettings`) with fields: `gtm_container_id`, `ga4_measurement_id`, `gsc_verification_meta`, `meta_pixel_id` — each paired with its own `is_enabled` toggle. The base template checks these and renders (or doesn't) accordingly, with no template edit required to turn a tool on/off.

**Recommendation: load everything through Google Tag Manager as the single script tag**, and configure GA4 + Meta Pixel as tags *inside* GTM rather than hardcoding separate `<script>` blocks for each. This isn't just tidier — it means the client's marketing person can add, pause, or reconfigure tracking tools through the GTM interface directly, without ever needing a template change or a deploy for the *next* tool they want to add. GSC verification is handled via DNS TXT record where possible (simpler long-term than a meta tag that has to survive template refactors), with the meta-tag field kept as a fallback.

**Performance interaction:** all tracking scripts load `async`/`defer` and never block first paint — a direct dependency of the Performance Budget (§17), not a separate concern; a slow-loading analytics tag that delays LCP defeats its own purpose (bad data from bounced visitors).

---

## 16. Contact & Lead Management

**Model: `ContactSubmission`** — `name`, `phone`, `email`, `message`, `service_interest` (FK to `Service`, nullable), `created_at`, `ip_address`, `user_agent`, `is_spam` (bool), `status` (`new` / `contacted` / `closed`), `notes` (free text). Deliberately a lightweight lead log, not a CRM — the `status`/`notes` fields make it exportable and API-ready if a real CRM integration is scoped later, without a schema change at that point.

**Storage-first, notification-second.** The submission is saved to the database *before* any email send is attempted — a slow or failing SMTP server must never cost the clinic a lead. Email notification is a best-effort side effect, not the source of truth.

**Spam protection, layered by cost:**
1. Honeypot field (invisible to humans, filled by naive bots) — free, catches most automated spam.
2. Rate limiting by IP (`django-ratelimit`, e.g. 5 submissions/hour) — cheap, catches scripted abuse.
3. A visible challenge (hCaptcha/Turnstile) — held in reserve, added post-launch **only if 1–2 prove insufficient**. Shipping a CAPTCHA on day one for a low-traffic local clinic site adds friction to genuine leads for a problem that may never materialize.

**Validation:** server-side format checks on phone/email, required-field checks, message length caps.

**UX:** AJAX submit with inline success/error feedback (reuses the loading/success/error component from §12), with a working no-JS fallback (standard POST + redirect with a flash message) — a broken contact form on a conversion-critical page is one of the costlier failure modes on the whole site.

---

## 17. Performance Budget

| Metric | Target |
|---|---|
| Largest Contentful Paint (LCP) | < 2.5s (mobile, throttled 4G) |
| Interaction to Next Paint (INP) | < 200ms |
| Cumulative Layout Shift (CLS) | < 0.1 |
| Time to First Byte (TTFB) | < 600ms (production, cached) |
| Lighthouse — Performance | ≥ 90 (mobile) |
| Lighthouse — Accessibility | ≥ 95 |
| Lighthouse — Best Practices | ≥ 95 |
| Lighthouse — SEO | ≥ 95 |
| Homepage total transferred weight | < 1.5MB (first load, incl. images) |
| CSS total | < 100KB uncompressed / ≤ 50KB gzip |
| JS total | < 70KB gzip — no framework runtime, vanilla only |
| Hero/LCP image (post AVIF/WebP) | < 200KB |
| Card images (post AVIF/WebP) | < 80KB |

These are the numbers Phase 5 gets audited against — stated now so no later decision (a heavy animation library, an unoptimized embed) gets approved without checking it against a real budget first.

---

## 18. Image & Media Pipeline (expanded — builds on §6b)

Three additions specifically for perceived performance and caching, beyond the responsive/WebP/AVIF/lazy-loading strategy already established in §6b:

- **Blur placeholders (LQIP):** a tiny base64 low-quality placeholder generated once at upload time, inlined in the HTML and swapped for the full image on load — prevents jarring pop-in at effectively zero runtime cost.
- **Preload strategy — narrow, not broad:** only the single LCP element (hero image) gets `<link rel="preload">`. Preloading multiple images just moves contention earlier instead of removing it.
- **Cache strategy:** hashed/versioned filenames get `Cache-Control: public, max-age=31536000, immutable`; Nginx serves `/media/` and `/static/` directly, bypassing Django for cache hits.

Resizing targets match the actual grid breakpoints (480/768/1200/1600px, §11) rather than arbitrary sizes, so no generated variant goes unused.

---

## 19. Django Admin Dashboard

A single custom admin index (override of `admin/index.html` with a few extra querysets — **not** a new app) surfacing:

- **SEO completeness** — count relying on fallback rather than their own title/description (§4, aggregated).
- **Missing ALT text** — should stay at zero given model-level enforcement; useful during bulk imports.
- **Recently updated content** — last 10 changes via Django's built-in `LogEntry` (no new tracking model).
- **Media usage** — library size, flagged near hosting storage limits.
- **Contact requests** — count of `status=new` submissions, linked to the filtered changelist.
- **Draft content** — count of `is_active=False` services/articles not yet published.
- **Content freshness** (in place of a "future reminders" task system) — content untouched for 12+ months surfaced as a nudge. A full task/reminder system is out of scope for a marketing site; freshness nudges achieve the same practical goal while also supporting SEO, since freshness is itself a ranking signal.

---

## 20. Core UX Principles

Not a separate mandate — each is already load-bearing in a decision made above, stated explicitly so nothing built later contradicts it by accident:

- **Usability over decoration** — §11 specifies one accent color and moderate radii precisely to keep decoration from competing with clarity.
- **Every animation must have a purpose; never trade performance for effects** — enforced structurally by the Performance Budget (§17), not left to taste.
- **Accessibility is mandatory, not a checklist pass** — why alt text is enforced at the model level (§3/§6b) rather than an admin reminder.
- **Trust and conversion outrank decoration** — the no-fake-reviews stance and the single-primary-CTA-per-viewport rule (§11) both come directly from this.
- **Mobile has equal priority to desktop** — every breakpoint and performance target above is mobile-first, not desktop-then-adapted.
- **Reduce cognitive load; avoid unnecessary interaction** — the direct reasoning behind *not* building empty/error/loading components speculatively (§12), and behind consolidating Laser Therapy into one page instead of two (§2b).

---

## 21. Scalability Review — Challenging Every Decision Again

- **Possible over-engineering:** the `blog`/`LandingPage` scaffolds are schema-only with no live admin exposure until enabled, so the cost is close to zero — but "close to zero" isn't zero. Recommendation: keep them in the *codebase* but not in `INSTALLED_APPS`/migrated until actually needed, rather than shipping unused tables in production from day one.
- **Possible under-engineering:** none newly identified this pass — contact spam protection, media validation, and SEO fallbacks (previous review) already close the gaps that existed.
- **Unnecessary abstractions — a real risk, not previously flagged:** `SEOFieldsMixin` + `PageSEO` is two mechanisms for the same underlying idea. Without a clear rule, a future developer adding a third content type might invent a *third* pattern instead of picking one of the existing two. **Action: document explicitly — "any new page-like model inherits `SEOFieldsMixin`; only genuinely model-less URLs use `PageSEO`."** This is a documentation fix, not a code change, but it's the kind of thing that prevents real drift over 2–3 years.
- **Missing abstraction, named but not built:** there's no mechanism for the client to reorder or toggle homepage *sections* themselves (hero, services, history, video, hours are fixed template order). Not needed at launch — but if this becomes a real ask, it's a small `HomepageSection` ordering model, not a redesign.
- **Future maintenance risks:** analytics ID rotation when accounts change hands; the previously-flagged `MediaAsset`-via-FK migration debt (still outstanding — see Panel Review below); font licensing is a non-issue (Vazirmatn is open-source).

---

## 22. Final Architecture Review — Expert Panel

**Senior Django Architect:** The service tree, singleton pattern, and `SEOFieldsMixin`/`PageSEO` split are sound Django idioms, not exotic. The one real outstanding debt is architectural, not stylistic: the `MediaAsset`-via-FK change flagged in the previous review still hasn't been applied to the Phase 1 code — every content `ImageField` needs to become a FK before Phase 2 templates are built against it. *Recommendation: apply that migration before writing a single homepage template.*

**Senior Product Architect:** Scope discipline is the standout strength here — blog, landing pages, and dedicated laser sub-pages are all deliberately gated behind real demand rather than built speculatively. The contact/lead model is appropriately minimal for a single-clinic site while staying exportable if a CRM integration is scoped later. No scope concerns.

**Senior Technical SEO Engineer:** The fallback-chain approach to meta fields plus a visible admin completeness signal is genuinely above what most agency builds do. The Laser Therapy consolidation (§2b) is the correct SEO call — thin, cannibalizing sub-pages are a common and avoidable mistake. One gap: the no-fake-reviews stance needs to be a *written* policy the client signs off on, not just an architecture note, since the temptation to add fabricated `Review` schema post-launch is real and the violation risk is Google-side, not just ethical.

**Senior UX Designer:** The design system avoids the two failure modes it needed to avoid — generic-Bootstrap-cold and over-decorated-consumer-app. Tying every UX principle (§20) back to a concrete architectural decision, rather than leaving them as aspirational bullet points, is what makes them likely to actually survive contact with a real deadline. Minor note: the "one primary CTA per viewport" rule needs to be enforced in the homepage wireframe review (Phase 2), not just stated here, or it will quietly erode.

**Senior DevOps Engineer:** Nginx/Django security responsibilities are correctly separated, and the caching/media-serving strategy (bypass Django for static/media hits) is right for this scale. No orchestration complexity (no Celery/queue) is a correct simplicity call for a site this size — email-on-submit with DB-write-first is the right amount of infrastructure, not less, not more.

**Senior Security Engineer:** CSRF/XSS/cookie handling are standard Django defaults done correctly, not novel. The upload re-encode-on-save step (stripping potential payloads from image data) is a genuinely good catch that a lot of builds skip. HSTS `preload` correctly deferred until HTTPS stability is proven — enabling preload prematurely is a common, hard-to-reverse mistake. No objections.

### Scores

| Category | Score | Why not higher |
|---|---|---|
| Architecture | 8.5/10 | Sound and appropriately scoped; the outstanding `MediaAsset` migration debt keeps it from a 9 |
| Production readiness | 8/10 | Security, performance budget, and lead-capture reliability are all real, production-grade decisions — not yet *built and tested*, which is what the remaining point represents |
| Maintainability | 8.5/10 | ITCSS/CUBE/BEM layering, component reuse, and the explicit `SEOFieldsMixin`-vs-`PageSEO` rule all target 2–3 year maintainability directly; the un-migrated `MediaAsset` change is the one loose thread |
| SEO readiness | 9/10 | Fallback chains, thin-content discipline on Laser Therapy, and schema sourced from one place are all strong; held back from a 10 only because none of it is live/measured yet |
| Security | 8/10 | Correct defaults and correct Django/Nginx split; no penetration testing or real-world hardening has happened yet, which any honest pre-launch score has to reflect |
| Scalability | 8/10 | Second-location and homepage-reordering gaps are named and small; nothing here would require a rewrite if the clinic's ambitions grow moderately over 2–3 years |

**Overall: this is a plan a senior panel would approve to start building** — with the explicit condition that the `MediaAsset` migration gets applied to Phase 1 before Phase 2 templates are written against the current model shape.

---

## 23. Phase Order (confirmed)

0. Strategy (this doc) → 1. Backend/models/admin *(needs the `MediaAsset` revisit flagged in §22 before continuing)* → 2. Homepage UI *(now backed by the Design System §11, Component Library §12, and CSS Architecture §13)* → 3. Service page copy → 4. SEO/schema → 5. Performance/accessibility *(audited against the Performance Budget in §17)* → 6. Deployment/security *(implements §14)* → 7. QA/launch review

**Recommendation:** apply the Phase 1 model revisit (merge `seo` into `core`, add `has_dedicated_page`, route images through `MediaAsset`) before starting Phase 2 — Phase 2 now has a full design system and component spec to build against, so it's worth going into it with the model layer settled first.
