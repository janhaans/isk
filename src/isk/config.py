"""Configuratie laden en valideren (ADR-010).

De instellingen komen uit een TOML-bestand (`tomllib`, standaardbibliotheek); geheimen komen
uitsluitend uit omgevingsvariabelen (NFR-013). Het pad naar het bestand staat in `ISK_CONFIG`;
zonder die variabele wordt `config.toml` in de werkmap gebruikt, en als dat ook ontbreekt gelden
de ontwikkelstandaarden uit deze module.
"""

import os
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

CONFIG_ENV_VAR = "ISK_CONFIG"
SECRET_KEY_ENV_VAR = "ISK_SECRET_KEY"
DEFAULT_CONFIG_FILE = "config.toml"
MIN_SECRET_KEY_LENGTH = 32
MAX_PORT = 65535
LOG_LEVELS = frozenset({"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"})
SECTIONS = {"app", "server", "database", "auth", "logging", "backup"}


class ConfigError(Exception):
    """De configuratie is onleesbaar, onvolledig of ongeldig."""


class AppEnv(StrEnum):
    """Omgeving waarin de applicatie draait."""

    DEVELOPMENT = "development"
    PRODUCTION = "production"


class AuthMode(StrEnum):
    """Manier waarop de gebruiker wordt bepaald (ADR-005)."""

    DEV = "dev"
    HEADER = "header"


@dataclass(frozen=True)
class ServerConfig:
    """Instellingen van de WSGI-server (Waitress, NFR-010, NFR-022)."""

    host: str = "127.0.0.1"
    port: int = 8080
    threads: int = 8


@dataclass(frozen=True)
class DatabaseConfig:
    """Locatie van het SQLite-bestand (lokale schijf, §12.2)."""

    path: Path = Path("instance/isk.sqlite")


@dataclass(frozen=True)
class AuthConfig:
    """Authenticatie-instellingen (FR-130, NFR-015)."""

    mode: AuthMode = AuthMode.DEV
    header: str = "X-ISK-Remote-User"
    trusted_proxies: tuple[str, ...] = ("127.0.0.1",)


@dataclass(frozen=True)
class LoggingConfig:
    """Instellingen van het applicatielog (NFR-035)."""

    level: str = "INFO"
    dir: Path = Path("instance/logs")


@dataclass(frozen=True)
class BackupConfig:
    """Instellingen van de back-up (NFR-030)."""

    dir: Path = Path("instance/backup")
    retention_days: int = 30


