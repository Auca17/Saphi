"""Template helpers for the Inicio weather summary."""

from django import template
from django.utils import timezone
from django.utils.formats import date_format

register = template.Library()


@register.filter
def week_mentions(days):
    """Upcoming alert days as short mentions for the 'Esta semana' line.

    Input: the inicio view's day dicts (date, alerts, primary). Returns
    [{'date': <iso>, 'text': 'granizo el lunes'}, ...] for days after
    today that carry an alert — today already shows its own rows.
    """
    today = timezone.localdate()
    out = []
    for d in days or []:
        if not d.get("alerts") or d["date"] <= today:
            continue
        label = d["primary"].lower() if d["primary"].lower() != "zonda" else "Zonda"
        if (d["date"] - today).days == 1:
            when = "mañana"
        else:
            when = f"el {date_format(d['date'], 'l').lower()}"
        out.append({"date": d["date"].isoformat(), "text": f"{label} {when}"})
    return out
