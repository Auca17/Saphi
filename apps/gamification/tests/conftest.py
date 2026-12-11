"""Shared fixtures for the gamification tests."""

import pytest
from django.utils import timezone

from apps.spaces.models import Placement, Space


@pytest.fixture
def user(django_user_model):
    return django_user_model.objects.create_user("jardinera@example.com", onboarding="done")


@pytest.fixture
def other_user(django_user_model):
    return django_user_model.objects.create_user("otra@example.com", onboarding="done")


def backdate(obj, days):
    """Move an auto_now_add timestamp back `days` days."""
    when = timezone.now() - timezone.timedelta(days=days)
    field = "done_at" if hasattr(obj, "done_at") else "created_at"
    type(obj).objects.filter(pk=obj.pk).update(**{field: when})
    obj.refresh_from_db()
    return obj


def mk_space(user, *, days_ago=0, kind=Space.Kind.GARDEN, name="Patio", w=400, length=600):
    space = Space.objects.create(user=user, kind=kind, name=name, width_cm=w, length_cm=length)
    if days_ago:
        backdate(space, days_ago)
    return space


def mk_plant(space, slug, *, plant=None, x=100, y=100, days_ago=0, **kw):
    from apps.catalog.models import Plant

    if plant is None:
        plant = Plant.objects.get(slug=slug)
    pl = Placement.objects.create(space=space, plant=plant, x_cm=x, y_cm=y, **kw)
    if days_ago:
        backdate(pl, days_ago)
    return pl
