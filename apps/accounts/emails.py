"""Outgoing mail for the login flow."""

from django.core.mail import send_mail
from django.utils.translation import gettext


def send_login_code(email, code):
    """Send the 6-digit sign-in code. Plain text, Rioplatense, short."""
    send_mail(
        # the code stays out of the subject — notifications and lockscreen
        # previews shouldn't leak it
        subject=gettext("Tu código para entrar a Saphi"),
        message=(
            gettext("Usá este código para entrar a Saphi:")
            + f"\n\n{code}\n\n"
            + gettext("Vence en 10 minutos. Si no lo pediste vos, ignorá este correo.")
        ),
        from_email=None,  # DEFAULT_FROM_EMAIL
        recipient_list=[email],
    )
