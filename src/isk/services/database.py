"""Database openen, migreren en seeden (`isk db upgrade`, `isk seed`; NFR-033, FR-093).

De weblaag en de CLI openen de database via deze service, niet rechtstreeks via de
persistentielaag (lagen: web → services → persistence).
"""

from pathlib import Path

from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from isk.persistence.db import create_db_engine, session_factory, transaction
from isk.persistence.migrate import check_up_to_date, current_revision, upgrade
from isk.persistence.seed.seeder import SeedResultaat, seed


def upgrade_database(engine: Engine) -> str | None:
    """Breng de database naar de nieuwste migratie.

    Args:
        engine: De engine.

    Returns:
        De migratie waarop de database daarna staat.
    """
    upgrade(engine)
    return current_revision(engine)


def seed_database(engine: Engine) -> SeedResultaat:
    """FR-093: voeg in één transactie de ontbrekende beginwaarden toe.

    Args:
        engine: De engine.

    Returns:
        Wat er is toegevoegd.

    Raises:
        MigrationStateError: als de migraties niet actueel zijn (NFR-033).
    """
    check_up_to_date(engine)
    with transaction(session_factory(engine)) as session:
        return seed(session)


def connect(path: Path) -> Engine:
    """Maak een engine voor het databasebestand, met de SQLite-pragma's (NFR-021).

    Args:
        path: Pad naar het databasebestand.

    Returns:
        De engine.
    """
    return create_db_engine(path)


def open_sessions(engine: Engine) -> sessionmaker[Session]:
    """NFR-033: controleer dat het schema actueel is en geef een sessiefabriek.

    Args:
        engine: De engine.

    Returns:
        De sessiefabriek.

    Raises:
        MigrationStateError: als de migraties niet actueel zijn.
    """
    check_up_to_date(engine)
    return session_factory(engine)
