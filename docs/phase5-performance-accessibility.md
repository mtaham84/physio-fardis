# Phase 5 — Performance, Accessibility, Core Web Vitals

What's implemented in code vs. what remains an operational/config task at
deploy time. Same split as `phase4-technical-seo.md` — code that ships
with the repo vs. checklist items that depend on the real server/domain.

## 1. Implemented this phase

- **WebP image delivery** — `MediaAsset.save()` (`apps/core/models.py`)
  now generates a WebP sibling of every uploaded image via Pillow
  (quality 82, method 6) alongside the original. New template tag
  `{% responsive_image %}` (`apps/core/templatetags/media_tags.py`)
  renders a `<picture><source type="image/webp">...<img>` pair so
  supporting browsers get the smaller WebP file and everything else
  falls back to the original format untouched — no dependency on the
  browser's `Accept` header or a CDN image service. GIFs are skipped
  (animation would be lost by re-encoding as a still WebP). Applied to
  every content image: service cards, hero, clinic history, video
  poster. `og:image`/Twitter Card meta tags (Phase 4) still point at the
  original `image` field, since those need universal format support.
- **Explicit width/height everywhere** — closes the two gaps that
  existed before this phase (hero background image, clinic-history
  image had neither); `{% responsive_image %}` always emits them from
  `MediaAsset.width`/`height` (cached at upload time since Phase 1) so
  every content image reserves its box before it loads. Prevents
  layout shift (CLS) on slow connections — the single biggest
  real-world CLS cause on content-heavy pages.
