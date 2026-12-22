"""Custom user model: email is the identifier and there is no password login.

Regular users sign in with a one-time email code (see views.py), so they never
get a usable password. The password field stays for staff only: superusers
still authenticate against the admin with email + password.
"""

import secrets
from datetime import timedelta

from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.db.models import F
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.waitlist.models import Zone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra_fields):
        # normalize_email only lowercases the domain; emails are our unique
        # key, so the whole address is lowercased for a canonical form.
        email = self.normalize_email(email).lower()
        if not email:
            raise ValueError("The email address must be set")
        user = self.model(email=email, **extra_fields)
        if password is None:
            user.set_unusable_password()
        else:
            user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email, password=None, **extra_fields):
        if password is None:
            raise ValueError("Superusers need a password for the admin")
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_joined = models.DateTimeField(default=timezone.now)
    # M4: the user's zone drives the forecast shown on Inicio. Nullable —
    # Inicio shows a "Tu zona" picker while it is unset.
    zone = models.CharField(max_length=32, choices=Zone.choices, null=True, blank=True)
    # Guided first-run onboarding: pending until the user finishes or
    # skips it; replaying from Perfil -> Ajustes sets it back to pending.
    onboarding = models.CharField(
        max_length=8,
        choices=[("pending", _("Pendiente")), ("done", _("Hecha")), ("skipped", _("Salteada"))],
        default="pending",
    )
    # One-time coach mark shown on the first sandbox after onboarding.
    coach_mark = models.BooleanField(default=False)
    # Stamp for the one-time welcome email sent after the first sign-in;
    # null means it has not gone out yet.
    welcome_sent_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.email

    @property
    def handle(self):
        """What the side menu calls the person: the email before the @."""
        return self.email.partition("@")[0]


class EmailLoginCode(models.Model):
    """A one-time 6-digit sign-in code for an email address.

    The plaintext code only exists in the email; at rest we keep a salted
    hash (Django's default hasher) and compare with check_password, which is
    constant-time. Codes expire after TTL and are deleted on success
    (single use) or blocked once attempts reaches MAX_ATTEMPTS.
    """

    TTL = timedelta(minutes=10)
    MAX_ATTEMPTS = 5

    class Result(models.TextChoices):
        OK = "ok", "OK"
        INVALID = "invalid", "Invalid"
        LOCKED = "locked", "Locked"

    email = models.EmailField(unique=True)
    code_hash = models.CharField(max_length=128)
    attempts = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    @classmethod
    def issue(cls, email):
        """Create (or replace) the code for an email; returns the plaintext."""
        code = f"{secrets.randbelow(1_000_000):06d}"
        cls.objects.update_or_create(
            email=email.strip().lower(),
            defaults={
                "code_hash": make_password(code),
                "attempts": 0,
                "expires_at": timezone.now() + cls.TTL,
            },
        )
        return code

    @property
    def is_expired(self):
        return timezone.now() >= self.expires_at

    @property
    def is_locked(self):
        return self.attempts >= self.MAX_ATTEMPTS

    def verify(self, candidate):
        """Verify a submitted code; returns a Result value.

        Concurrency-safe: the attempt is first spent with a conditional
        atomic UPDATE (attempts < MAX_ATTEMPTS), so two requests holding
        stale copies can never exceed the budget. A successful check then
        deletes the row and accepts only when exactly that one row was
        deleted — under a race only one request consumes the code.
        """
        if self.is_locked or self.is_expired:
            return self.Result.LOCKED if self.is_locked else self.Result.INVALID
        bumped = (
            type(self)
            .objects.filter(pk=self.pk, attempts__lt=self.MAX_ATTEMPTS)
            .update(attempts=F("attempts") + 1)
        )
        if bumped == 0:
            # Either the budget was already spent or the row is gone.
            return self.Result.LOCKED
        # Sync the counter other requests may have touched concurrently.
        self.attempts = (
            type(self).objects.filter(pk=self.pk).values_list("attempts", flat=True).first()
            or self.MAX_ATTEMPTS
        )
        if check_password(str(candidate), self.code_hash):
            deleted, _ = type(self).objects.filter(pk=self.pk).delete()
            return self.Result.OK if deleted == 1 else self.Result.INVALID
        return self.Result.LOCKED if self.is_locked else self.Result.INVALID

    def __str__(self):
        return f"login code for {self.email}"


class RateLimitCounter(models.Model):
    """One fixed-window rate-limit bucket; incremented atomically with F().

    Lives in the database instead of the cache: Django's DatabaseCache
    re-arms the default timeout on every incr, which shortened windows.
    """

    key = models.CharField(max_length=128, unique=True)
    count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(db_index=True)

    def __str__(self):
        return f"{self.key}={self.count}"
