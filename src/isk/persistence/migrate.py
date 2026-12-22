"""Migraties uitvoeren en controleren (ADR-002, NFR-033)."""

from alembic import command
from alembic.config import Config as AlembicConfig
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, Engine

SCRIPT_LOCATION = "isk.persistence:migrations"
"""De migraties worden met het package meegeleverd, zodat `isk db upgrade` overal werkt."""


class MigrationStateError(Exception):
    """Het databaseschema loopt niet gelijk met de migraties van deze versie."""


def _alembic_config() -> AlembicConfig:
    config = AlembicConfig()
    config.set_main_option("script_location", SCRIPT_LOCATION)
    return config


def head_revision() -> str:
    """Geef de nieuwste migratie van deze versie van de applicatie.

    Returns:
        De revisie-ID.

    Raises:
        MigrationStateError: als de applicatie geen migraties bevat.
    """
    head = ScriptDirectory.from_config(_alembic_config()).get_current_head()
    if head is None:
        raise MigrationStateError("De applicatie bevat geen migraties.")
    return head


def current_revision(engine: Engine) -> str | None:
    """Geef de migratie waarop de database staat.

    Args:
        engine: De engine.

    Returns:
        De revisie-ID, of None voor een lege database.
    """
    with engine.connect() as connection:
        return MigrationContext.configure(connection).get_current_revision()


def upgrade(engine: Engine) -> None:
    """Breng de database naar de nieuwste migratie (`isk db upgrade`).

    Args:
        engine: De engine.

    Raises:
        MigrationStateError: als verwijzingen na de migratie niet meer kloppen.
    """
    config = _alembic_config()
    with engine.connect() as connection:
        # Bouwt een migratie een tabel opnieuw op, dan wist SQLite met actieve vreemde sleutels
        # ook de rijen die ernaar verwijzen. De pragma werkt alleen buiten een transactie.
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        try:
            with connection.begin():
                connection.exec_driver_sql("BEGIN IMMEDIATE")  # alles of niets, ook DDL
                config.attributes["connection"] = connection
                command.upgrade(config, "head")
                _check_foreign_keys(connection)
        finally:
            connection.exec_driver_sql("PRAGMA foreign_keys=ON")
            connection.commit()


def _check_foreign_keys(connection: Connection) -> None:
    fouten = connection.exec_driver_sql("PRAGMA foreign_key_check").all()
    if fouten:
        tabellen = ", ".join(sorted({str(rij[0]) for rij in fouten}))
        raise MigrationStateError(
            f"De migratie is teruggedraaid: verwijzingen in {tabellen} kloppen niet meer."
        )


def check_up_to_date(engine: Engine) -> None:
    """NFR-033: controleer dat de migraties van de database actueel zijn.

    Args:
        engine: De engine.

    Raises:
        MigrationStateError: als de database niet op de nieuwste migratie staat.
    """
    current, head = current_revision(engine), head_revision()
    if current != head:
        stand = current or "leeg"
        raise MigrationStateError(
            f"De database staat op migratie {stand}, deze versie verwacht {head}. "
            "Voer eerst 'uv run isk db upgrade' uit."
        )