- **`fetchpriority="high"` on the hero image** — it's the page's LCP
  element; already had a matching `<link rel="preload">` in
  `base.html` since Phase 2, this closes the other half of that signal.
  Every other content image stays `loading="lazy"` (unchanged from
  Phase 2 for service cards; newly added to hero's siblings).
- **`decoding="async"`** — added to every image the new tag renders, so
  image decoding never blocks the main thread during scroll/interaction.
- **Skip link** — `<a href="#main-content" class="c-skip-link">` as the
  very first focusable element in `base.html`, visually hidden until
  keyboard-focused (`.c-skip-link` in `utilities.css`). `#main-content`
  already existed (Phase 2) but had no way to reach it without tabbing
  through the full header nav on every page. `tabindex="-1"` added to
  `<main>` so browsers that don't auto-focus non-focusable fragment
  targets still move focus correctly.
- **`aria-live="polite"` + `role="status"`** on the working-hours
  "open now / closed now" indicator (`working_hours.html`) — it's
  updated client-side by `main.js` after load; without this a screen
  reader user never learns the status changed from "در حال بارگذاری...".
- **Cache-busted static files in production** — `STORAGES["staticfiles"]`
  set to `ManifestStaticFilesStorage` in `config/settings/production.py`
  (production only; local dev is unaffected). `collectstatic` now emits
  content-hashed filenames (`main.<hash>.css`), which is what makes the
  Nginx `immutable` caching rule in §4 below *safe* — a new deploy gets
  a new filename, so there's no stale-cache class of bug to reason about.

## 2. Deliberately NOT implemented — and why

- **Responsive `srcset` with multiple width breakpoints** (e.g.
  400w/800w/1200w) — WebP re-encoding alone is the higher-value, lower-risk
  win for this content type (a handful of editorially-curated clinic/
  service photos, not a large photo-heavy gallery). Multi-width srcset
  needs a real resizing pipeline (django-imagekit or Pillow-based
  thumbnail generation at multiple sizes, stored and regenerated
  whenever the source changes) — worth adding once there's a real image
  library to profile, not speculatively now. `{% responsive_image %}`
  is deliberately structured so adding a `srcset=` attribute to the
  `<img>`/`<source>` later is additive, not a rewrite.
- **Self-hosting the Vazirmatn font** — `base.html` already does the
  two things that matter most at Google Fonts' own CDN
  (`rel="preconnect"` to both fonts hosts, `&display=swap` so text
  never goes invisible while the font loads). Self-hosting removes one
  DNS/TLS round-trip but adds a maintenance burden (manually updating
  font files on every Vazirmatn release). Worth revisiting only if a
  Lighthouse audit on the real production domain shows the Google
  Fonts round-trip as a measurable LCP contributor — not assumed here.
- **CSS/JS minification/bundling** — there's deliberately no Node build
  step in this project (Phase 0 §17: "keep JavaScript lightweight and
  purposeful," vanilla CSS/JS, no framework). `main.js` is 151 lines and
  `main.css` is 15 `@import`s of small, single-purpose files — the
  *number* of files matters more than minification here, and HTTP/2
  (assumed at the Nginx layer, see §4) makes many small parallel
  requests cheap. Whitespace/comment stripping would save a few KB
  after gzip/brotli (§4) already does the heavy lifting — not worth the
  added build-step complexity for what's left on the table. Revisit if
  a real Lighthouse run says otherwise.
- **Service worker / offline caching** — out of scope for a clinic
  brochure site; adds complexity (cache invalidation, update prompts)
  disproportionate to the benefit for a mostly-first-visit audience
  arriving from local search.

## 3. Performance audit plan (run against the real deployed site, not local dev)

1. Lighthouse (mobile, throttled) on: homepage, one service detail page,
   one page with the video block expanded.
2. Confirm the three Core Web Vitals individually, not just the composite
   score:
   - **LCP** — should resolve to the hero image. Verify the preload
     link (`base.html`) and `fetchpriority="high"` are both present in
     the rendered HTML, and that the hero image itself isn't
     oversized (a 4000px-wide upload displayed at 600px is still a
     large-CLS-safe, LCP-slow image — WebP re-encoding doesn't fix an
     oversized *source* resolution, only file size at that resolution).
   - **CLS** — should be ~0. Check the homepage under a fresh cache
     (no browser cache) since font swap (`display=swap`) and any
     `MediaAsset` row saved before this phase (no `width`/`height`
     cached — re-save it in admin to backfill) are the two realistic
     regression sources.
   - **INP** — click the service-card expand trigger and the mobile
     nav toggle a few times under throttling; both are plain
     `classList` toggles with no layout thrashing, so this should be
     comfortably under the 200ms "good" threshold already.
3. Check the request waterfall for render-blocking resources ahead of
   first paint — should be exactly: HTML, `main.css`, the Google Fonts
   CSS + font file. `main.js` is `defer`red (already, since Phase 2) so
   it never blocks.
4. Confirm gzip/brotli compression headers are present on `main.css`/
   `main.js`/HTML responses (Nginx config, §4) — this is usually the
   single biggest win available and is invisible unless specifically
   checked in response headers.

## 4. Caching strategy (Nginx — Phase 0 chose Nginx-serves-static, not Django/WhiteNoise)

```nginx
# Hashed static/*  (ManifestStaticFilesStorage, §1) — safe to cache
# "forever" because a new deploy always produces a new filename.
location /static/ {
    alias /path/to/clinic_project/staticfiles/;
    add_header Cache-Control "public, max-age=31536000, immutable";
    gzip_static on;   # serve pre-compressed .gz if present
    brotli_static on; # requires the ngx_brotli module
}

# User-uploaded media — filenames are NOT hashed (an admin can
# re-upload the same filename), so cache for a day and let the browser
# revalidate rather than assuming immutability.
location /media/ {
    alias /path/to/clinic_project/media/;
    add_header Cache-Control "public, max-age=86400";
}

# HTML itself: no explicit Cache-Control override needed — Django's
# default response headers are fine for server-rendered, DB-backed
# pages that change when the client edits content in Admin. Do NOT add
# a long max-age here, or content edits won't show up for returning
# visitors until the browser cache expires.
```

Enable `gzip`/`brotli` compression at the Nginx `http {}` block level for
`text/html`, `text/css`, `application/javascript`, and `application/json`
— covers the HTML/CSS/JS request-waterfall win from §3.4 without touching
Django at all, consistent with the Phase 0 decision to keep static/media
serving entirely at the Nginx layer.

## 5. Accessibility audit plan

1. Keyboard-only pass: Tab from a fresh page load — first stop should be
   the skip link (§1), second should land inside `#main-content` after
   activating it (bypassing the header entirely). Continue tabbing
   through the service cards, FAQ `<details>` (native, so this is
   free — Phase 4), and footer links; confirm the visible focus ring
   (`base.css`, existed since Phase 2) never disappears.
2. Screen reader pass (VoiceOver or NVDA) on: the service card
   expand/collapse (confirm `aria-expanded` is announced correctly —
   already wired since Phase 2), the working-hours status (§1's new
   `aria-live` region — confirm the "open now"/"closed now" change is
   actually announced, not just visually updated), and the video
   transcript toggle.
3. Automated pass (axe DevTools or Lighthouse's accessibility category)
   against the same three pages as the performance audit — catches
   contrast/labeling regressions a manual pass can miss.
4. Color contrast — the two body-text tokens
   (`--color-text-primary: #23262B`, `--color-text-secondary: #5B6169`)
   both clear WCAG AA (4.5:1) against `--color-bg`/`--color-surface`
   at normal text size; re-check this manually only if the tokens in
   `00-settings/tokens.css` change.
5. Forms — no live form exists yet (contact form is still a stub per
   the README's "modeled but not wired" list); an accessibility pass on
   it belongs in whichever phase actually builds the submission view,
   not here.

## 6. Asset loading strategy summary

| Asset | Strategy |
|---|---|
| Hero image | eager, `fetchpriority="high"`, preloaded in `<head>`, WebP + fallback |
| Service card / timeline / video poster images | `loading="lazy"`, WebP + fallback, explicit width/height |
| `main.css` | single blocking `<link>`, no render-blocking `@import` chains beyond what's already inside it |
| `main.js` | single `defer`red `<script>` |
| Google Fonts | `preconnect` + `display=swap`, not preloaded (dynamic URL, see §2) |
| Video embed (YouTube/Aparat) | never loaded until the poster's play button is clicked (existed since Phase 2 — already the correct "facade" pattern; nothing to change here) |
