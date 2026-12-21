"""Opdrachtregel `isk` (§12.4).

Beschikbaar: `isk config`, `isk db upgrade`, `isk seed`, `isk create-user` en `isk serve`.
De opdrachten `backup` en `restore` volgen in de stappen uit PRD §17.
"""

from importlib.metadata import version

import click
import waitress

from isk.config import AppEnv, Config, ConfigError, load_config
from isk.domain.codes import Rol
from isk.persistence.migrate import MigrationStateError
from isk.services.database import connect, open_sessions, seed_database, upgrade_database
from isk.services.errors import ServiceError
from isk.services.users import create_or_update_user
from isk.web.app import create_app

ROLLEN = {rol.value.lower(): rol for rol in Rol}


@click.group()
@click.help_option("-h", "--help", help="Toon deze hulp en stop.")
@click.version_option(
    version("isk"), prog_name="isk", message="%(prog)s %(version)s", help="Toon de versie en stop."
)
def main() -> None:
    """Infrastamkaart-applicatie (ISK): beheer- en serveropdrachten."""


@main.command("config")
def show_config() -> None:
    """Laad en controleer de configuratie en toon de werkende instellingen.

    Raises:
        click.ClickException: als de configuratie ongeldig is.
    """
    for line in describe_config(_load_config()):
        click.echo(line)


def _load_config() -> Config:
    try:
        return load_config()
    except ConfigError as exc:
        raise click.ClickException(str(exc)) from exc


@main.group("db")
def db() -> None:
    """Beheer het databaseschema."""


@db.command("upgrade")
def db_upgrade() -> None:
    """Breng de database naar de nieuwste migratie (NFR-033).

    Een nog niet bestaand databasebestand wordt aangemaakt.

    Raises:
        click.ClickException: als de configuratie ongeldig is.
    """
    config = _load_config()
    engine = connect(config.database.path)
    revisie = upgrade_database(engine)
    engine.dispose()
    click.echo(f"Database {config.database.path} staat op migratie {revisie}.")


@main.command("seed")
def seed() -> None:
    """Voeg de ontbrekende beginwaarden uit PRD §8 toe (FR-093).

    Bestaande waarden, ook gewijzigde, blijven ongewijzigd; twee keer draaien is veilig.

    Raises:
        click.ClickException: als de configuratie ongeldig is of de migraties niet actueel zijn.
    """
    engine = connect(_load_config().database.path)
    try:
        resultaat = seed_database(engine)
    except MigrationStateError as exc:
        raise click.ClickException(str(exc)) from exc
    finally:
        engine.dispose()
    if not resultaat.totaal:
        click.echo("Seed: alle beginwaarden waren al aanwezig; niets toegevoegd.")
        return
    click.echo(f"Seed: {resultaat.totaal} waarden toegevoegd.")
    for tabel, aantal in sorted(resultaat.toegevoegd.items()):
        click.echo(f"  {tabel}: {aantal}")


def describe_config(config: Config) -> list[str]:
    """Beschrijf de configuratie regel voor regel, zonder geheimen te tonen.

    Args:
        config: De gevalideerde configuratie.

    Returns:
        Leesbare regels "sleutel = waarde"; het geheim wordt alleen als gezet/niet gezet getoond.
    """
    source = str(config.source) if config.source else "geen bestand (ontwikkelstandaarden)"
    return [
        f"bron = {source}",
        f"app.env = {config.env}",
        f"server = {config.server.host}:{config.server.port} ({config.server.threads} threads)",
        f"database.path = {config.database.path}",
        f"auth.mode = {config.auth.mode}",
        f"auth.header = {config.auth.header}",
        f"auth.trusted_proxies = {', '.join(config.auth.trusted_proxies)}",
        f"logging = {config.logging.level} in {config.logging.dir}",
        f"backup = {config.backup.dir} ({config.backup.retention_days} dagen)",
        f"secret_key = {'gezet' if config.secret_key else 'niet gezet'}",
    ]


@main.command("create-user")
@click.argument("gebruikersnaam")
@click.option(
    "--rol",
    type=click.Choice(sorted(ROLLEN), case_sensitive=False),
    required=True,
    help="Lezer, Invoerder of Beheerder.",
)
@click.option("--naam", "weergavenaam", help="Naam voor weergave (standaard de gebruikersnaam).")
def create_user(gebruikersnaam: str, rol: str, weergavenaam: str | None) -> None:
    r"""Maak een gebruiker aan of geef een bestaande gebruiker een rol (FR-132).

    Bijvoorbeeld de eerste beheerder: isk create-user "DOMEIN\beheerder" --rol beheerder.

    Raises:
        click.ClickException: bij een ongeldige configuratie, database of gebruikersnaam.
    """
    engine = connect(_load_config().database.path)
    try:
        resultaat = create_or_update_user(
            open_sessions(engine), gebruikersnaam, ROLLEN[rol.lower()], weergavenaam
        )
    except (MigrationStateError, ServiceError) as exc:
        raise click.ClickException(str(exc)) from exc
    finally:
        engine.dispose()
    actie = "aangemaakt" if resultaat.aangemaakt else "bijgewerkt"
    actor = resultaat.actor
    click.echo(f"Gebruiker {actor.gebruikersnaam} {actie} met rol {actor.rol.value}.")


@main.command("serve")
@click.option("--dev", is_flag=True, help="Ontwikkelserver van Flask in plaats van Waitress.")
def serve(dev: bool) -> None:  # noqa: FBT001 - click levert de vlag als positionele bool.
    """Start de webapplicatie (Waitress; met --dev de ontwikkelserver van Flask).

    De applicatie start niet als de migraties niet actueel zijn (NFR-033).

    Raises:
        click.ClickException: bij een ongeldige configuratie of verouderde database.
    """
    config = _load_config()
    if dev and config.env is AppEnv.PRODUCTION:
        raise click.ClickException("--dev is niet toegestaan als app.env = production.")
    try:
        app = create_app(config)
    except MigrationStateError as exc:
        raise click.ClickException(str(exc)) from exc
    host, port = config.server.host, config.server.port
    click.echo(f"ISK draait op http://{host}:{port}/ (stoppen met Ctrl+C).")
    if dev:
        app.run(host=host, port=port, debug=False, use_reloader=False)
        return
    waitress.serve(app, host=host, port=port, threads=config.server.threads)
