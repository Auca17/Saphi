"""What can be sown in a given month (months are stored for Mendoza)."""

from .models import Plant


def sowable(month: int, kind: str = "") -> list[Plant]:
    """Filtered in Python: JSONField contains works on Postgres, not SQLite."""
    plants = Plant.objects.filter(kind=kind) if kind else Plant.objects.all()
    return [p for p in plants if month in (p.sowing_months or [])]
