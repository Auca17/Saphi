"""Fixtures for the browser suites (``-m browser``).

``qa`` brings up (or reuses) the dev server on :8024, seeds it through
``dev_qa_seed`` and returns a context with the seed JSON + a session
cookie. ``cdp`` launches headless Chrome once per session and skips when
the binary is absent.
"""

import json

import browser_harness as bh
import pytest

QA_EMAIL = "qa-e2e@saphi.test"


def pytest_collection_modifyitems(config, items):
    """Browser tests are opt-in: skip them unless -m mentions 'browser'."""
    if "browser" in (config.option.markexpr or ""):
        return
    skip = pytest.mark.skip(reason="browser tests are opt-in: run with -m browser")
    for item in items:
        if item.get_closest_marker("browser"):
            item.add_marker(skip)


class QaContext:
    def __init__(self, server, seed, cookie):
        self.server = server
        self.base = bh.BASE
        self.seed = seed
        self.cookie = cookie

    def url(self, path):
        return f"{self.base}{path}"


@pytest.fixture(scope="session")
def qa():
    pytest.importorskip("websocket")
    server = bh.DevServer() if not bh.healthz_ok() else bh.ReusedServer()
    if server.own:
        server.start()
    seed = json.loads(server.manage("dev_qa_seed", "--email", QA_EMAIL))
    cookie = server.manage("dev_login_cookie", "--email", QA_EMAIL)
    yield QaContext(server, seed, cookie)
    server.stop()


@pytest.fixture(scope="session")
def cdp():
    if not bh.CHROME_EXISTS:
        pytest.skip(f"headless Chrome not found at {bh.CHROME}")
    pytest.importorskip("websocket")
    with bh.chrome() as client:
        yield client
