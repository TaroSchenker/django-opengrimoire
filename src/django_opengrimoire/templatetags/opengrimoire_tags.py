"""Django template tags for Open Grimoire offline folklore and symbolic-design blocks.

All rendered tags output pure semantic HTML or inline SVG with ZERO external assets
and ZERO unsolicited frontend <a> links.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from django import template
from django.utils.safestring import mark_safe

from django_opengrimoire.engine import (
    ALMANAC_SCOPE,
    PLANETARY_HOUR_BASIS,
    compute_planetary_hour,
    compute_sigil_plate,
    get_correspondence,
    list_sabbats,
    render_sigil_svg,
)

register = template.Library()


@register.simple_tag
def og_sigil_svg(
    phrase: str,
    method: str = "rose-wheel",
    variant: int = 0,
    mode: str = "plate",
    ink: str = "oxblood",
    background: str = "transparent",
    show_guides: bool = True,
    caption: Optional[str] = None,
) -> str:
    """Render a deterministic geometric sigil SVG inline (with < 2 consonant fallback)."""
    plate = compute_sigil_plate(phrase, method=method, variant=variant)
    svg = render_sigil_svg(
        plate,
        mode=mode,
        ink=ink,
        show_guides=show_guides,
        background=background,
        caption_phrase=caption,
    )
    return mark_safe(svg)


@register.inclusion_tag("django_opengrimoire/sabbat_almanac.html")
def og_sabbat_almanac(limit: Optional[int] = None) -> Dict[str, Any]:
    """Render the Northern Hemisphere 2027 8-Sabbat Wheel of the Year reference list."""
    sabbats = list_sabbats()
    if isinstance(limit, int) and limit > 0:
        sabbats = sabbats[:limit]
    return {
        "scope": ALMANAC_SCOPE,
        "sabbats": sabbats,
    }


@register.inclusion_tag("django_opengrimoire/correspondence_card.html")
def og_correspondence_card(entry_id: str) -> Dict[str, Any]:
    """Render a folklore correspondence card for any of the 36 bundled entries."""
    return {
        "entry": get_correspondence(entry_id),
        "requested_id": entry_id,
    }


@register.inclusion_tag("django_opengrimoire/planetary_hour.html")
def og_planetary_hour(at: Optional[str] = None) -> Dict[str, Any]:
    """Render a fixed-06:00 UTC Chaldean planetary hour summary card."""
    return {
        "hour": compute_planetary_hour(at),
        "basis": PLANETARY_HOUR_BASIS,
    }
