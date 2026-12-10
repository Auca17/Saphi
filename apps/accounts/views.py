"""Login views: email -> 6-digit code -> session.

Two screens, /entrar/ and /entrar/codigo/. The pending email and a validated
``next`` target live in the session between the two steps. Nothing in the
flow reveals whether an email already has an account.
"""

from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_GET, require_http_methods

from .emails import send_login_code
from .forms import CodeForm, EmailForm
from .models import EmailLoginCode
from .rate_limit import client_ip, code_request_limited

PENDING_EMAIL_KEY = "accounts_pending_email"
NEXT_KEY = "accounts_next"

TOO_MANY_REQUESTS = _("Demasiados intentos. Esperá unos minutos y probá de nuevo.")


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
            code = EmailLoginCode.issue(email)
            send_login_code(email, code)
            request.session[PENDING_EMAIL_KEY] = email
            return _redirect(request, "/entrar/codigo/")

    template = "accounts/_email_form.html" if _is_htmx(request) else "accounts/entrar.html"
    return render(request, template, {"form": form, "error": error})


@require_GET
def codigo(request):
    """Code-entry screen; needs a pending email from the previous step."""
    email = request.session.get(PENDING_EMAIL_KEY)
    if not email:
        return redirect("/entrar/")
    return render(request, "accounts/codigo.html", {"email": email, "form": CodeForm()})
