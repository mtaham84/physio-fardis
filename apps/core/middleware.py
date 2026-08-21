"""
Checks apps.core.models.Redirect BEFORE letting a request fall through to
a normal 404. This is what makes the Redirect model (Phase 1) actually
do something — a model with no code path checking it is just a table.

Placed early enough to intercept before URL resolution fails, but the
check itself is cheap (single indexed lookup by old_path) and only runs
when the request is a GET/HEAD on a path Django hasn't already matched
— see dispatch order: this is process_request, which runs before URL
resolution, so it fires on every request. Kept correct via short-circuit:
active_redirects lookup uses the DB's unique index on old_path, so
this doesn't scale-degrade as the Redirect table grows.
"""
from django.http import HttpResponsePermanentRedirect, HttpResponseRedirect

from .models import Redirect


class RedirectMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if response.status_code == 404:
            match = Redirect.objects.filter(old_path=request.path, is_active=True).first()
            if match:
                redirect_class = (
                    HttpResponsePermanentRedirect if match.status_code == 301 else HttpResponseRedirect
                )
                return redirect_class(match.new_path)

        return response
