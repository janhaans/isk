"""Fixtures voor de integratietests: per test een tijdelijke SQLite-database met migraties."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import Rol
from isk.persistence.db import create_db_engine, session_factory, transaction
from isk.persistence.migrate import upgrade
from isk.persistence.models import Gebruiker
from isk.persistence.repositories.gebruiker import add_user
from isk.persistence.seed.seeder import seed
from isk.services.context import Actor
from isk.services.users import create_or_update_user


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "isk.sqlite"


@pytest.fixture
def engine(db_path: Path) -> Iterator[Engine]:
    """Lege database op de nieuwste migratie."""
    engine = create_db_engine(db_path)
    upgrade(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def factory(engine: Engine) -> sessionmaker[Session]:
    return session_factory(engine)


@pytest.fixture
def seeded(factory: sessionmaker[Session]) -> sessionmaker[Session]:
    """Sessiefabriek voor een database met migraties en seed."""
    with transaction(factory) as session:
        seed(session)
    return factory


@pytest.fixture
def session(seeded: sessionmaker[Session]) -> Iterator[Session]:
    """Sessie op een geseede database; de test beheert zelf commit of rollback."""
    with seeded() as session:
        yield session


@pytest.fixture
def gebruiker(session: Session) -> Gebruiker:
    user = add_user(session, "DOMEIN\\tester", "Tester", Rol.BEHEERDER)
    session.commit()
    return user


def make_actor(factory: sessionmaker[Session], rol: Rol, naam: str | None = None) -> Actor:
    """Maak (of hergebruik) een gebruiker met een rol, zoals `isk create-user`."""
    gebruikersnaam = naam or f"DOMEIN\\{rol.value.lower()}"
    return create_or_update_user(factory, gebruikersnaam, rol, None).actor


@pytest.fixture
def invoerder(seeded: sessionmaker[Session]) -> Actor:
    return make_actor(seeded, Rol.INVOERDER)


@pytest.fixture
def beheerder(seeded: sessionmaker[Session]) -> Actor:
    return make_actor(seeded, Rol.BEHEERDER)


@pytest.fixture
def lezer(seeded: sessionmaker[Session]) -> Actor:
    return make_actor(seeded, Rol.LEZER)
