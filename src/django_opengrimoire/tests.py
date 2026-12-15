"""Django test suite for django_opengrimoire."""

from __future__ import annotations

import json

from django.template import Context, Template
from django.test import SimpleTestCase

from django_opengrimoire.engine import (
    ALMANAC_SCOPE,
    PLANETARY_HOUR_BASIS,
    compute_planetary_hour,
    compute_sigil_plate,
    correspondence_summary,
    list_correspondences,
    list_sabbats,
)


class EngineTests(SimpleTestCase):
    def test_correspondence_counts(self) -> None:
        self.assertEqual(len(list_correspondences()), 36)
        summary = correspondence_summary()
        self.assertEqual(summary["total"], 36)
        self.assertEqual(summary["by_category"], {"Herb": 18, "Candle": 10, "Mineral": 8})

    def test_eight_northern_hemisphere_2027_sabbats(self) -> None:
        sabbats = list_sabbats()
        self.assertEqual(len(sabbats), 8)
        self.assertEqual(sabbats[0]["name"], "Imbolc")
        self.assertEqual(sabbats[-1]["name"], "Yule")
        for s in sabbats:
            self.assertEqual(s["scope"], ALMANAC_SCOPE)

    def test_fixed_0600_utc_planetary_hour(self) -> None:
        hour = compute_planetary_hour("2027-06-20T06:00:00Z")
        self.assertEqual(hour["day_ruler"], "Sun")
        self.assertEqual(hour["planet"], "Sun")
        self.assertEqual(hour["hour_number"], 1)
        self.assertEqual(hour["schedule_basis"], PLANETARY_HOUR_BASIS)

    def test_sigil_fallback_for_fewer_than_two_consonants(self) -> None:
        plate = compute_sigil_plate("AEIOU", method="saturn-kamea", variant=0)
        self.assertTrue(plate["is_fallback"])
        self.assertEqual(plate["fallback_reason"], "too-few-distinct-letters")
        self.assertEqual(len(plate["vertices"]), 4)


class TemplateTagTests(SimpleTestCase):
    def _assert_zero_links_or_external_assets(self, rendered: str) -> None:
        lower = rendered.lower()
        self.assertNotIn("<a ", lower)
        self.assertNotIn("<a>", lower)
        self.assertNotIn("href=", lower)
        self.assertNotIn("<script", lower)
        self.assertNotIn("<link ", lower)

    def test_og_sigil_svg_standard_and_fallback(self) -> None:
        tpl = Template('{% load opengrimoire_tags %}{% og_sigil_svg "Quiet clarity" method="rose-wheel" background="mint" %}')
        out = tpl.render(Context())
        self.assertIn("<svg ", out)
        self.assertIn("#d7e6d8", out)
        self.assertIn("<polyline ", out)
        self._assert_zero_links_or_external_assets(out)

        fb_tpl = Template('{% load opengrimoire_tags %}{% og_sigil_svg "aeiou" method="saturn-kamea" %}')
        fb_out = fb_tpl.render(Context())
        self.assertIn("<svg ", fb_out)
        self.assertIn('data-fallback="true"', fb_out)
        self._assert_zero_links_or_external_assets(fb_out)

    def test_og_sabbat_almanac_tag(self) -> None:
        tpl = Template("{% load opengrimoire_tags %}{% og_sabbat_almanac %}")
        out = tpl.render(Context())
        self.assertIn("Northern Hemisphere 2027", out)
        self.assertIn("Imbolc", out)
        self.assertIn("Samhain", out)
        self.assertIn("Yule", out)
        self._assert_zero_links_or_external_assets(out)

    def test_og_correspondence_card_tag(self) -> None:
        tpl = Template('{% load opengrimoire_tags %}{% og_correspondence_card "rosemary" %}')
        out = tpl.render(Context())
        self.assertIn("Rosemary", out)
        self.assertIn("Salvia rosmarinus", out)
        self.assertIn("Herb", out)
        self._assert_zero_links_or_external_assets(out)

        missing_tpl = Template('{% load opengrimoire_tags %}{% og_correspondence_card "unknown-item" %}')
        missing_out = missing_tpl.render(Context())
        self.assertIn("No folklore correspondence entry found", missing_out)
        self._assert_zero_links_or_external_assets(missing_out)

    def test_og_planetary_hour_tag(self) -> None:
        tpl = Template('{% load opengrimoire_tags %}{% og_planetary_hour at="2027-06-21T06:00:00Z" %}')
        out = tpl.render(Context())
        self.assertIn("Moon Hour", out)
        self.assertIn("Fixed 06:00 UTC starting point", out)
        self._assert_zero_links_or_external_assets(out)


class ViewTests(SimpleTestCase):
    def test_sigil_svg_view(self) -> None:
        resp = self.client.get("/grimoire/sigil-svg/", {"phrase": "Steady focus", "method": "rose-wheel"})
        self.assertEqual(resp.status_code, 200)
        self.assertIn("image/svg+xml", resp["Content-Type"])
        body = resp.content.decode("utf-8")
        self.assertIn("<svg ", body)
        self.assertNotIn("<a ", body.lower())

    def test_almanac_json_view(self) -> None:
        resp = self.client.get("/grimoire/almanac/")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.content)
        self.assertEqual(data["scope"], "Northern Hemisphere 2027")
        self.assertEqual(len(data["sabbats"]), 8)

    def test_planetary_hour_json_view(self) -> None:
        resp = self.client.get("/grimoire/planetary-hour/", {"at": "2027-06-21T06:00:00Z"})
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.content)
        self.assertEqual(data["planet"], "Moon")
        self.assertIn("06:00 UTC", data["schedule_basis"])

        bad = self.client.get("/grimoire/planetary-hour/", {"at": "not-a-date"})
        self.assertEqual(bad.status_code, 400)

    def test_correspondences_json_view(self) -> None:
        resp = self.client.get("/grimoire/correspondences/")
        self.assertEqual(resp.status_code, 200)
        data = json.loads(resp.content)
        self.assertEqual(len(data["entries"]), 36)

        single = self.client.get("/grimoire/correspondences/", {"id": "rosemary"})
        self.assertEqual(single.status_code, 200)
        self.assertEqual(json.loads(single.content)["name"], "Rosemary")

        not_found = self.client.get("/grimoire/correspondences/", {"id": "nonexistent"})
        self.assertEqual(not_found.status_code, 404)
