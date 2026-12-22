"""The daily cron endpoint: closed by default, runs both commands."""

import pytest

from apps.core import cron

URL = "/api/cron/diario/"
SECRET = "s" * 32


@pytest.fixture
def ran(monkeypatch):
    calls = []
    monkeypatch.setattr(cron, "call_command", calls.append)
    return calls


class TestDailyCron:
    @pytest.mark.parametrize("sent", [None, "", "Bearer ", "Bearer wrong", SECRET, "Bearer ñ"])
    def test_refuses_without_the_exact_secret(self, client, settings, ran, sent):
        settings.CRON_SECRET = SECRET
        headers = {} if sent is None else {"Authorization": sent}
        assert client.get(URL, headers=headers).status_code == 401
        assert ran == []

    @pytest.mark.parametrize("sent", ["", "Bearer ", "Bearer None"])
    def test_refuses_everything_when_no_secret_is_configured(self, client, settings, ran, sent):
        settings.CRON_SECRET = ""
        assert client.get(URL, headers={"Authorization": sent}).status_code == 401
        assert ran == []

    def test_runs_both_commands(self, client, settings, ran):
        settings.CRON_SECRET = SECRET
        response = client.get(URL, headers={"Authorization": f"Bearer {SECRET}"})
        assert response.status_code == 200
        assert ran == ["purge_login_codes", "fetch_forecast"]
        assert response.json() == {"purge_login_codes": "ok", "fetch_forecast": "ok"}
        assert "no-store" in response["Cache-Control"]

    def test_one_failure_is_reported_and_does_not_stop_the_rest(
        self, client, settings, monkeypatch
    ):
        settings.CRON_SECRET = SECRET
        calls = []

        def fail_first(name):
            calls.append(name)
            if name == "purge_login_codes":
                raise RuntimeError("private detail")

        monkeypatch.setattr(cron, "call_command", fail_first)
        response = client.get(URL, headers={"Authorization": f"Bearer {SECRET}"})
        assert response.status_code == 500
        assert calls == ["purge_login_codes", "fetch_forecast"]
        assert response.json() == {"purge_login_codes": "failed", "fetch_forecast": "ok"}
        assert b"private detail" not in response.content

    def test_post_is_not_allowed(self, client, settings, ran):
        settings.CRON_SECRET = SECRET
        response = client.post(URL, headers={"Authorization": f"Bearer {SECRET}"})
        assert response.status_code == 405
        assert ran == []
