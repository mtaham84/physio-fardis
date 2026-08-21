"""
Service detail view — one URL pattern serves both top-level services
(Electrotherapy, Mechanotherapy, Laser Therapy, Manual Therapy,
Corrective Exercises) and any sub-service later promoted via
has_dedicated_page (Phase 0 §2b). A sub-service that has NOT been
promoted returns 404 here on purpose — its content lives only as an
inline section on its parent's page, so a direct URL for it shouldn't
resolve to anything.
"""
from django.shortcuts import get_object_or_404, render

from .models import Service


def service_detail(request, slug):
    service = get_object_or_404(Service, slug=slug, is_active=True)

    if not service.has_own_page:
        # A non-promoted sub-service (e.g. a laser tier still rendered
        # inline on its parent) has no page of its own — 404 rather than
        # silently rendering a near-duplicate of the parent's content.
        from django.http import Http404
        raise Http404("This service does not have a dedicated page.")

    related_services = (
        Service.objects.filter(parent__isnull=True, is_active=True)
        .exclude(pk=service.pk)
        .order_by("order")[:3]
    )

    context = {
        "service": service,
        "faqs": service.faqs.filter(is_active=True).order_by("order"),
        "related_services": related_services,
        "seo_object": service,
        "breadcrumb_trail": [
            ("خانه", "/"),
            ("خدمات", "/#services"),
            (service.title, None),
        ],
    }
    return render(request, "pages/service_detail.html", context)
