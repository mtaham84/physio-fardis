# Phase 6 — Deployment, Security, Production Readiness

Same split as prior phase docs: what shipped in code/config vs. what's an
operational checklist to run against the real server/domain.

## 1. Implemented this phase

- **Fixed an SSL-redirect loop bug** — `SECURE_SSL_REDIRECT = True` has
  existed since Phase 0 with no matching `SECURE_PROXY_SSL_HEADER`. Behind
  Nginx (TLS terminates there, Gunicorn only ever sees plain HTTP), Django
  would see every request as insecure and redirect to HTTPS forever —
  Nginx forwards that redirect target back to Gunicorn as HTTP again,
  looping. Fixed with `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`
  in `production.py`, paired with the required `proxy_set_header
  X-Forwarded-Proto $scheme;` line in `deploy/nginx.conf`. This only
  works because the two files are deployed together — trusting that
  header without Nginx actually setting it would let a client spoof
  "I'm on HTTPS" by forging the header directly, so this is safe only
  because Gunicorn is configured to bind to `127.0.0.1` (`deploy/
  gunicorn.conf.py`), never directly reachable from outside.
- **`CSRF_TRUSTED_ORIGINS`** — required by Django 4+ for any unsafe
  (POST/PUT/DELETE) request, checked against the `Origin` header
  independently of `ALLOWED_HOSTS`. Sourced from a new
  `DJANGO_CSRF_TRUSTED_ORIGINS` env var (`.env.example` updated).
