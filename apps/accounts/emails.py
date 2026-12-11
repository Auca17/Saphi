"""Outgoing mail: login codes, the welcome and the deletion confirmation.

Every transactional send is multipart — a plain-text part plus a light HTML
part from templates/email/, built on a table layout with inline CSS so it
renders in Gmail, Outlook and Apple Mail. The Saphi leaf mark rides along as
a tiny CID PNG inside a multipart/related message: Gmail blocks external
images and inline SVG alike, so the mark is attached, not referenced.
"""

from email.mime.image import MIMEImage
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone
from django.utils.translation import gettext as _

# Referenced as <img src="cid:saphi-leaf"> inside the email templates.
LEAF_CID = "saphi-leaf"
LEAF_STATIC = "icons/email-leaf.png"


def _send(template, subject, to_email, context=None):
    """Render templates/email/<template>.txt + .html and send both parts."""
    context = {
        "founder_email": settings.FOUNDER_CONTACT_EMAIL,
        "site_url": settings.SITE_URL,
        **(context or {}),
    }
    text = render_to_string(f"email/{template}.txt", context).strip()
    html = render_to_string(f"email/{template}.html", context)
    message = EmailMultiAlternatives(subject=subject, body=text, to=[to_email])
    message.attach_alternative(html, "text/html")
    path = finders.find(LEAF_STATIC)
    if path:
        # CID images resolve under multipart/related; a plain mixed
        # attachment would sit next to the body, not inside it.
        leaf = MIMEImage(Path(path).read_bytes())
        leaf.add_header("Content-ID", f"<{LEAF_CID}>")
        leaf.add_header("Content-Disposition", "inline", filename="saphi-leaf.png")
        message.mixed_subtype = "related"
        message.attach(leaf)
    return message.send()


def send_login_code(email, code):
    """Send the 6-digit sign-in code. Rioplatense, short."""
    _send(
        "login_code",
        # the code stays out of the subject — notifications and lockscreen
        # previews shouldn't leak it
        subject=_("Tu código para entrar a Saphi"),
        to_email=email,
        context={"code": code},
    )


def send_welcome(user):
    """Welcome after the first sign-in — sent once, stamped on the user.

    The stamp lands after a successful send, so a transient mail failure
    lets the next first-time path retry instead of losing the welcome.
    Returns True when the email went out.
    """
    if user.welcome_sent_at:
        return False
    _send("welcome", _("¡Ya sos parte de Saphi!"), user.email)
    type(user).objects.filter(pk=user.pk, welcome_sent_at__isnull=True).update(
        welcome_sent_at=timezone.now()
    )
    return True


def send_account_deleted(email):
    """Goodbye confirmation sent after the account is fully erased."""
    _send("account_deleted", _("Tu cuenta de Saphi quedó borrada"), email)
