"""Opdrachtregel `isk` (§12.4).

In stap 0.1 bevat de CLI alleen het skelet en `isk config`; de opdrachten `serve`, `db upgrade`,
`seed`, `backup`, `restore` en `create-user` volgen in de stappen uit PRD §17.
"""

from importlib.metadata import version

import click

from isk.config import Config, ConfigError, load_config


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
    try:
        config = load_config()
    except ConfigError as exc:
        raise click.ClickException(str(exc)) from exc
    for line in describe_config(config):
        click.echo(line)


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
