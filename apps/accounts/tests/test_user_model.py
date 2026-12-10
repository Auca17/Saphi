"""Custom user model: email as username, passwordless, admin integration."""

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError

User = get_user_model()

pytestmark = pytest.mark.django_db


class TestSettings:
    def test_auth_user_model_points_to_accounts_user(self):
        assert settings.AUTH_USER_MODEL == "accounts.User"
        assert User._meta.app_label == "accounts"
        assert User._meta.model_name == "user"

    def test_username_field_is_email(self):
        assert User.USERNAME_FIELD == "email"


class TestCreateUser:
    def test_create_user_with_email_only(self):
        user = User.objects.create_user("vecina@example.com")
        assert user.pk is not None
        assert user.email == "vecina@example.com"
        assert user.is_active
        assert not user.is_staff
        assert not user.is_superuser
        assert user.date_joined is not None

    def test_regular_user_has_no_usable_password(self):
        user = User.objects.create_user("vecina@example.com")
        assert not user.has_usable_password()
        assert not user.check_password("anything")

    def test_email_is_normalized(self):
        user = User.objects.create_user("Vecina@Example.COM")
        assert user.email == "vecina@example.com"

    def test_email_must_be_unique(self):
        User.objects.create_user("vecina@example.com")
        with pytest.raises(IntegrityError):
            User.objects.create_user("VECINA@example.com")

    def test_email_is_required(self):
        with pytest.raises((TypeError, ValueError)):
            User.objects.create_user("")


class TestCreateSuperuser:
    def test_superuser_gets_staff_flags_and_a_usable_password(self):
        user = User.objects.create_superuser("founder@example.com", password="secret-123")
        assert user.is_staff
        assert user.is_superuser
        assert user.is_active
        assert user.has_usable_password()
        assert user.check_password("secret-123")

    def test_superuser_password_is_required(self):
        with pytest.raises((TypeError, ValueError)):
            User.objects.create_superuser("founder@example.com")

    def test_superuser_can_authenticate(self, client):
        User.objects.create_superuser("founder@example.com", password="secret-123")
        assert client.login(username="founder@example.com", password="secret-123")


class TestAdmin:
    @pytest.fixture
    def admin_client(self, client):
        user = User.objects.create_superuser("founder@example.com", password="x" * 12)
        client.force_login(user)
        return client

    def test_user_changelist_renders(self, admin_client):
        User.objects.create_user("vecina@example.com")
        response = admin_client.get("/admin/accounts/user/")
        assert response.status_code == 200
        assert "vecina@example.com" in response.content.decode()

    def test_user_add_form_renders(self, admin_client):
        response = admin_client.get("/admin/accounts/user/add/")
        assert response.status_code == 200

    def test_user_change_form_renders(self, admin_client):
        user = User.objects.create_user("vecina@example.com")
        response = admin_client.get(f"/admin/accounts/user/{user.pk}/change/")
        assert response.status_code == 200

    def test_admin_login_works_with_email_and_password(self, client):
        User.objects.create_superuser("founder@example.com", password="secret-123")
        response = client.post(
            "/admin/login/",
            {"username": "founder@example.com", "password": "secret-123", "next": "/admin/"},
        )
        assert response.status_code == 302
        assert response.wsgi_request.user.is_authenticated
