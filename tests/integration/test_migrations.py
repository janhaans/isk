"""Migraties en SQLite-pragma's (ADR-002, NFR-021, NFR-033)."""

from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, inspect, text

from isk.persistence.db import UtcDateTime, create_db_engine
from isk.persistence.migrate import (
    MigrationStateError,
    _alembic_config,
    check_up_to_date,
    current_revision,
    head_revision,
    upgrade,
)
from isk.persistence.models import Base


def test_migratie_maakt_alle_tabellen_uit_het_model(engine: Engine) -> None:
    tabellen = set(inspect(engine).get_table_names()) - {"alembic_version"}
    assert tabellen == set(Base.metadata.tables)


def test_migratie_en_modellen_lopen_gelijk(engine: Engine) -> None:
    with engine.connect() as connection:
        verschillen = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    assert verschillen == []


def test_migratie_is_terug_te_draaien_en_opnieuw_uit_te_voeren(engine: Engine) -> None:
    config = _alembic_config()
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "base")
    assert set(inspect(engine).get_table_names()) <= {"alembic_version"}
    upgrade(engine)
    assert current_revision(engine) == head_revision()


def test_nfr021_pragmas_staan_aan(engine: Engine) -> None:
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA journal_mode")).scalar() == "wal"
        assert connection.execute(text("PRAGMA foreign_keys")).scalar() == 1
        assert connection.execute(text("PRAGMA busy_timeout")).scalar() == 5000


def test_nfr033_lege_database_is_niet_actueel(tmp_path: Path) -> None:
    engine = create_db_engine(tmp_path / "nieuw" / "isk.sqlite")
    with pytest.raises(MigrationStateError, match="staat op migratie leeg"):
        check_up_to_date(engine)
    engine.dispose()


def test_nfr033_database_na_upgrade_is_actueel(engine: Engine) -> None:
    check_up_to_date(engine)
    assert current_revision(engine) == "0001"


def test_utc_tijdstip_wordt_in_utc_bewaard_en_teruggegeven() -> None:
    kolom = UtcDateTime()
    amsterdam = timezone(timedelta(hours=1))
    opgeslagen = kolom.process_bind_param(datetime(2026, 12, 21, 13, 0, tzinfo=amsterdam), None)  # type: ignore[arg-type]
    assert opgeslagen == datetime(2026, 12, 21, 12, 0)
    gelezen = kolom.process_result_value(opgeslagen, None)  # type: ignore[arg-type]
    assert gelezen == datetime(2026, 12, 21, 12, 0, tzinfo=UTC)
    assert kolom.process_bind_param(None, None) is None  # type: ignore[arg-type]
    assert kolom.process_result_value(None, None) is None  # type: ignore[arg-type]


def test_utc_tijdstip_zonder_tijdzone_wordt_geweigerd() -> None:
    with pytest.raises(ValueError, match="tijdzone"):
        UtcDateTime().process_bind_param(datetime(2026, 12, 21, 12, 0), None)  # type: ignore[arg-type]
