"""The harvest log: one place that checks an entry, and what the Cosecha page
tells about the past."""

from datetime import date
from decimal import Decimal, InvalidOperation

from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.translation import gettext as _

from .models import HarvestEntry


def clean_harvest(data) -> tuple[dict, dict]:
    """(values, errors) for a new entry. Only the date is required and it
    defaults to today."""
    errors = {}
    if data.get("date") in (None, ""):
        when = timezone.localdate()
    else:
        try:
            when = parse_date(str(data["date"]))
        except ValueError:  # well formed but impossible, like 2026-02-31
            when = None
        if when is None:
            errors["date"] = _("Fecha inválida (usá AAAA-MM-DD).")
        elif when > timezone.localdate():
            errors["date"] = _("La fecha no puede ser futura.")
    amount = None
    if data.get("amount") not in (None, ""):
        if isinstance(data["amount"], bool) or not isinstance(data["amount"], int | float):
            errors["amount"] = _("La cantidad debe ser un número.")
        else:
            try:
                amount = Decimal(str(data["amount"]))
            except InvalidOperation:
                errors["amount"] = _("La cantidad debe ser un número.")
            else:
                # NaN gets here from a form or from JSON and cannot be compared
                if not amount.is_finite() or not Decimal(0) < amount <= Decimal(99999):
                    errors["amount"] = _("La cantidad debe ser mayor que 0.")
    unit = data.get("unit") or HarvestEntry.Unit.UNIDADES
    if unit not in HarvestEntry.Unit.values:
        errors["unit"] = _("Opción inválida.")
    return {
        "date": when,
        "amount": amount,
        "unit": unit,
        "note": str(data.get("note") or "")[:200],
    }, errors


def recent_harvests(user, limit: int = 5) -> list[HarvestEntry]:
    return list(
        HarvestEntry.objects.filter(placement__space__user=user).select_related("placement__plant")[
            :limit
        ]
    )


def harvests_by_month(user, today: date, months: int = 6) -> list[dict]:
    """How many harvests were noted in each of the last months, oldest first.
    Counts, not kilos: units differ and a sum would lie. Empty until two
    months have something: one lonely bar compares nothing."""
    firsts = []
    y, m = today.year, today.month
    for _i in range(months):
        firsts.append(date(y, m, 1))
        y, m = (y, m - 1) if m > 1 else (y - 1, 12)
    firsts.reverse()
    dates = (
        HarvestEntry.objects.filter(
            placement__space__user=user, date__gte=firsts[0], date__lte=today
        )
        .order_by()
        .annotate(month=TruncMonth("date"))
        .values_list("month", flat=True)
    )
    counts = dict.fromkeys(firsts, 0)
    for d in dates:
        counts[d] += 1
    if sum(1 for n in counts.values() if n) < 2:
        return []
    top = max(counts.values())
    return [{"month": k, "n": v, "pct": round(v / top * 100)} for k, v in counts.items()]
