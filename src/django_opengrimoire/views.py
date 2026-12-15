"""Optional offline JSON and SVG reference views for django_opengrimoire."""

from __future__ import annotations

from django.http import HttpRequest, HttpResponse, JsonResponse

from django_opengrimoire.engine import (
    ALMANAC_SCOPE,
    compute_planetary_hour,
    compute_sigil_plate,
    correspondence_summary,
    get_correspondence,
    list_correspondences,
    list_sabbats,
    render_sigil_svg,
)


def sigil_svg_view(request: HttpRequest) -> HttpResponse:
    """Return an inline geometric sigil SVG for `?phrase=...&method=...&variant=...`."""
    phrase = request.GET.get("phrase", "Quiet clarity")[:160]
    method = request.GET.get("method", "rose-wheel")
    try:
        variant = max(0, min(64, int(request.GET.get("variant", "0"))))
    except ValueError:
        variant = 0
    mode = request.GET.get("mode", "plate")
    ink = request.GET.get("ink", "oxblood")
    background = request.GET.get("background", "transparent")

    plate = compute_sigil_plate(phrase, method=method, variant=variant)
    svg = render_sigil_svg(plate, mode=mode, ink=ink, background=background)
    return HttpResponse(svg, content_type="image/svg+xml; charset=utf-8")


def almanac_json_view(request: HttpRequest) -> JsonResponse:
    """Return the Northern Hemisphere 2027 8-Sabbat reference table as JSON."""
    return JsonResponse({"scope": ALMANAC_SCOPE, "sabbats": list_sabbats()})


def planetary_hour_json_view(request: HttpRequest) -> JsonResponse:
    """Return the fixed-06:00 UTC Chaldean planetary hour as JSON."""
    at_param = request.GET.get("at") or None
    try:
        data = compute_planetary_hour(at_param)
    except ValueError:
        return JsonResponse({"error": "Invalid ISO-8601 UTC timestamp."}, status=400)
    return JsonResponse(data)


def correspondences_json_view(request: HttpRequest) -> JsonResponse:
    """Return all 36 folklore correspondences or a single entry via `?id=...`."""
    entry_id = request.GET.get("id")
    if entry_id:
        item = get_correspondence(entry_id)
        if item is None:
            return JsonResponse({"error": "Unknown correspondence entry."}, status=404)
        return JsonResponse(item)
    return JsonResponse(
        {
            "summary": correspondence_summary(),
            "entries": list_correspondences(),
        }
    )
