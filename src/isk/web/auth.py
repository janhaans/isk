"""Authenticatie en rollen in de weblaag (FR-130 t/m FR-133, NFR-012, NFR-015, ADR-005).

In `header`-modus komt de gebruikersnaam uit de header die IIS zet, en alleen van een vertrouwd
proxyadres. In `dev`-modus kiest de ontwikkelaar een naam zonder wachtwoord (FR-131); de
configuratie weigert die modus in productie.
"""

from collections.abc import Callable
from functools import wraps
from typing import Any, cast

from flask import (
    Blueprint,
    abort,
    current_app,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.wrappers import Response

from isk.config import AuthMode, Config
from isk.domain.codes import Rol
from isk.services.context import Actor
from isk.services.errors import NotAuthorizedError, ServiceError
from isk.services.users import list_users, resolve_user

DEV_SESSION_KEY = "dev_gebruiker"
OPEN_ENDPOINTS = frozenset({"static", "auth.dev_login"})
"""Endpoints die zonder aangemelde gebruiker bereikbaar zijn."""

bp = Blueprint("auth", __name__)


def _config() -> Config:
    config: Config = current_app.extensions["isk.config"]
    return config


def _header_user(config: Config) -> str:
    # NFR-015: alleen IIS (een vertrouwd proxyadres) mag zeggen wie de gebruiker is.
    if request.remote_addr not in config.auth.trusted_proxies:
        abort(403, "Verzoeken moeten via de reverse proxy (IIS) binnenkomen.")
    naam = request.headers.get(config.auth.header, "").strip()
    if not naam:
        abort(403, "Er is geen aangemelde gebruiker doorgegeven.")
    return naam


def load_user() -> Response | None:
    """Bepaal vóór elk verzoek de gebruiker en zet die in `g.actor`.

    Returns:
        Een doorverwijzing naar de aanmeldpagina (dev-modus), of None.
    """
    g.actor = None
    if request.endpoint in OPEN_ENDPOINTS:
        return None
    config = _config()
    if config.auth.mode is AuthMode.HEADER:
        naam = _header_user(config)
    else:
        naam = session.get(DEV_SESSION_KEY, "")
        if not naam:
            return redirect(url_for("auth.dev_login", volgende=request.path))
    try:
        g.actor = resolve_user(current_app.extensions["isk.sessions"], naam)
    except NotAuthorizedError as exc:
        session.pop(DEV_SESSION_KEY, None)
        abort(403, str(exc))
    return None


def current_actor() -> Actor:
    """Geef de aangemelde gebruiker.

    Returns:
        De gebruiker van dit verzoek.
    """
    actor: Actor = g.actor
    return actor


def requires_role[F: Callable[..., Any]](minimaal: Rol) -> Callable[[F], F]:
    """NFR-012: decorator die een route alleen toestaat vanaf een rol (HTTP 403 anders).

    Args:
        minimaal: De benodigde rol.

    Returns:
        De decorator.
    """

    def decorator(view: F) -> F:
        @wraps(view)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            if not current_actor().has_role(minimaal):
                abort(403, f"Voor deze actie is de rol {minimaal.value} nodig.")
            return view(*args, **kwargs)

        wrapper.minimale_rol = minimaal  # type: ignore[attr-defined]
        return cast(F, wrapper)

    return decorator


def _safe_next(volgende: str | None) -> str:
    # Alleen een pad binnen de applicatie, nooit een externe URL.
    if volgende and volgende.startswith("/") and not volgende.startswith("//"):
        return volgende
    return url_for("products.index")


@bp.route("/dev/aanmelden", methods=["GET", "POST"])
def dev_login() -> Response | str:
    """FR-131: aanmelden in de dev-modus door een gebruikersnaam te kiezen.

    Returns:
        De aanmeldpagina of een doorverwijzing.
    """
    if _config().auth.mode is not AuthMode.DEV:
        abort(404)
    volgende = request.values.get("volgende")
    fout = None
    if request.method == "POST":
        naam = request.form.get("gebruikersnaam", "").strip()
        try:
            resolve_user(current_app.extensions["isk.sessions"], naam)
        except ServiceError as exc:
            fout = str(exc)
        else:
            session[DEV_SESSION_KEY] = naam
            return redirect(_safe_next(volgende))
    gebruikers = list_users(current_app.extensions["isk.sessions"])
    return render_template(
        "auth/dev_login.html", gebruikers=gebruikers, fout=fout, volgende=volgende
    )


@bp.post("/dev/afmelden")
def dev_logout() -> Response:
    """Afmelden in de dev-modus.

    Returns:
        Een doorverwijzing naar de aanmeldpagina.
    """
    session.pop(DEV_SESSION_KEY, None)
    return redirect(url_for("auth.dev_login"))
