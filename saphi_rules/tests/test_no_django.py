"""saphi_rules must stay importable without Django (or any third-party dep):
the sandbox JSON endpoints, the catalog adapter and future jobs all use it,
but the package itself is pure Python."""

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_imports_without_django():
    code = (
        "import saphi_rules, sys; "
        "bad = [m for m in sys.modules if m == 'django' or m.startswith('django.')]; "
        "assert not bad, bad"
    )
    subprocess.run([sys.executable, "-c", code], check=True, cwd=REPO_ROOT)


def test_source_has_no_django_imports():
    pkg = REPO_ROOT / "saphi_rules"
    for py in pkg.glob("*.py"):
        text = py.read_text(encoding="utf-8")
        assert "import django" not in text
        assert "from django" not in text
