"""Optional URL patterns for django_opengrimoire offline endpoints."""

from django.urls import path

from django_opengrimoire import views

app_name = "django_opengrimoire"

urlpatterns = [
    path("sigil-svg/", views.sigil_svg_view, name="sigil-svg"),
    path("almanac/", views.almanac_json_view, name="almanac"),
    path("planetary-hour/", views.planetary_hour_json_view, name="planetary-hour"),
    path("correspondences/", views.correspondences_json_view, name="correspondences"),
]
