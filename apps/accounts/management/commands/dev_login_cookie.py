"""dev_login_cookie — print a ready `sessionid` value for QA scripts.

DEBUG-only: the browser QA script (scripts/measure_viewport.py) uses this
to check the logged-in pages without a real email-code round trip. It
refuses to run when DEBUG is off so it can never mint sessions in
production.
"""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.sessions.backends.db import SessionStore
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Print a session key for --email. DEBUG only."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument(
            "--pending-email",
            action="store_true",
            help="Anonymous session that only carries accounts_pending_email "
            "(the /entrar/codigo/ step)",
        )

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("dev_login_cookie only works with DEBUG=True")
        session = SessionStore()
        if options["pending_email"]:
            session["accounts_pending_email"] = options["email"].strip().lower()
        else:
            user, _ = get_user_model().objects.get_or_create(email=options["email"].strip().lower())
            session["_auth_user_id"] = str(user.pk)
            session["_auth_user_backend"] = "django.contrib.auth.backends.ModelBackend"
            session["_auth_user_hash"] = user.get_session_auth_hash()
        session.save()
        self.stdout.write(session.session_key)
