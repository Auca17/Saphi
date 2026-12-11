"""Shared fixtures for the share tests."""

import pytest
from django.contrib.auth import get_user_model

from apps.share.models import ShareLink
from apps.spaces.models import Space

User = get_user_model()


@pytest.fixture
def user():
    return User.objects.create_user("ana@example.com", onboarding="done")


@pytest.fixture
def other_user():
    return User.objects.create_user("otra@example.com", onboarding="done")


@pytest.fixture
def space(user):
    return Space.objects.create(user=user, name="Mi patio", width_cm=400, length_cm=600)


@pytest.fixture
def share_link(space):
    return ShareLink.issue(space)


@pytest.fixture
def auth(client, user):
    client.force_login(user)
    return client
