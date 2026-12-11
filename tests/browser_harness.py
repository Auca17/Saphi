"""Shared harness for the ``@pytest.mark.browser`` suites.

Two pieces, both built on the CDP client in ``scripts/measure_viewport.py``:

- ``DevServer``: a ``runserver`` on 127.0.0.1:8024 with ``DEBUG=True`` and
  a throwaway sqlite database under a temp dir (migrate runs against it
  first). If 8024 already answers ``/healthz`` the running server is
  reused instead — ``manage`` then runs against the default dev
  database, like the QA scripts do. The spawned server's stdout is
  captured so the login-code journey can read the console email.
- ``chrome()`` / ``open_tab()``: headless Chrome with a dedicated temp
  ``--user-data-dir``, one tab per call, an error trap
  (``window.__qaErrors`` collects uncaught errors, rejections and
  ``console.error``) and optional ``prefers-reduced-motion`` emulation.

Chrome is killed via its own ``Popen`` object (never by image name), the
server via terminate on the spawned process only.
"""

import contextlib
import os
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from measure_viewport import CHROME, Cdp, launch_chrome, wait_for  # noqa: E402

PORT = 8024
BASE = f"http://127.0.0.1:{PORT}"
CHROME_EXISTS = Path(CHROME).exists()

# Collects page errors the journeys assert on. Network failures surface
# through Log events, not console.error — offline journeys stay honest.
ERROR_TRAP_JS = """
window.__qaErrors = [];
window.addEventListener('error', e => __qaErrors.push(String(e.message || e)));
window.addEventListener('unhandledrejection',
    e => __qaErrors.push('unhandled rejection: ' + String(e.reason)));
const __qaErr = console.error.bind(console);
console.error = (...a) => { __qaErrors.push(a.map(String).join(' ')); __qaErr(...a); };
"""


def healthz_ok() -> bool:
    try:
        return urllib.request.urlopen(f"{BASE}/healthz", timeout=2).status == 200  # noqa: S310
    except OSError:
        return False


class DevServer:
    """runserver on :8024 with DEBUG + a temp sqlite DB; stdout captured."""

    own = True

    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        db = Path(self._tmp.name) / "qa.sqlite3"
        self.env = {
            **os.environ,
            "DEBUG": "True",
            "DATABASE_URL": f"sqlite:///{db}",
            "PYTHONUNBUFFERED": "1",
        }
        self.stdout: list[str] = []
        self.proc = None

    def manage(self, *args) -> str:
        out = subprocess.run(  # noqa: S603 - fixed argv, no shell
            [sys.executable, "manage.py", *args],
            capture_output=True,
            text=True,
            check=True,
            env=self.env,
        )
        return out.stdout.strip()

    def start(self):
        self.manage("migrate")
        self.proc = subprocess.Popen(  # noqa: S603 - fixed argv, no shell
            [sys.executable, "manage.py", "runserver", f"127.0.0.1:{PORT}", "--noreload"],
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        threading.Thread(target=self._pump, daemon=True).start()
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError("dev server exited early:\n" + "".join(self.stdout[-40:]))
            if healthz_ok():
                return
            time.sleep(0.3)
        raise RuntimeError("dev server did not answer /healthz in 30s")

    def _pump(self):
        for line in self.proc.stdout:
            self.stdout.append(line)

    def console_mail_since(self, marker: int) -> str:
        """Server stdout lines appended after ``marker`` (the console email)."""
        return "".join(self.stdout[marker:])

    def stop(self):
        if self.proc is not None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=10)
        self._tmp.cleanup()


class ReusedServer(DevServer):
    """An already-running server on :8024 — nothing to start or kill.

    ``manage`` runs with the ambient env so it hits the same default
    database that server is using; stdout is unavailable, so the
    login-code journey has to skip.
    """

    own = False

    def __init__(self):
        self.env = os.environ.copy()
        self.stdout = []
        self.proc = None

    def start(self):
        pass

    def stop(self):
        pass


@contextlib.contextmanager
def chrome():
    """Headless Chrome with a temp profile; yields the Cdp client."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        proc, ws_url = launch_chrome(tmp)
        cdp = Cdp(ws_url)
        try:
            yield cdp
        finally:
            try:
                cdp.call("Browser.close")
            except Exception:  # noqa: S110 - terminate() is the fallback
                pass
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=10)


def open_tab(cdp, url, cookie=None, dark=False, reduced_motion=False, width=375, height=800):
    """New tab at ``url`` emulating a phone; returns (target_id, session_id)."""
    target = cdp.call("Target.createTarget", {"url": "about:blank"})["targetId"]
    s = cdp.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
    cdp.call(
        "Emulation.setDeviceMetricsOverride",
        {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": True},
        s,
    )
    cdp.call("Page.enable", session=s)
    cdp.call("Network.enable", session=s)
    cdp.call("Page.addScriptToEvaluateOnNewDocument", {"source": ERROR_TRAP_JS}, s)
    if reduced_motion:
        cdp.call(
            "Emulation.setEmulatedMedia",
            {"features": [{"name": "prefers-reduced-motion", "value": "reduce"}]},
            s,
        )
    if cookie:
        cdp.call(
            "Network.setCookie",
            {
                "name": "sessionid",
                "value": cookie,
                "domain": "127.0.0.1",
                "path": "/",
                "httpOnly": True,
                "sameSite": "Lax",
            },
            s,
        )
    sep = "&" if "?" in url else "?"
    cdp.call("Page.navigate", {"url": f"{url}{sep}theme={'dark' if dark else 'light'}"}, s)
    wait_for(cdp, s, 'document.readyState === "complete"')
    time.sleep(0.3)
    return target, s


def close_tab(cdp, target):
    cdp.call("Target.closeTarget", {"targetId": target})


def page_errors(cdp, s) -> list[str]:
    return cdp.eval("window.__qaErrors || []", s) or []


def wait_true(cdp, s, expr, timeout=8.0, msg=""):
    if not wait_for(cdp, s, expr, timeout):
        raise AssertionError(msg or f"timed out waiting for: {expr}")
