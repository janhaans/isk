"""Opdrachtregel `isk` (§12.4).

Beschikbaar: `isk config`, `isk db upgrade` en `isk seed`. De opdrachten `serve`, `backup`,
`restore` en `create-user` volgen in de stappen uit PRD §17.
"""

from importlib.metadata import version

import click

from isk.config import Config, ConfigError, load_config
from isk.persistence.db import create_db_engine
from isk.persistence.migrate import MigrationStateError
from isk.services.database import seed_database, upgrade_database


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
    engine = create_db_engine(config.database.path)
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
    engine = create_db_engine(_load_config().database.path)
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
