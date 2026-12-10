"""S4: the 'Tu zona' picker — POST /clima/zona/ saves a valid zone only."""

import pytest

pytestmark = pytest.mark.django_db


@pytest.fixture
def logged_client(client, django_user_model):
    user = django_user_model.objects.create_user("vecina@example.com", onboarding="done")
    client.force_login(user)
    return client, user


class TestSetZone:
    def test_valid_zone_is_saved(self, logged_client):
        client, user = logged_client
        response = client.post("/clima/zona/", {"zone": "lujan_de_cuyo"})
        user.refresh_from_db()
        assert user.zone == "lujan_de_cuyo"
        assert response.status_code == 302
        assert response["Location"] == "/inicio/"

    def test_invalid_zone_is_ignored(self, logged_client):
        client, user = logged_client
        client.post("/clima/zona/", {"zone": "mordor"})
        user.refresh_from_db()
        assert user.zone is None

    def test_anonymous_is_sent_to_login(self, client):
        response = client.post("/clima/zona/", {"zone": "capital"})
        assert response.status_code == 302
        assert response["Location"].startswith("/entrar/")

    def test_get_is_not_allowed(self, logged_client):
        client, _ = logged_client
        assert client.get("/clima/zona/").status_code == 405