@dataclass(frozen=True)
class Config:
    """Volledige, gevalideerde configuratie van de applicatie."""

    env: AppEnv = AppEnv.DEVELOPMENT
    server: ServerConfig = field(default_factory=ServerConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    auth: AuthConfig = field(default_factory=AuthConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    backup: BackupConfig = field(default_factory=BackupConfig)
    secret_key: str | None = field(default=None, repr=False)
    source: Path | None = None


def load_config(environ: Mapping[str, str] | None = None, cwd: Path | None = None) -> Config:
    """Laad en valideer de configuratie.

    Args:
        environ: Omgevingsvariabelen; standaard `os.environ`.
        cwd: Werkmap waarin naar `config.toml` wordt gezocht; standaard de huidige map.

    Returns:
        De gevalideerde configuratie.

    Raises:
        ConfigError: als het bestand ontbreekt (bij `ISK_CONFIG`), onleesbaar of ongeldig is,
            of als in productie een geldige `ISK_SECRET_KEY` ontbreekt.
    """
    env_vars = os.environ if environ is None else environ
    path = _resolve_config_path(env_vars, Path.cwd() if cwd is None else cwd)
    data = _read_toml(path) if path is not None else {}
    return build_config(data, secret_key=env_vars.get(SECRET_KEY_ENV_VAR), source=path)


def build_config(
    data: Mapping[str, Any], secret_key: str | None = None, source: Path | None = None
) -> Config:
    """Bouw een gevalideerde configuratie uit ingelezen TOML-gegevens.

    Args:
        data: De inhoud van het TOML-bestand als geneste mapping.
        secret_key: De waarde van `ISK_SECRET_KEY`, of None.
        source: Het bestand waaruit de gegevens komen, voor meldingen.

    Returns:
        De gevalideerde configuratie.

    Raises:
        ConfigError: bij onbekende secties of sleutels, ongeldige waarden of een ontbrekende
            of te korte `ISK_SECRET_KEY` in productie.
    """
    _reject_unknown(data, SECTIONS, "")
    app = _section(data, "app")
    _reject_unknown(app, {"env"}, "app")
    config = Config(
        env=_enum(AppEnv, app.get("env", AppEnv.DEVELOPMENT), "app.env"),
        server=_parse_server(_section(data, "server")),
        database=_parse_database(_section(data, "database")),
        auth=_parse_auth(_section(data, "auth")),
        logging=_parse_logging(_section(data, "logging")),
        backup=_parse_backup(_section(data, "backup")),
        secret_key=secret_key or None,
        source=source,
    )
    _check_production(config)
    return config


def _resolve_config_path(environ: Mapping[str, str], cwd: Path) -> Path | None:
    explicit = environ.get(CONFIG_ENV_VAR)
    if explicit:
        path = Path(explicit)
        if not path.is_file():
            raise ConfigError(f"Configuratiebestand {path} uit {CONFIG_ENV_VAR} bestaat niet.")
        return path
    default = cwd / DEFAULT_CONFIG_FILE
    return default if default.is_file() else None


def _read_toml(path: Path) -> dict[str, Any]:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"Configuratiebestand {path} is geen geldige TOML: {exc}") from exc
    except OSError as exc:
        raise ConfigError(f"Configuratiebestand {path} is niet te lezen: {exc}") from exc


def _section(data: Mapping[str, Any], name: str) -> Mapping[str, Any]:
    value = data.get(name, {})
    if not isinstance(value, Mapping):
        raise ConfigError(f"[{name}] moet een sectie zijn.")
    return value


def _reject_unknown(data: Mapping[str, Any], allowed: set[str], section: str) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:
        where = f" in [{section}]" if section else ""
        raise ConfigError(f"Onbekende instelling(en){where}: {', '.join(unknown)}.")


def _enum[E: StrEnum](enum_type: type[E], value: object, key: str) -> E:
    try:
        return enum_type(str(value))
    except ValueError:
        allowed = ", ".join(member.value for member in enum_type)
        raise ConfigError(f"{key} = {value!r} is ongeldig; kies uit: {allowed}.") from None


def _int(value: object, key: str, minimum: int, maximum: int | None = None) -> int:
    # bool is een subklasse van int; `true` als poortnummer is een vergissing.
    if not isinstance(value, int) or isinstance(value, bool):
        raise ConfigError(f"{key} moet een geheel getal zijn.")
    if value < minimum or (maximum is not None and value > maximum):
        bound = f"tussen {minimum} en {maximum}" if maximum is not None else f"minstens {minimum}"
        raise ConfigError(f"{key} = {value} is ongeldig; moet {bound} zijn.")
    return value


def _str(value: object, key: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{key} moet een niet-lege tekst zijn.")
    return value


def _parse_server(data: Mapping[str, Any]) -> ServerConfig:
    _reject_unknown(data, {"host", "port", "threads"}, "server")
    default = ServerConfig()
    return ServerConfig(
        host=_str(data.get("host", default.host), "server.host"),
        port=_int(data.get("port", default.port), "server.port", 1, MAX_PORT),
        threads=_int(data.get("threads", default.threads), "server.threads", 1),
    )


def _parse_database(data: Mapping[str, Any]) -> DatabaseConfig:
    _reject_unknown(data, {"path"}, "database")
    default = DatabaseConfig()
    return DatabaseConfig(path=Path(_str(data.get("path", str(default.path)), "database.path")))


def _parse_auth(data: Mapping[str, Any]) -> AuthConfig:
    _reject_unknown(data, {"mode", "header", "trusted_proxies"}, "auth")
    default = AuthConfig()
    proxies = data.get("trusted_proxies", list(default.trusted_proxies))
    if not isinstance(proxies, list) or not proxies:
        raise ConfigError("auth.trusted_proxies moet een niet-lege lijst met adressen zijn.")
    return AuthConfig(
        mode=_enum(AuthMode, data.get("mode", default.mode), "auth.mode"),
        header=_str(data.get("header", default.header), "auth.header"),
        trusted_proxies=tuple(_str(p, "auth.trusted_proxies") for p in proxies),
    )


def _parse_logging(data: Mapping[str, Any]) -> LoggingConfig:
    _reject_unknown(data, {"level", "dir"}, "logging")
    default = LoggingConfig()
    level = _str(data.get("level", default.level), "logging.level").upper()
    if level not in LOG_LEVELS:
        allowed = ", ".join(sorted(LOG_LEVELS))
        raise ConfigError(f"logging.level = {level!r} is ongeldig; kies uit: {allowed}.")
    return LoggingConfig(
        level=level, dir=Path(_str(data.get("dir", str(default.dir)), "logging.dir"))
    )


def _parse_backup(data: Mapping[str, Any]) -> BackupConfig:
    _reject_unknown(data, {"dir", "retention_days"}, "backup")
    default = BackupConfig()
    return BackupConfig(
        dir=Path(_str(data.get("dir", str(default.dir)), "backup.dir")),
        retention_days=_int(
            data.get("retention_days", default.retention_days), "backup.retention_days", 1
        ),
    )


def _check_production(config: Config) -> None:
    if config.env is not AppEnv.PRODUCTION:
        return
    # NFR-013: in productie niet starten zonder (voldoende sterk) geheim.
    if config.secret_key is None:
        raise ConfigError(f"{SECRET_KEY_ENV_VAR} ontbreekt; verplicht in productie (NFR-013).")
    if len(config.secret_key) < MIN_SECRET_KEY_LENGTH:
        raise ConfigError(
            f"{SECRET_KEY_ENV_VAR} moet minstens {MIN_SECRET_KEY_LENGTH} tekens lang zijn."
        )
    # ADR-005: in productie bepaalt IIS de gebruiker; de dev-modus zou iedereen binnenlaten.
    if config.auth.mode is not AuthMode.HEADER:
        raise ConfigError('auth.mode moet in productie "header" zijn.')
