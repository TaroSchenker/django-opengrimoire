# django-opengrimoire

Reusable Django app (`django_opengrimoire`) maintained by [Open Grimoire](https://opengrimoire.com/) (Known by One, LLC).

Provides 100% offline template tags and optional JSON/SVG views for **folklore study, symbolic design, creative craft, and personal reflection** — with zero database migrations, zero external assets, zero network calls, and zero unsolicited frontend links in rendered templates.

## Features

- **Template Tags (`{% load opengrimoire_tags %}`)** — Pure semantic HTML/SVG with **zero `<a>` tags** or external scripts/stylesheets:
  - `{% og_sigil_svg "Quiet desk focus" method="rose-wheel" variant=0 %}` — Deterministic inline geometric sigil SVG across `rose-wheel`, `saturn-kamea`, and `planetary-grid` visual layouts, with deterministic fallback drawing for inputs with `< 2` distinct Latin consonants.
  - `{% og_sabbat_almanac %}` — Northern Hemisphere 2027 8-Sabbat Wheel of the Year reference list (reference dates only, not location-specific astronomical timing).
  - `{% og_correspondence_card "rosemary" %}` — Renders any entry from the bundled 36-entry herb, candle, and mineral folklore ledger.
  - `{% og_planetary_hour at="2027-06-21T06:00:00Z" %}` — Chaldean planetary hour card anchored strictly to the **fixed 06:00 UTC starting point** (not a local sunrise calculator).
- **Optional Offline Views (`django_opengrimoire.urls`)**:
  - Mountable offline JSON and SVG endpoints (`/sigil-svg/`, `/almanac/`, `/planetary-hour/`, `/correspondences/`).
- **Zero Extra Dependencies & Zero Migrations**:
  - Works on Django `>= 4.2` (4.2 LTS, 5.x, and 6.x) and Python `>= 3.9`.

## Quickstart

1. Install:

```bash
pip install django-opengrimoire
```

2. Add `"django_opengrimoire"` to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    ...,
    "django_opengrimoire",
]
```

3. Use in any Django template:

```django
{% load opengrimoire_tags %}

{% og_sigil_svg "Steady focus in winter" method="rose-wheel" background="mint" %}
{% og_sabbat_almanac %}
{% og_correspondence_card "rosemary" %}
{% og_planetary_hour %}
```

4. Optionally include the offline reference endpoints in `urls.py`:

```python
from django.urls import include, path

urlpatterns = [
    path("grimoire/", include("django_opengrimoire.urls")),
]
```

## Public Free Resources on Open Grimoire

- [Open Grimoire Home](https://opengrimoire.com/)
- [Sigil Generator](https://opengrimoire.com/sigil-generator)
- [Herb Correspondences](https://opengrimoire.com/herb-correspondences)
- [Northern Hemisphere 2027 Wheel of the Year](https://opengrimoire.com/wheel-of-the-year)
- [Planetary Hours](https://opengrimoire.com/planetary-hours)
- [Book of Shadows](https://opengrimoire.com/book-of-shadows)

## Scope & License

Folklore, symbolic design, creative craft, and personal reflection only — zero clinical, dietary, ingestion, or outcome claims. Privacy: [opengrimoire.com/privacy](https://opengrimoire.com/privacy) · Terms: [opengrimoire.com/terms](https://opengrimoire.com/terms).

MIT License — Copyright (c) 2026 Known by One, LLC.
