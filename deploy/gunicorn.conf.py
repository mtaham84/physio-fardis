"""
Gunicorn config — run as `gunicorn -c deploy/gunicorn.conf.py config.wsgi:application`
(matches the ExecStart line in deploy/clinic.service).

Worker count formula (2 * CPU + 1) is the long-standing Gunicorn default
recommendation for sync workers under typical I/O-wait patterns — revisit
only if profiling on the real production host shows a different bottleneck
(e.g. CPU-bound WebP generation from Phase 5's MediaAsset.save(), in which
case fewer workers with more threads may serve better; not assumed here
without real traffic data).
"""
import multiprocessing
import os

bind = os.environ.get("GUNICORN_BIND", "127.0.0.1:8000")
workers = int(os.environ.get("GUNICORN_WORKERS", multiprocessing.cpu_count() * 2 + 1))
timeout = int(os.environ.get("GUNICORN_TIMEOUT", "30"))

# Recycle each worker after N requests (+ up to `max_requests_jitter` extra
# to avoid every worker restarting in the same instant) — the standard
# guard against slow memory growth in a long-running Python process,
# cheaper than diagnosing a real leak under production traffic.
max_requests = 1000
max_requests_jitter = 100

# Gunicorn's own log goes to stdout/stderr; systemd (deploy/clinic.service)
# captures both into the journal, so no log file path is configured here.
accesslog = "-"
errorlog = "-"
loglevel = os.environ.get("GUNICORN_LOG_LEVEL", "info")

# Fail fast on boot if the app can't even import (bad settings, missing
# env var) rather than silently listening with zero healthy workers.
preload_app = True
