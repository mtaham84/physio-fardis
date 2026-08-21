# Physiotherapy Clinic Website — کلینیک فیزیوتراپی (فردیس)

Django, server-rendered, Persian (RTL), no frontend framework. This is the
full project so far: Phase 0 (architecture/strategy), Phase 1 (backend:
models/admin), Phase 2 (frontend: homepage templates/CSS/JS), Phase 3
(service detail pages/copy), Phase 4 (technical/local SEO), Phase 5
(performance/accessibility), Phase 6 (deployment/security). See
`docs/phase0-strategy.md` for the full reasoning behind every decision
below — this README is just the "how do I run it" layer on top of that.

## Structure

```
clinic_project/
├── manage.py
├── config/
│   ├── settings/{base,local,production}.py
│   ├── urls.py, wsgi.py, asgi.py
├── apps/
│   ├── core/       # NAP/settings, nav, SEO, MediaAsset, contact leads, analytics toggles
│   ├── pages/      # Hero, ClinicHistory, VideoMedia, homepage view
│   ├── services/   # Service tree (incl. laser therapy sub-services), FAQ
│   └── blog/       # scaffolded, not launched
├── templates/
│   ├── base.html
│   ├── includes/   # header, hero, service_card, service_detail, timeline, video_block, working_hours, footer, section_header
│   └── pages/home.html
├── static/css/     # ITCSS layers (00-settings → 06-utilities)
├── static/js/main.js
├── media/          # user uploads (gitignored)
├── requirements/{base,local,production}.txt
├── deploy/         # gunicorn.conf.py, clinic.service, nginx.conf, backup_db.sh (Phase 6)
├── preview.html    # static, hardcoded-content preview — open directly in a browser, no server needed
└── docs/           # phase0-strategy.md, phase4-technical-seo.md, phase5-performance-accessibility.md, phase6-deployment-security.md
```

## Running it locally

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements/local.txt

python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser

python manage.py runserver
```

Then visit `http://127.0.0.1:8000/` for the homepage and `/admin/` to
enter content. **The homepage will be empty until you create at least
one row each of:** `SiteSettings` (singleton), `HeroContent` (singleton),
and a few `Service` rows — nothing is hardcoded in the templates by
design (Phase 0 requirement).

Want to see the visual design without setting any of that up first?
Open `preview.html` directly in a browser — it's the same CSS/JS with
realistic Persian sample content hardcoded in, purely for visual review.

## What's real vs. what's still a stub

**Fully wired:** homepage rendering end-to-end — view → context
processor → templates → CSS/JS. Admin for every model. SEO fallback
utilities and template tags (`{% seo_meta %}`, `{% schema_local_business %}`).

**Modeled but not yet wired to a view/template:** `ContactSubmission`
(no submission form/POST view yet — the homepage contact section
currently shows static info + hours, not a working form), `Article`/blog
(scaffolded, no views), service *detail pages* for services with
`has_dedicated_page=True` (the model/gate exists; the dedicated-page
template and URL don't yet — only the homepage's inline
card-expand/section rendering is built).

**Deliberately not started:** Phase 7 (final QA/content/SEO review —
run against the real deployed site per `docs/phase6-deployment-security.md`
§7 Launch checklist, not local dev).

## Production deployment

See `docs/phase6-deployment-security.md` for the full instructions,
environment variable reference, and security/backup/launch checklists.
Short version:

```bash
pip install -r requirements/production.txt
cp .env.example .env   # fill in real values
python manage.py migrate
python manage.py collectstatic --noinput
sudo systemctl enable --now clinic   # deploy/clinic.service
sudo nginx -t && sudo systemctl reload nginx   # deploy/nginx.conf
```

Nginx sits in front for TLS, static/media serving, and the security
headers documented in `docs/phase0-strategy.md` §14 (CSP, HSTS,
Referrer-Policy, Permissions-Policy) — none of those are Django's job;
`deploy/nginx.conf` implements them. `deploy/gunicorn.conf.py` and
`deploy/clinic.service` run the app itself; `deploy/backup_db.sh` handles
nightly backups.

## Migration order

`apps.core` has no dependency on the other three apps (one documented
exception: `ContactSubmission.service_interest`, a nullable FK resolved
lazily — see the comment in `apps/core/models.py`). Migrate in this
order: `core` → `pages` → `services` → `blog`.
