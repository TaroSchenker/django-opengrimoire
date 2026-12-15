"""Standalone Django test runner for django-opengrimoire."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import django
from django.conf import settings
from django.test.utils import get_runner
from django.urls import include, path

urlpatterns = [
    path("grimoire/", include("django_opengrimoire.urls")),
]


def main() -> int:
    if not settings.configured:
        settings.configure(
            DEBUG=False,
            SECRET_KEY="django-opengrimoire-test-key",
            ALLOWED_HOSTS=["testserver", "localhost"],
            ROOT_URLCONF=__name__,
            INSTALLED_APPS=[
                "django.contrib.contenttypes",
                "django_opengrimoire",
            ],
            DATABASES={
                "default": {
                    "ENGINE": "django.db.backends.sqlite3",
                    "NAME": ":memory:",
                }
            },
            TEMPLATES=[
                {
                    "BACKEND": "django.template.backends.django.DjangoTemplates",
                    "APP_DIRS": True,
                    "OPTIONS": {},
                }
            ],
            USE_TZ=True,
        )
    django.setup()
    test_runner_cls = get_runner(settings)
    test_runner = test_runner_cls(verbosity=2, interactive=False)
    failures = test_runner.run_tests(["django_opengrimoire"])
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