- **Production logging** — `LOGGING` dict added to `production.py`:
  console handler (captured by systemd's journal, see `deploy/
  clinic.service`'s `StandardOutput=journal`), with `django.security` at
  WARNING so CSRF failures / bad Host headers / etc. are never silently
  dropped, and `django.request` at ERROR for unhandled 500s.
- **Optional Sentry integration** — guarded entirely by `SENTRY_DSN`
  being set; a deploy with it unset never imports `sentry_sdk` and never
  needs it installed. `requirements/production.txt` has the install line
  commented out with the reasoning.
- **`/healthz/`** (`apps/core/views.healthz`) — checks real DB
  connectivity (not just "is the process alive"), used by `deploy/
  nginx.conf`'s dedicated location block and available for any external
  uptime monitor.
- **Cache-busted static files** — done in Phase 5
  (`ManifestStaticFilesStorage`), the piece that makes the `immutable`
  Nginx caching rule below safe; not re-covered here.
- **`deploy/` directory** — `gunicorn.conf.py`, `clinic.service`
  (systemd unit, sandboxed with `ProtectSystem=strict` +
  `NoNewPrivileges`), `nginx.conf` (TLS, CSP/Referrer-Policy/
  Permissions-Policy, gzip, static/media caching, proxy headers),
  `backup_db.sh` (nightly `pg_dump` + media tarball, cron-driven,
  14-day local retention).

## 2. Deliberately NOT implemented — and why

- **`django-ratelimit` wired to a view** — already in
  `requirements/production.txt` since before this phase, per
  `apps/README.md`: "gets added when the contact form view is built."
  The contact form itself is still a stub (README's "modeled but not
  wired" list) — there is no unauthenticated POST endpoint yet to rate-
  limit. Wiring it now against a view that doesn't exist would be
  speculative; revisit in the same change that builds the contact form.
- **Docker/docker-compose** — the systemd + Nginx path (`deploy/`) is a
  complete, sufficient deployment story for a single-server clinic site,
  and matches what's already assumed elsewhere (Nginx serves static
  directly, per Phase 0 §18 — a container-per-service split would
  actually work against that decision, needing a shared volume just to
  recreate what one filesystem already gives Nginx for free). Worth
  adding only if there's a real move to a container-orchestrated host,
  not as a default.
- **Offsite backup sync** (S3/Backblaze/etc.) — `backup_db.sh` writes
  locally on purpose; bundling a remote-sync step into the same script
  means a bad `rclone`/`aws` config could take down the local backup
  path it's supposed to be protecting. Documented as a separate follow-up
  step in §6 rather than code, since the actual provider/credentials are
  a real operational decision, not a default this repo should assume.
- **Blue-green / zero-downtime deploys** — out of scope for a low-traffic
  clinic site where a few seconds of Gunicorn restart downtime (`systemctl
  restart clinic`) during a scheduled deploy window is an acceptable
  trade against the real complexity of a second parallel environment.

## 3. Production deployment instructions

```bash
# On the server, as the `clinic` user:
git clone <repo> /path/to/clinic_project && cd /path/to/clinic_project
python -m venv venv && source venv/bin/activate
pip install -r requirements/production.txt

cp .env.example .env
# edit .env with real values — see §4 for what each one means

export DJANGO_SETTINGS_MODULE=config.settings.production
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic --noinput

# systemd (as root/sudo):
sudo cp deploy/clinic.service /etc/systemd/system/clinic.service
sudo nano /etc/systemd/system/clinic.service   # fix the /path/to/... placeholders
sudo systemctl daemon-reload
sudo systemctl enable --now clinic

# Nginx (as root/sudo):
sudo cp deploy/nginx.conf /etc/nginx/sites-available/clinic.conf
sudo nano /etc/nginx/sites-available/clinic.conf   # fix domain + /path/to/... placeholders
sudo ln -s /etc/nginx/sites-available/clinic.conf /etc/nginx/sites-enabled/
sudo certbot --nginx -d example.com -d www.example.com   # provisions TLS, rewrites the cert paths
sudo nginx -t && sudo systemctl reload nginx

# Backups:
sudo -u clinic crontab -e
# add: 0 3 * * * /path/to/clinic_project/deploy/backup_db.sh >> /var/log/clinic-backup.log 2>&1
```

## 4. Environment variable reference

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django's cryptographic signing key — generate with `python -c "import secrets; print(secrets.token_urlsafe(50))"`, never reuse the dev default |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hostnames Django will serve |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Comma-separated **full origins** (scheme+host) allowed to submit forms — see §1 |
| `DJANGO_ADMIN_URL_PATH` | Non-default admin path (e.g. `staff-login-x7q/`) — obscurity isn't real security on its own, but cuts automated `/admin/` scanner noise/log spam significantly |
| `DJANGO_HSTS_SECONDS` | Keep at `0` until HTTPS is confirmed stable; see the comment above it in `production.py` before raising it |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | PostgreSQL connection |
| `EMAIL_HOST` / `EMAIL_PORT` / `EMAIL_HOST_USER` / `EMAIL_HOST_PASSWORD` | SMTP for contact-form notifications (Phase 0 §16) |
| `CONTACT_NOTIFICATION_EMAIL` | Where contact-form leads get sent |
| `SENTRY_DSN` | Optional — leave blank to skip error monitoring entirely |
| `GUNICORN_BIND` / `GUNICORN_WORKERS` / `GUNICORN_TIMEOUT` / `GUNICORN_LOG_LEVEL` | Optional Gunicorn overrides — sane defaults in `deploy/gunicorn.conf.py` if unset |

## 5. Security checklist

- [ ] `DJANGO_SECRET_KEY` is a real generated value, not the `dev-insecure-key-change-me` default (`config/settings/base.py`) — check this explicitly; a forgotten `.env` copy is the single most common way this ships wrong.
- [ ] `.env` is `chmod 600`, owned by the `clinic` user, and confirmed **not** committed (already gitignored, but verify on the actual server clone).
- [ ] `DEBUG = False` confirmed in production (hardcoded in `production.py` — not overridable via env, by design, so this can't drift).
- [ ] Database user has privileges scoped to the `clinic_db` database only, not superuser.
- [ ] `DJANGO_ADMIN_URL_PATH` set to something non-default.
- [ ] TLS certificate valid and auto-renewing (`certbot` installs a renewal timer by default — confirm with `sudo certbot renew --dry-run`).
- [ ] `sudo nginx -t` passes before every reload.
- [ ] CSP in `deploy/nginx.conf` re-checked against the real deployed page (browser devtools console) — the shipped policy covers Google Maps/Fonts/GTM/YouTube/Aparat as of Phase 2–4's actual embeds; if a new third-party embed is added later, the CSP needs a matching update or it will silently block that embed, not silently allow it.
- [ ] `clinic` system user has no shell login needed for the app itself (`sudo usermod -s /usr/sbin/nologin clinic`) — it only needs to run Gunicorn and read/write `media/`.

## 6. Backup checklist

- [ ] `deploy/backup_db.sh` cron entry installed and the first run verified manually (`sudo -u clinic ./deploy/backup_db.sh`) before trusting the schedule.
- [ ] A **restore** has actually been tested at least once (`pg_restore` from a `.dump` file into a scratch database) — an untested backup is a hypothesis, not a backup.
- [ ] Offsite copy configured (rclone/`aws s3 sync`/etc. against `/var/backups/clinic`, on a separate cron/timer from `backup_db.sh` itself — see §2 for why they're kept separate).
- [ ] `KEEP_DAYS` in `backup_db.sh` matches the clinic's actual recovery-point requirement (14 days is a starting default, not a researched requirement).

## 7. Launch checklist

- [ ] All of §5 and §6 complete.
- [ ] `SECURE_HSTS_SECONDS` still `0` until HTTPS has been live and stable for a real observation period (see the comment in `production.py`) — do not raise this on launch day.
- [ ] Real `SiteSettings`, `HeroContent`, `Service` rows entered in Admin — the homepage renders empty without them (README, unchanged since Phase 1).
- [ ] `sitemap.xml` / `robots.txt` reachable at the real domain and submitted to Search Console (Phase 4 checklist — cross-reference, not duplicated here).
- [ ] `/healthz/` returns `200 {"status": "ok"}` from the real deployed URL.
- [ ] Phase 5's Lighthouse/accessibility audits (`docs/phase5-performance-accessibility.md` §3/§5) run against the real production domain, not local dev — CDN/Nginx compression and real network latency change the numbers.

## 8. Post-launch checklist

- [ ] First automated backup run confirmed present in `/var/backups/clinic/`.
- [ ] `journalctl -u clinic -f` watched for the first hour of real traffic — confirms `django.request`/`django.security` logging (§1) is actually surfacing anything unexpected.
- [ ] Google Search Console checked after ~48h for crawl errors.
- [ ] If `SENTRY_DSN` is configured, confirm a test exception actually arrives in Sentry (deliberately trigger one against a non-production-critical path, then remove the trigger).

## 9. Rollback strategy

```bash
# App code: git-based, since deploy/ has no build artifacts to go stale.
cd /path/to/clinic_project
git log --oneline -5          # find the last known-good commit
git checkout <previous-sha>
source venv/bin/activate
pip install -r requirements/production.txt   # in case deps changed
python manage.py collectstatic --noinput
sudo systemctl restart clinic
```

Database migrations are the one part of a rollback that isn't just "check
out the old commit" — a migration that already ran on the current
database doesn't automatically un-run itself. Before rolling back past a
release that included new migrations, run `python manage.py migrate
<app> <previous_migration_name>` for each affected app **before**
checking out the old code (reversing a migration against code that no
longer defines the newer model state is unreliable). If a migration
included a data change that isn't cleanly reversible, restore from the
nightly backup (§6) instead of attempting a partial migration reversal —
safer than guessing at a hand-written down-migration under launch-day
time pressure.
