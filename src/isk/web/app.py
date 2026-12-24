"""App factory (`create_app`), beveiligingsheaders, logging en foutpagina's.

NFR-011 (CSRF), NFR-014 (autoescape), NFR-016 (headers), NFR-033 (migraties actueel),
NFR-035/NFR-036 (logging en foutpagina met request-ID).
"""

import logging
import secrets
import time
import uuid
from logging.handlers import RotatingFileHandler

from flask import Flask, g, has_request_context, redirect, render_template, request, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy import Engine
from werkzeug.exceptions import HTTPException
from werkzeug.wrappers import Response

from isk.config import AppEnv, AuthMode, Config
from isk.domain.codes import Rol
from isk.domain.tijd import format_datum_tijd
from isk.domain.validation.rules import OPTIONAL_FIELDS
from isk.services.database import connect, open_sessions
from isk.services.errors import ConflictError, NotAuthorizedError, NotFoundError, ServiceError
from isk.web import auth
from isk.web.blueprints import databases, derived_objects, file_shares, products, vms

LOGGER_NAME = "isk"
LOG_MAX_BYTES = 10 * 1024 * 1024
LOG_BACKUPS = 10
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; form-action 'self'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
}
"""NFR-016: alleen eigen bronnen, niet inlijsten, geen MIME-sniffing."""

logger = logging.getLogger(LOGGER_NAME)


class _RequestFilter(logging.Filter):
    """Voegt request-ID, gebruiker en route toe aan elke logregel (NFR-035)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if has_request_context():
            actor = getattr(g, "actor", None)
            record.request_id = getattr(g, "request_id", "-")
            record.gebruiker = actor.gebruikersnaam if actor else "-"
            record.route = request.path
        else:
            record.request_id = record.gebruiker = record.route = "-"
        return True


def configure_logging(config: Config) -> None:
    """NFR-035: roterend applicatielog (10 MB × 10) met request-ID, gebruiker en route.

    Args:
        config: De configuratie (map en niveau).
    """
    config.logging.dir.mkdir(parents=True, exist_ok=True)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    handler = RotatingFileHandler(
        config.logging.dir / "isk.log",
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUPS,
        encoding="utf-8",
    )
    handler.addFilter(_RequestFilter())
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s [%(request_id)s] %(gebruiker)s %(route)s %(message)s"
        )
    )
    logger.addHandler(handler)
    logger.setLevel(config.logging.level)


def create_app(config: Config, engine: Engine | None = None) -> Flask:
    """Maak de Flask-applicatie.

    Args:
        config: De gevalideerde configuratie.
        engine: Een bestaande engine (tests); standaard een engine op `database.path`.

    Returns:
        De applicatie.

    Raises:
        MigrationStateError: als het databaseschema niet actueel is (NFR-033).
    """
    sessions = open_sessions(engine or connect(config.database.path))
    configure_logging(config)
    app = Flask(__name__)
    production = config.env is AppEnv.PRODUCTION
    app.config.update(
        # Zonder geheim (alleen in ontwikkeling toegestaan) geldt een sleutel per proces.
        SECRET_KEY=config.secret_key or secrets.token_hex(32),
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=production,
        WTF_CSRF_TIME_LIMIT=None,
    )
    app.extensions["isk.config"] = config
    app.extensions["isk.sessions"] = sessions
    CSRFProtect(app)
    app.jinja_env.filters["datumtijd"] = format_datum_tijd
    # Een global, want een geïmporteerde macro ziet de context processor niet.
    app.jinja_env.globals["optionele_velden"] = OPTIONAL_FIELDS
    app.context_processor(
        lambda: {"rollen": Rol, "config_auth_dev": config.auth.mode is AuthMode.DEV}
    )
    app.before_request(_start_request)
    app.before_request(auth.load_user)
    app.after_request(_finish_request)
    _register_errors(app)
    app.register_blueprint(auth.bp)
    app.register_blueprint(products.bp)
    app.register_blueprint(vms.bp)
    app.register_blueprint(file_shares.bp)
    app.register_blueprint(databases.bp)
    app.register_blueprint(derived_objects.bp)
    app.add_url_rule("/", "index", lambda: redirect(url_for("products.index")))
    return app


def _start_request() -> None:
    g.request_id = uuid.uuid4().hex[:12]
    g.started = time.perf_counter()


def _finish_request(response: Response) -> Response:
    response.headers.update(SECURITY_HEADERS)
    response.headers["X-Request-ID"] = g.get("request_id", "")
    duur = (time.perf_counter() - g.get("started", time.perf_counter())) * 1000
    logger.info("%s %s %d %.0f ms", request.method, request.path, response.status_code, duur)
    return response


def _error_page(status: int, titel: str, melding: str) -> tuple[str, int]:
    return render_template("errors/error.html", status=status, titel=titel, melding=melding), status


def _register_errors(app: Flask) -> None:
    @app.errorhandler(CSRFError)
    def csrf_error(_: CSRFError) -> tuple[str, int]:
        return _error_page(
            400, "Formulier verlopen", "Het formulier is verlopen. Laad de pagina opnieuw."
        )

    @app.errorhandler(NotAuthorizedError)
    def not_authorized(exc: NotAuthorizedError) -> tuple[str, int]:
        return _error_page(403, "Geen toegang", str(exc))

    @app.errorhandler(NotFoundError)
    def not_found(exc: NotFoundError) -> tuple[str, int]:
        return _error_page(404, "Niet gevonden", str(exc))

    @app.errorhandler(ConflictError)
    def conflict(exc: ConflictError) -> tuple[str, int]:
        return _error_page(409, "Gelijktijdige wijziging", str(exc))

    @app.errorhandler(ServiceError)
    def service_error(exc: ServiceError) -> tuple[str, int]:
        return _error_page(400, "Niet mogelijk", str(exc))

    @app.errorhandler(HTTPException)
    def http_error(exc: HTTPException) -> tuple[str, int]:
        status = exc.code or 500
        standaard = exc.description == type(exc).description
        melding = _MELDINGEN.get(status, "") if standaard else exc.description or ""
        return _error_page(status, _TITELS.get(status, "Fout"), melding)

    @app.errorhandler(Exception)
    def unexpected(exc: Exception) -> tuple[str, int]:
        # NFR-036: stacktrace in het log, de gebruiker ziet alleen het request-ID.
        logger.exception("Onverwachte fout: %s", exc)
        return _error_page(500, "Er ging iets mis", "Er is een onverwachte fout opgetreden.")


_TITELS = {
    400: "Ongeldig verzoek",
    403: "Geen toegang",
    404: "Niet gevonden",
    405: "Niet toegestaan",
}
_MELDINGEN = {
    400: "Het verzoek is ongeldig.",
    403: "U heeft geen toegang tot deze pagina.",
    404: "De gevraagde pagina bestaat niet.",
    405: "Deze actie is op deze pagina niet toegestaan.",
}
