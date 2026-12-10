"""Settings must fail closed: no silent console email backend in prod."""

import os
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def manage_check(**env_overrides):
    """Run `manage.py check` in a fresh process with env vars applied."""
    env = {**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings", **env_overrides}
    return subprocess.run(
        [sys.executable, "manage.py", "check"],
        cwd=BASE_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


class TestEmailBackend:
    def test_debug_false_without_email_config_refuses_to_boot(self):
        result = manage_check(DEBUG="false", EMAIL_URL="", EMAIL_BACKEND="")
        assert result.returncode != 0
        assert "ImproperlyConfigured" in result.stderr

    def test_debug_false_with_email_url_boots(self):
        result = manage_check(
            DEBUG="false", EMAIL_URL="smtp+tls://user:pass@smtp.example.com:587"
        )
        assert result.returncode == 0

    def test_debug_false_with_email_backend_vars_boots(self):
        result = manage_check(
            DEBUG="false",
            EMAIL_URL="",
            EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend",
        )
        assert result.returncode == 0

    def test_debug_true_defaults_to_console_backend(self):
        result = manage_check(DEBUG="true", EMAIL_URL="", EMAIL_BACKEND="")
        assert result.returncode == 0


def cache_backend(**env_overrides):
    """Resolve settings.CACHES['default']['BACKEND'] in a fresh process."""
    env = {**os.environ, "DJANGO_SETTINGS_MODULE": "config.settings", **env_overrides}
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from django.conf import settings; "
            "print(settings.CACHES['default']['BACKEND'])",
        ],
        cwd=BASE_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


class TestCacheBackend:
    """Rate limits must be shared across workers and survive restarts."""

    def test_production_uses_the_database_cache(self):
        backend = cache_backend(
            DEBUG="false", EMAIL_URL="smtp://u:p@smtp.example.com", CACHE_BACKEND=""
        )
        assert backend == "django.core.cache.backends.db.DatabaseCache"

    def test_debug_uses_local_memory(self):
        backend = cache_backend(DEBUG="true", CACHE_BACKEND="")
        assert backend == "django.core.cache.backends.locmem.LocMemCache"

    def test_cache_backend_env_overrides_the_default(self):
        backend = cache_backend(
            DEBUG="false",
            EMAIL_URL="smtp://u:p@smtp.example.com",
            CACHE_BACKEND="locmem",
        )
        assert backend == "django.core.cache.backends.locmem.LocMemCache"
