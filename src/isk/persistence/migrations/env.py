"""Alembic-omgeving: koppelt de migraties aan de modellen en de ISK-configuratie.

De database-URL komt uit `config.attributes["url"]` (gezet door `isk db upgrade` en de tests) of
anders uit de ISK-configuratie (ADR-010). `render_as_batch` maakt schemawijzigingen in SQLite
mogelijk (ADR-002).
"""

from alembic import context
from sqlalchemy import Connection, create_engine

from isk.config import load_config
from isk.persistence.db import database_url
from isk.persistence.models import Base


def _url() -> str:
    url = context.config.attributes.get("url")
    if isinstance(url, str):
        return url
    return database_url(load_config().database.path)


def _run_migrations() -> None:
    connection = context.config.attributes.get("connection")
    if isinstance(connection, Connection):
        _migrate(connection)
        return
    engine = create_engine(_url())
    with engine.begin() as conn:
        _migrate(conn)
    engine.dispose()


def _migrate(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=True,
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


_run_migrations()
