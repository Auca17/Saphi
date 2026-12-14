"""Login views: email -> 6-digit code -> session.

Two screens, /entrar/ and /entrar/codigo/. The pending email and a validated
``next`` target live in the session between the two steps. Nothing in the
flow reveals whether an email already has an account.
"""

from django.conf import settings
from django.contrib.auth import get_user_model, login, logout
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .emails import send_login_code, send_welcome
from .forms import CodeForm, EmailForm
from .models import EmailLoginCode
from .rate_limit import client_ip, code_request_limited, verify_attempt_limited

User = get_user_model()

PENDING_EMAIL_KEY = "accounts_pending_email"
DEMO_CODE_KEY = "accounts_demo_code"
NEXT_KEY = "accounts_next"

TOO_MANY_REQUESTS = _("Demasiados intentos. Esperá unos minutos y probá de nuevo.")
INVALID_CODE = _("Ese código no es válido o ya venció. Pedí uno nuevo.")


def _is_htmx(request):
    return request.headers.get("HX-Request") == "true"


def _redirect(request, url):
    """Plain redirect for normal posts, HX-Redirect for HTMX requests."""
    if _is_htmx(request):
        response = HttpResponse()
        response["HX-Redirect"] = url
        return response
    return redirect(url)


def _store_next(request):
    """Remember a safe, same-host ``next`` target in the session."""
    candidate = request.GET.get("next") or request.POST.get("next") or ""
    if candidate.startswith("/") and url_has_allowed_host_and_scheme(
        candidate, allowed_hosts={request.get_host()}
    ):
        request.session[NEXT_KEY] = candidate


@require_http_methods(["GET", "POST"])
def entrar(request):
    """Ask for a code: validate the email, rate-limit, issue + send."""
    if request.user.is_authenticated:
        return _redirect(request, "/inicio/")
    _store_next(request)

    form = EmailForm(request.POST or None)
    error = None
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"]
        if code_request_limited(email, client_ip(request)):
            error = TOO_MANY_REQUESTS
        else:
            # Inactive users get the identical response — but no code is
            # issued and nothing is emailed.
            if not User.objects.filter(email=email, is_active=False).exists():
                code = EmailLoginCode.issue(email)
                send_login_code(email, code)
                if settings.DEBUG:
                    # Local demo only: there is no mail provider, so the
                    # code page shows it. Never set when DEBUG is off.
                    request.session[DEMO_CODE_KEY] = code
            request.session[PENDING_EMAIL_KEY] = email
            return _redirect(request, "/entrar/codigo/")

    template = "accounts/_email_form.html" if _is_htmx(request) else "accounts/entrar.html"
    return render(request, template, {"form": form, "error": error})


@require_http_methods(["GET", "POST"])
def codigo(request):
    """Verify the code; on success start the session (creating the account)."""
    email = request.session.get(PENDING_EMAIL_KEY)
    if not email:
        return redirect("/entrar/")

    form = CodeForm(request.POST or None)
    error = None
    if request.method == "POST" and form.is_valid():
        if verify_attempt_limited(email, client_ip(request)):
            result = EmailLoginCode.Result.LOCKED
        else:
            row = EmailLoginCode.objects.filter(email=email).first()
            result = row.verify(form.cleaned_data["code"]) if row else EmailLoginCode.Result.INVALID
        if result == EmailLoginCode.Result.OK:
            # create_user, not get_or_create: it sets an unusable password.
            user = User.objects.filter(email=email).first()
            created = user is None
            if created:
                user = User.objects.create_user(email)
            if user.is_active:
                login(request, user)
                if created:
                    send_welcome(user)
                request.session.pop(PENDING_EMAIL_KEY, None)
                request.session.pop(DEMO_CODE_KEY, None)
                next_url = request.session.pop(NEXT_KEY, "")
                return _redirect(request, next_url or "/inicio/")
            # deactivated after the code was issued — never log in
            result = EmailLoginCode.Result.INVALID
        error = TOO_MANY_REQUESTS if result == EmailLoginCode.Result.LOCKED else INVALID_CODE

    template = "accounts/_code_form.html" if _is_htmx(request) else "accounts/codigo.html"
    demo_code = request.session.get(DEMO_CODE_KEY) if settings.DEBUG else None
    return render(
        request,
        template,
        {"email": email, "form": form, "error": error, "demo_code": demo_code},
    )


DEMO_EMAIL = "demo@saphi.app"


@require_GET
def demo(request):
    """Local demo only: log straight into the seeded demo account. 404 unless DEBUG."""
    if not settings.DEBUG:
        raise Http404
    user, _created = get_user_model().objects.get_or_create(email=DEMO_EMAIL)
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return redirect("/inicio/")


@require_POST
def salir(request):
    """Log out — POST only, so it can never be triggered by a link.

    Lands on /salida/, a page that wipes the service worker caches before
    anything else: cached authenticated pages must not survive the session.
    """
    logout(request)
    return _redirect(request, "/salida/")


@require_GET
def salida(request):
    """Post-logout page: clears the SW caches, then links back home."""
    return render(request, "accounts/salida.html")
