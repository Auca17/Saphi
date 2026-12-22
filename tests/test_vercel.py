"""Vercel deployment: settings derived from its env, and the build step."""

import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
from django.urls import resolve

from scripts import vercel_build

ROOT = Path(__file__).resolve().parent.parent
VERCEL = {
    "VERCEL": "1",
    "DEBUG": "false",
    "DJANGO_SECRET_KEY": "x" * 50,
    "DATABASE_URL": "postgresql://u:p@db.example.com:6543/postgres",
    "EMAIL_URL": "smtp+tls://user:pass@smtp.example.com:587",
    "VERCEL_URL": "saphi-abc.vercel.app",
    "VERCEL_BRANCH_URL": "saphi-git-x.vercel.app",
    "VERCEL_PROJECT_PRODUCTION_URL": "saphi.vercel.app",
    "ALLOWED_HOSTS": "saphi.example",
    "SITE_URL": "",
}
PROBE = """
import json
from django.conf import settings as s
db = s.DATABASES["default"]
print(json.dumps({
    "hosts": s.ALLOWED_HOSTS, "hops": s.TRUSTED_PROXY_HOPS, "site": s.SITE_URL,
    "age": db["CONN_MAX_AGE"], "cursors": db.get("DISABLE_SERVER_SIDE_CURSORS"),
    "ssl": db.get("OPTIONS", {}).get("sslmode"), "engine": db["ENGINE"],
}))
"""


def load(**overrides):
    env = {k: v for k, v in os.environ.items() if k != "TRUSTED_PROXY_HOPS"}
    env |= {"DJANGO_SETTINGS_MODULE": "config.settings", **VERCEL, **overrides}
    return subprocess.run(
        [sys.executable, "-c", PROBE], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60
    )


class TestSettings:
    def test_vercel_defaults(self):
        result = load()
        assert result.returncode == 0, result.stderr
        got = json.loads(result.stdout)
        assert got == {
            "hosts": [
                "saphi.example",
                "saphi.vercel.app",
                "saphi-git-x.vercel.app",
                "saphi-abc.vercel.app",
            ],
            "hops": 1,
            "site": "https://saphi.vercel.app",
            "age": 0,
            "cursors": True,
            "ssl": "require",
            "engine": "django.db.backends.postgresql",
        }

    @pytest.mark.parametrize("name", ["DJANGO_SECRET_KEY", "DATABASE_URL"])
    def test_refuses_to_boot_without_a_required_value(self, name):
        result = load(**{name: ""})
        assert result.returncode != 0
        assert f"{name} is required on Vercel" in result.stderr

    def test_other_hosts_keep_their_behavior(self):
        got = json.loads(load(VERCEL="").stdout)
        assert got["hosts"] == ["saphi.example"]
        assert (got["hops"], got["site"], got["age"]) == (0, "", 600)
        assert got["ssl"] is None and not got["cursors"]


class TestBuildStep:
    @pytest.fixture
    def ran(self, monkeypatch):
        calls = []
        monkeypatch.setattr(
            vercel_build.subprocess, "run", lambda args, **kwargs: calls.append(args[2:])
        )
        monkeypatch.setenv("CRON_SECRET", "s" * 32)
        return calls

    @pytest.mark.parametrize("target", ["preview", "development", ""])
    def test_only_production_touches_the_database(self, monkeypatch, ran, target):
        monkeypatch.setenv("VERCEL_ENV", target)
        assert vercel_build.main() == 0
        assert ran == []

    def test_production_migrates_and_creates_the_cache_table(self, monkeypatch, ran):
        monkeypatch.setenv("VERCEL_ENV", "production")
        assert vercel_build.main() == 0
        assert ran == [["migrate", "--noinput"], ["createcachetable"]]

    def test_production_needs_the_cron_secret(self, monkeypatch, ran):
        monkeypatch.setenv("VERCEL_ENV", "production")
        monkeypatch.delenv("CRON_SECRET")
        assert vercel_build.main() == 1
        assert ran == []


def test_config_points_at_real_things():
    config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    job = config["schedules"]["daily-housekeeping"]
    assert resolve(job["path"]).url_name == "cron_daily"
    assert job["requestMethod"] == "GET"
    scripts = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    build = scripts["tool"]["vercel"]["scripts"]["build"].split()
    assert (ROOT / build[1]).is_file()
