"""Engine, sessies en SQLite-pragma's (NFR-021, ADR-009)."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import DateTime, Engine, create_engine, event
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.types import TypeDecorator

BUSY_TIMEOUT_MS = 5000
"""NFR-021: een schrijver wacht maximaal 5 s op een andere schrijver."""


def utcnow() -> datetime:
    """Geef het huidige tijdstip in UTC (opslag altijd in UTC, A-42).

    Returns:
        Tijdzonebewust tijdstip in UTC.
    """
    return datetime.now(UTC)


class UtcDateTime(TypeDecorator[datetime]):
    """Tijdstip dat als UTC wordt opgeslagen en tijdzonebewust (UTC) wordt teruggegeven."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        """Zet een tijdzonebewust tijdstip om naar naïef UTC voor opslag.

        Args:
            value: Het tijdstip.
            dialect: Het SQL-dialect.

        Returns:
            Naïef tijdstip in UTC, of None.

        Raises:
            ValueError: bij een tijdstip zonder tijdzone.
        """
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("Tijdstippen moeten een tijdzone hebben (opslag in UTC).")
        return value.astimezone(UTC).replace(tzinfo=None)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        """Maak een opgeslagen tijdstip weer tijdzonebewust (UTC).

        Args:
            value: Het opgeslagen tijdstip.
            dialect: Het SQL-dialect.

        Returns:
            Tijdstip in UTC, of None.
        """
        return value.replace(tzinfo=UTC) if value is not None else None


def database_url(path: Path) -> str:
    """Geef de SQLAlchemy-URL van een SQLite-bestand.

    Args:
        path: Pad naar het databasebestand.

    Returns:
        De URL.
    """
    return f"sqlite:///{path.as_posix()}"


def _set_pragmas(dbapi_connection: Any, _record: Any) -> None:
    # NFR-021: WAL (lezers blokkeren schrijvers niet), wachttijd en afgedwongen vreemde sleutels.
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def create_db_engine(path: Path) -> Engine:
    """Maak een engine voor het SQLite-bestand met de pragma's uit NFR-021.

    De map van het bestand wordt aangemaakt als die nog niet bestaat.

    Args:
        path: Pad naar het databasebestand.

    Returns:
        De engine.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(database_url(path))
    event.listen(engine, "connect", _set_pragmas)
    return engine


def session_factory(engine: Engine) -> sessionmaker[Session]:
    """Maak een sessiefabriek voor een engine.

    Args:
        engine: De engine.

    Returns:
        Fabriek voor sessies; objecten blijven na commit bruikbaar.
    """
    return sessionmaker(engine, expire_on_commit=False)


@contextmanager
def transaction(factory: sessionmaker[Session]) -> Iterator[Session]:
    """Open een sessie met één transactie: commit bij succes, rollback bij een fout.

    Args:
        factory: De sessiefabriek.

    Yields:
        De sessie.
    """
    with factory() as session, session.begin():
        yield session
