"""Offline core engine for django_opengrimoire.

Provides:
- Deterministic geometric sigil SVG rendering (Rose Wheel, Saturn Kamea, Planetary Grid
  visual layout labels + deterministic geometric fallback for < 2 distinct consonants).
- Northern Hemisphere 2027 8-Sabbat Wheel of the Year reference table.
- Offline mean synodic-month lunar phase approximation.
- Fixed-06:00 UTC Chaldean planetary hours (explicitly not a local sunrise calculator).
- 36-entry folklore correspondence ledger (Herbs, Candles, Minerals).
"""

from __future__ import annotations

import copy
import json
import math
from collections import Counter
from datetime import date, datetime, timezone
from functools import lru_cache
from importlib import resources
from typing import Any, Dict, List, Optional, Tuple, Union

CONSONANTS = "BCDFGHJKLMNPQRSTVWXYZ"
VOWELS = frozenset("AEIOU")
ENGINE_VERSION = "og-sigil-v2"
SYNODIC_MONTH_DAYS = 29.530588853
REF_NEW_MOON_UTC = datetime(2000, 1, 6, 18, 14, 0, tzinfo=timezone.utc)
ALMANAC_SCOPE = "Northern Hemisphere 2027"
PLANETARY_HOUR_BASIS = "Fixed 06:00 UTC starting point (not a local sunrise calculator)"

SATURN_KAMEA_GRID: Tuple[Tuple[int, int, int], ...] = (
    (4, 9, 2),
    (3, 5, 7),
    (8, 1, 6),
)

SIGIL_METHODS: Dict[str, Dict[str, str]] = {
    "rose-wheel": {
        "id": "rose-wheel",
        "engine_id": "press-wheel-v1",
        "label": "Rose Wheel",
        "description": "Visual three-ring radial glyph layout across 21 consonant stations.",
    },
    "saturn-kamea": {
        "id": "saturn-kamea",
        "engine_id": "saturn-square-v2",
        "label": "Saturn Kamea",
        "description": (
            "Visual 3x3 grid layout using numbers 1-9 (rows, columns, and diagonals sum to 15) "
            "mapped by A=1..Z=26 modulo-9 reduction."
        ),
    },
    "planetary-grid": {
        "id": "planetary-grid",
        "engine_id": "press-grid-v1",
        "label": "Planetary Grid",
        "description": "Visual 9-point consonant lattice layout.",
    },
}

_METHOD_ALIASES: Dict[str, str] = {
    "rose-wheel": "rose-wheel",
    "press-wheel-v1": "rose-wheel",
    "wheel": "rose-wheel",
    "saturn-kamea": "saturn-kamea",
    "saturn-square-v2": "saturn-kamea",
    "saturn": "saturn-kamea",
    "planetary-grid": "planetary-grid",
    "press-grid-v1": "planetary-grid",
    "kamea": "planetary-grid",
    "grid": "planetary-grid",
}


@lru_cache(maxsize=1)
def _load_raw_dataset() -> Dict[str, Any]:
    data_file = resources.files("django_opengrimoire").joinpath("data").joinpath("og_dataset.json")
    with data_file.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def get_dataset() -> Dict[str, Any]:
    return copy.deepcopy(_load_raw_dataset())


def normalize_method(raw: Optional[str]) -> str:
    if not raw:
        return "rose-wheel"
    return _METHOD_ALIASES.get(raw.strip().lower(), "rose-wheel")


def _round2(value: float) -> float:
    return math.floor(value * 100.0 + 0.5) / 100.0


def _fmt(value: float) -> str:
    rounded = _round2(value)
    if rounded == int(rounded):
        return str(int(rounded))
    return f"{rounded:.2f}".rstrip("0").rstrip(".")


