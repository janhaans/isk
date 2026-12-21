"""Database inrichten: migreren en seeden (`isk db upgrade`, `isk seed`; NFR-033, FR-093)."""

from sqlalchemy import Engine

from isk.persistence.db import session_factory, transaction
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
