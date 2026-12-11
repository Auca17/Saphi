"""Share links ("Compartí tu patio"): a read-only public URL per space.

The token is ``secrets.token_urlsafe(16)`` — 22 urlsafe chars, ~128 bits
of entropy, unguessable. It is stored as-is (spec allows random-unique):
the share sheet must be able to re-show the link, and the token is itself
a capability URL — there is no secret behind it to protect at rest.
Revoking ("Dejar de compartir") deletes the row; the URL then 404s.
"""

import secrets

from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from apps.spaces.models import Space

TOKEN_BYTES = 16


def _new_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


class ShareLink(models.Model):
    space = models.OneToOneField(Space, on_delete=models.CASCADE, related_name="share_link")
    token = models.CharField(max_length=32, unique=True, default=_new_token)
    # Opt-in: show the owner's first name on the public page (taken from
    # their waitlist signup; the email is never shown).
    show_name = models.BooleanField(
        _("mostrar mi nombre"),
        default=False,
        help_text=_("Muestra tu nombre en la página pública."),
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"share link for {self.space.name}"

    def get_absolute_url(self):
        return reverse("share-public", args=[self.token])

    @classmethod
    def issue(cls, space: Space, *, show_name: bool = False) -> "ShareLink":
        """Return the space's link, creating it on first use.

        Re-sharing after a revoke produces a fresh token, so an old URL
        can never come back to life.
        """
        link, _created = cls.objects.get_or_create(space=space, defaults={"show_name": show_name})
        return link