def _escape_xml(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def reduce_phrase(phrase: str) -> Dict[str, Any]:
    seen = set()
    tokens: List[Dict[str, str]] = []
    reduced_letters: List[str] = []
    had_latin_letters = False

    for raw in str(phrase):
        upper = raw.upper()
        if "A" <= upper <= "Z" and len(upper) == 1:
            had_latin_letters = True
            if upper in VOWELS:
                tokens.append({"raw": raw, "normalized": upper, "status": "vowel"})
            elif upper in seen:
                tokens.append({"raw": raw, "normalized": upper, "status": "duplicate"})
            else:
                seen.add(upper)
                reduced_letters.append(upper)
                tokens.append({"raw": raw, "normalized": upper, "status": "kept"})
        else:
            tokens.append({"raw": raw, "normalized": raw, "status": "separator"})

    return {
        "phrase": str(phrase),
        "tokens": tokens,
        "reduced_letters": reduced_letters,
        "had_latin_letters": had_latin_letters,
    }


def letter_to_pythagorean_number(letter: str) -> int:
    if not letter:
        return 1
    code = ord(letter.upper()[0]) - 64
    if code < 1 or code > 26:
        return 1
    return ((code - 1) % 9) + 1


def _find_saturn_cell(magic_number: int) -> Tuple[int, int]:
    for row in range(3):
        for col in range(3):
            if SATURN_KAMEA_GRID[row][col] == magic_number:
                return col - 1, row - 1
    return 0, 0


def _build_fallback_vertices(
    phrase: str,
    method: str,
    variant: int,
    cx: float,
    cy: float,
) -> List[Dict[str, Any]]:
    trimmed = str(phrase).strip()
    seed = sum((idx + 1) * ord(ch) for idx, ch in enumerate(trimmed))

    if method in ("saturn-kamea", "planetary-grid"):
        base_cells = [(0, -1), (1, 0), (0, 1), (-1, 0)]
        rot = (variant + (seed % 4)) % 4
        vertices: List[Dict[str, Any]] = []
        for idx in range(4):
            gx, gy = base_cells[(idx + rot) % 4]
            scale = 58.0 if idx % 2 == 0 else 44.0
            vertex: Dict[str, Any] = {
                "letter": "*",
                "x": _round2(cx + gx * scale),
                "y": _round2(cy + gy * scale),
            }
            if method == "saturn-kamea":
                vertex["kamea_number"] = SATURN_KAMEA_GRID[gy + 1][gx + 1]
            vertices.append(vertex)
        return vertices

    base_angle = ((seed % 360) * math.pi / 180.0) + variant * 0.65 - (math.pi / 2.0)
    radii = (76.0, 44.0, 76.0, 32.0)
    angles = (0.0, math.pi * 0.6, math.pi * 1.15, math.pi * 1.75)
    return [
        {
            "letter": "*",
            "x": _round2(cx + math.cos(base_angle + da) * radius),
            "y": _round2(cy + math.sin(base_angle + da) * radius),
        }
        for radius, da in zip(radii, angles)
    ]


def compute_sigil_plate(
    phrase: str,
    method: str = "rose-wheel",
    variant: int = 0,
) -> Dict[str, Any]:
    canonical_method = normalize_method(method)
    engine_method_id = SIGIL_METHODS[canonical_method]["engine_id"]
    reduction = reduce_phrase(phrase)
    trimmed = str(phrase).strip()

    size = 280
    cx = size / 2.0
    cy = size / 2.0
    safe_variant = max(0, int(variant)) if isinstance(variant, (int, float)) else 0

    is_fallback = False
    fallback_reason: Optional[str] = None
    vertices: List[Dict[str, Any]] = []

    if len(trimmed) > 0 and not reduction["had_latin_letters"]:
        is_fallback = True
        fallback_reason = "unsupported-script"
        vertices = _build_fallback_vertices(phrase, canonical_method, safe_variant, cx, cy)
    elif len(reduction["reduced_letters"]) < 2:
        is_fallback = True
        fallback_reason = "too-few-distinct-letters"
        vertices = _build_fallback_vertices(phrase, canonical_method, safe_variant, cx, cy)
    else:
        cell_usage_count: Dict[str, int] = {}
        for idx, ch in enumerate(reduction["reduced_letters"]):
            c_idx = max(0, CONSONANTS.find(ch))
            if canonical_method == "rose-wheel":
                ring = c_idx % 3
                r = 86.0 if ring == 0 else (58.0 if ring == 1 else 32.0)
                angle = (
                    (c_idx * 2.39996 + safe_variant * 0.65 + idx * 0.12) % (math.pi * 2.0)
                ) - (math.pi / 2.0)
                vertices.append(
                    {
                        "letter": ch,
                        "x": _round2(cx + math.cos(angle) * r),
                        "y": _round2(cy + math.sin(angle) * r),
                    }
                )
            elif canonical_method == "saturn-kamea":
                base_num = letter_to_pythagorean_number(ch)
                gx, gy = _find_saturn_cell(base_num)
                for _ in range(safe_variant % 4):
                    gx, gy = -gy, gx
                key = f"{gx},{gy}"
                seen_count = cell_usage_count.get(key, 0)
                cell_usage_count[key] = seen_count + 1
                offset_radius = 0.0 if seen_count == 0 else 12.0
                offset_angle = (seen_count - 1) * ((math.pi * 2.0) / 5.0) + (math.pi / 4.0)
                ox = math.cos(offset_angle) * offset_radius if offset_radius else 0.0
                oy = math.sin(offset_angle) * offset_radius if offset_radius else 0.0
                vertices.append(
                    {
                        "letter": ch,
                        "x": _round2(cx + gx * 58.0 + ox),
                        "y": _round2(cy + gy * 58.0 + oy),
                        "kamea_number": base_num,
                    }
                )
            else:
                cell = (c_idx + safe_variant) % 9
                gx = (cell % 3) - 1
                gy = (cell // 3) - 1
                jitter_x = ((idx % 3) - 1) * 8.0
                jitter_y = (((idx // 3) % 3) - 1) * 8.0
                vertices.append(
                    {
                        "letter": ch,
                        "x": _round2(cx + gx * 58.0 + jitter_x),
                        "y": _round2(cy + gy * 58.0 + jitter_y),
                    }
                )

    end = vertices[-1]
    prev = vertices[-2] if len(vertices) >= 2 else vertices[0]
    angle = math.atan2(end["y"] - prev["y"], end["x"] - prev["x"]) + (math.pi / 2.0)
    bar = 9.0
    end_bar = {
        "x1": _round2(end["x"] - math.cos(angle) * bar),
        "y1": _round2(end["y"] - math.sin(angle) * bar),
        "x2": _round2(end["x"] + math.cos(angle) * bar),
        "y2": _round2(end["y"] + math.sin(angle) * bar),
    }

    return {
        "engine_version": ENGINE_VERSION,
        "method": canonical_method,
        "engine_method_id": engine_method_id,
        "method_label": SIGIL_METHODS[canonical_method]["label"],
        "variant": safe_variant,
        "phrase": str(phrase),
        "reduced_letters": reduction["reduced_letters"],
        "is_fallback": is_fallback,
        "fallback_reason": fallback_reason,
        "vertices": vertices,
        "view_box": [0, 0, size, size],
        "start_mark": "ring",
        "end_mark": "bar",
        "end_bar": end_bar,
    }


def render_sigil_svg(
    plate: Dict[str, Any],
    *,
    mode: str = "plate",
    ink: str = "oxblood",
    stroke_width: Optional[float] = None,
    show_guides: bool = True,
    background: str = "transparent",
    caption_phrase: Optional[str] = None,
) -> str:
    is_stencil = mode == "stencil"
    ink_choice = "black" if is_stencil else (ink if ink in ("oxblood", "black", "brass") else "oxblood")
    width_val = stroke_width if stroke_width is not None else (2.2 if is_stencil else 2.4)
    bg_choice = "white" if is_stencil else (
        background if background in ("transparent", "mint", "white", "oxblood") else "transparent"
    )

    if ink_choice == "black":
        stroke_color = "#110d0f"
    elif ink_choice == "brass":
        stroke_color = "#caa964"
    else:
        stroke_color = "#290917"

    if is_stencil:
        guide_color = "#9a9592"
        outer_ring_color = "#b5b0ad"
    elif bg_choice == "oxblood":
        guide_color = "rgba(202, 169, 100, 0.42)"
        outer_ring_color = "rgba(236, 221, 221, 0.34)"
    else:
        guide_color = "rgba(143, 115, 90, 0.48)"
        outer_ring_color = "rgba(41, 9, 23, 0.28)"

    if bg_choice == "oxblood":
        start_fill = "#290917"
    elif bg_choice == "white" or is_stencil:
        start_fill = "#ffffff"
    else:
        start_fill = "#d7e6d8"

    vertex_fill = "#110d0f" if is_stencil else "#8f735a"
    vx, vy, vw, vh = plate["view_box"]
    cx = vw / 2.0
    cy = vh / 2.0
    outer_r = 112
    extra_height = 28 if caption_phrase else 0

    if bg_choice == "transparent":
        bg_rect = ""
    else:
        bg_hex = "#ffffff" if bg_choice == "white" else ("#290917" if bg_choice == "oxblood" else "#d7e6d8")
        bg_rect = f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh + extra_height}" fill="{bg_hex}" />'

    guide_els: List[str] = []
    if show_guides:
        guide_els.append(
            f'<circle cx="{_fmt(cx)}" cy="{_fmt(cy)}" r="{outer_r}" fill="none" stroke="{outer_ring_color}" stroke-width="1" />'
        )
        guide_els.append(
            f'<circle cx="{_fmt(cx)}" cy="{_fmt(cy)}" r="{outer_r - 14}" fill="none" stroke="{guide_color}" stroke-width="1" stroke-dasharray="2 4" />'
        )
        for i in range(8):
            a = (i * math.pi) / 4.0
            x1 = _fmt(cx + math.cos(a) * (outer_r - 4))
            y1 = _fmt(cy + math.sin(a) * (outer_r - 4))
            x2 = _fmt(cx + math.cos(a) * (outer_r + 4))
            y2 = _fmt(cy + math.sin(a) * (outer_r + 4))
            guide_els.append(
                f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{guide_color}" stroke-width="1" />'
            )

        method = normalize_method(plate.get("method"))
        if method == "saturn-kamea":
            for row in range(3):
                for col in range(3):
                    x = cx + (col - 1) * 58
                    y = cy + (row - 1) * 58
                    guide_els.append(
                        f'<circle cx="{_fmt(x)}" cy="{_fmt(y)}" r="2.2" fill="{guide_color}" />'
                    )
                    if not is_stencil:
                        lr, lc = row, col
                        for _ in range(int(plate.get("variant", 0)) % 4):
                            lr, lc = 2 - lc, lr
                        num = SATURN_KAMEA_GRID[lr][lc]
                        guide_els.append(
                            f'<text x="{_fmt(x + 7)}" y="{_fmt(y - 6)}" font-family="Georgia, serif" font-size="9" fill="{guide_color}">{num}</text>'
                        )
        elif method == "planetary-grid":
            for gx in (-1, 0, 1):
                for gy in (-1, 0, 1):
                    guide_els.append(
                        f'<circle cx="{_fmt(cx + gx * 58)}" cy="{_fmt(cy + gy * 58)}" r="2.2" fill="{guide_color}" />'
                    )

    vertices = plate["vertices"]
    points_attr = " ".join(f"{_fmt(p['x'])},{_fmt(p['y'])}" for p in vertices)
    start = vertices[0]
    inter_radius = "2.1" if is_stencil else "2.6"
    intermediate_dots = "".join(
        f'<circle cx="{_fmt(p["x"])}" cy="{_fmt(p["y"])}" r="{inter_radius}" fill="{vertex_fill}" />'
        for p in vertices[1:-1]
    )

    path_dash = ' stroke-dasharray="5 3"' if is_stencil else ""
    caption_el = (
        f'<text x="{_fmt(cx)}" y="{vh + 16}" text-anchor="middle" font-family="Georgia, serif" '
        f'font-size="11" fill="{stroke_color}">{_escape_xml(caption_phrase[:72])}</text>'
        if caption_phrase
        else ""
    )

    end_bar = plate["end_bar"]
    start_sw = _fmt(max(1.8, width_val - 0.2))
    sw_str = _fmt(width_val)
    fallback_attr = ' data-fallback="true"' if plate.get("is_fallback") else ""

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx} {vy} {vw} {vh + extra_height}" '
        f'width="{vw}" height="{vh + extra_height}" role="img" '
        f'aria-label="Open Grimoire geometric sigil"{fallback_attr}>',
        bg_rect,
        *guide_els,
        f'<polyline points="{points_attr}" fill="none" stroke="{stroke_color}" stroke-width="{sw_str}" '
        f'stroke-linecap="round" stroke-linejoin="round"{path_dash} />',
        f'<circle cx="{_fmt(start["x"])}" cy="{_fmt(start["y"])}" r="6" fill="{start_fill}" '
        f'stroke="{stroke_color}" stroke-width="{start_sw}" />',
        intermediate_dots,
        f'<line x1="{_fmt(end_bar["x1"])}" y1="{_fmt(end_bar["y1"])}" '
        f'x2="{_fmt(end_bar["x2"])}" y2="{_fmt(end_bar["y2"])}" '
        f'stroke="{stroke_color}" stroke-width="{sw_str}" stroke-linecap="round" />',
        caption_el,
        "</svg>",
    ]
    return "".join(part for part in parts if part)


def _parse_utc_datetime(at: Optional[Union[str, datetime, date]] = None) -> datetime:
    if at is None:
        return datetime.now(timezone.utc)
    if isinstance(at, datetime):
        return at.replace(tzinfo=timezone.utc) if at.tzinfo is None else at.astimezone(timezone.utc)
    if isinstance(at, date):
        return datetime(at.year, at.month, at.day, 12, 0, 0, tzinfo=timezone.utc)
    text = str(at).strip()
    if len(text) == 10 and text[4] == "-" and text[7] == "-":
        d = date.fromisoformat(text)
        return datetime(d.year, d.month, d.day, 12, 0, 0, tzinfo=timezone.utc)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def list_sabbats() -> List[Dict[str, Any]]:
    result: List[Dict[str, Any]] = []
    for entry in get_dataset()["wheelOf2027"]:
        item = dict(entry)
        item["scope"] = ALMANAC_SCOPE
        result.append(item)
    return result


def compute_lunar_phase(at: Optional[Union[str, datetime, date]] = None) -> Dict[str, Any]:
    dt = _parse_utc_datetime(at)
    elapsed_days = (dt - REF_NEW_MOON_UTC).total_seconds() / 86400.0
    age_days = elapsed_days % SYNODIC_MONTH_DAYS
    phase_fraction = age_days / SYNODIC_MONTH_DAYS
    illumination_pct = round(((1.0 - math.cos(phase_fraction * 2.0 * math.pi)) / 2.0) * 100.0, 1)
    phases = get_dataset()["lunarPhases"]
    bin_idx = int(((phase_fraction + 0.0625) % 1.0) * 8) % 8
    phase = phases[bin_idx]
    return {
        "at_utc": dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "phase_id": phase["id"],
        "phase_name": phase["name"],
        "age_days": round(age_days, 2),
        "illumination_pct": illumination_pct,
        "guidance": phase["guidance"],
    }


def compute_planetary_hour(at: Optional[Union[str, datetime, date]] = None) -> Dict[str, Any]:
    dt = _parse_utc_datetime(at)
    dataset = get_dataset()
    day_start_index = dataset["dayStartIndexSunToSat"]
    planets = dataset["chaldeanPlanets"]
    sun_zero_dow = (dt.weekday() + 1) % 7
    hours_since_six_utc = (dt.hour - 6 + 24) % 24
    day_ruler_idx = day_start_index[sun_zero_dow]
    ruler_idx = (day_ruler_idx + hours_since_six_utc) % 7
    day_ruler = planets[day_ruler_idx]
    ruler = planets[ruler_idx]
    return {
        "at_utc": dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "utc_weekday": dt.strftime("%A"),
        "hour_number": hours_since_six_utc + 1,
        "day_ruler": day_ruler["planet"],
        "planet": ruler["planet"],
        "planetary_hour": f"{ruler['planet']} Hour",
        "focus": ruler["focus"],
        "craft_note": ruler["craftNote"],
        "element": ruler["element"],
        "candle": ruler["candle"],
        "schedule_basis": PLANETARY_HOUR_BASIS,
    }


def list_correspondences() -> List[Dict[str, Any]]:
    return list(get_dataset()["correspondences"])


def get_correspondence(entry_id: str) -> Optional[Dict[str, Any]]:
    needle = str(entry_id).strip().lower()
    for item in list_correspondences():
        if item["id"].lower() == needle or item["name"].lower() == needle:
            return item
    return None


def correspondence_summary() -> Dict[str, Any]:
    items = list_correspondences()
    return {
        "total": len(items),
        "by_category": dict(Counter(item["category"] for item in items)),
        "intentions": sorted({i for item in items for i in item["intentions"]}),
        "framing": "Folklore, symbolic design, creative craft, and personal reflection only.",
    }
