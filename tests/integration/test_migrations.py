"""Migraties en SQLite-pragma's (ADR-002, NFR-021, NFR-033)."""

import json
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import Engine, inspect, select, text
from tests.integration.conftest import make_actor
from tests.integration.infra_helpers import database, dbs_vms
from tests.integration.vm_helpers import (
    ADA,
    DEL,
    UZI,
    Fabriek,
    deel_share,
    deel_vm,
    maak,
    share,
    vm,
)

from isk.domain.codes import Rol
from isk.persistence.db import UtcDateTime, create_db_engine, transaction
from isk.persistence.migrate import (
    MigrationStateError,
    _alembic_config,
    check_up_to_date,
    current_revision,
    head_revision,
    upgrade,
)
from isk.persistence.models import Base
from isk.persistence.seed.seeder import load_seed_data, seed
from isk.services.context import Actor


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


def _zonder_eigenaar(engine: Engine) -> dict[str, list[tuple[object, ...]]]:
    with engine.connect() as connection:
        return {
            tabel.name: sorted(tuple(r) for r in connection.execute(select(tabel)))
            for tabel in Base.metadata.sorted_tables
            if tabel.name in {"vm", "file_share", "product_vm", "product_file_share"}
            or tabel.name in {"file_share_omgeving", "veldstatus", "product"}
        }


def test_migratie_0003_verwijdert_de_eigenaar_en_behoudt_alle_gegevens(
    engine: Engine, seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA, DEL)
    deel_vm(seeded, invoerder, "tstdel", vm(seeded, invoerder, "tstada", "MS-DBSP-A01"))
    deel_share(seeded, invoerder, "tstdel", share(seeded, invoerder, "tstada"))
    voor = _zonder_eigenaar(engine)
    assert all(voor.values())
    config = _alembic_config()
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        with connection.begin():
            config.attributes["connection"] = connection
            command.downgrade(config, "0002")
        for tabel in ("vm", "file_share"):
            rijen = connection.exec_driver_sql(
                f"SELECT p.product_code FROM {tabel} t JOIN product p ON p.id = eigenaar_product_id"
            )
            assert rijen.scalars().all() == ["tstada"]  # het langst gekoppelde product
    upgrade(engine)
    assert _zonder_eigenaar(engine) == voor
    with engine.connect() as connection:
        ddl = connection.exec_driver_sql(
            "SELECT group_concat(sql) FROM sqlite_master WHERE tbl_name IN ('vm', 'file_share')"
        ).scalar_one()
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
    assert "eigenaar" not in ddl
    assert "ck_vm_omgeving" in ddl
    assert "NOCASE" in ddl


def _ad_domains(engine: Engine) -> dict[str, tuple[object, ...]]:
    vraag = (
        "SELECT v.server_naam, v.ad_domain, s.status, s.afgeleide_waarde, "
        "s.afgeleide_waarde_bij_overschrijving FROM vm v JOIN veldstatus s "
        "ON s.entiteit_type = 'vm' AND s.entiteit_id = v.id AND s.veldnaam = 'ad_domain'"
    )
    with engine.connect() as connection:
        return {r[0]: tuple(r[1:]) for r in connection.exec_driver_sql(vraag)}


def test_dr009_migratie_0004_zet_korte_codes_om_en_laat_handmatige_waarden_staan(
    engine: Engine, seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA, UZI)
    vm(seeded, invoerder, "tstada", "MS-WEBO-A01")
    vm(seeded, invoerder, "tstuzi", "MS-WEBP-U01")
    vm(seeded, invoerder, "tstada", "MS-APPP-A01", keuzes={"ad_domain": "MSP"})
    voor = _ad_domains(engine)
    config = _alembic_config()
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        with connection.begin():
            config.attributes["connection"] = connection
            command.downgrade(config, "0003")
    kort = _ad_domains(engine)
    assert kort["MS-WEBO-A01"][:3] == ("MSO", "automatisch", "MSO")
    assert kort["MS-WEBP-U01"][:3] == ("UZIP", "automatisch", "UZIP")
    assert kort["MS-APPP-A01"][:3] == ("MSP", "overschreven", "MSP")
    upgrade(engine)
    assert _ad_domains(engine) == voor
    assert voor["MS-WEBO-A01"][0] == "mso.mhsrijk.nl"
    assert voor["MS-WEBP-U01"][0] == "uzip.mhscibg.nl"
    assert voor["MS-APPP-A01"][:3] == ("MSP", "overschreven", "msp.mhscibg.nl")
    with engine.connect() as connection:
        ddl = connection.exec_driver_sql(
            "SELECT sql FROM sqlite_master WHERE name = 'vm'"
        ).scalar_one()
    assert "ck_vm_omgeving" in ddl


def test_migratie_met_kapotte_verwijzing_wordt_teruggedraaid(tmp_path: Path) -> None:
    engine = create_db_engine(tmp_path / "isk.sqlite")
    config = _alembic_config()
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0002")
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        connection.exec_driver_sql("INSERT INTO file_share_omgeving VALUES (99, 'O')")
        connection.commit()
    with pytest.raises(MigrationStateError, match="file_share_omgeving"):
        upgrade(engine)
    assert current_revision(engine) == "0002"
    assert "eigenaar_product_id" in {k["name"] for k in inspect(engine).get_columns("vm")}
    engine.dispose()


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
    assert current_revision(engine) == "0007"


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


def test_migratie_0005_behoudt_controles_en_heen_en_terug(engine: Engine) -> None:
    config = _alembic_config()
    leeg = {"loadbalancer": "type_lb_id", "availability_group": "ag_listener_naam"}

    def nullable() -> dict[str, bool]:
        kolommen = inspect(engine).get_columns
        return {t: k["nullable"] for t, v in leeg.items() for k in kolommen(t) if k["name"] == v}

    def controles() -> dict[str, set[str | None]]:
        return {t: {c["name"] for c in inspect(engine).get_check_constraints(t)} for t in leeg}

    voor = controles()
    assert all(voor.values())
    assert set(nullable().values()) == {True}
    with engine.connect() as connection:
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.commit()
        with connection.begin():
            config.attributes["connection"] = connection
            command.downgrade(config, "0004")
    assert set(nullable().values()) == {False}
    assert controles() == voor
    upgrade(engine)
    assert set(nullable().values()) == {True}
    assert controles() == voor


def _nc05(engine: Engine) -> dict[str, int]:
    vraag = (
        "SELECT p.product_code, v.versie FROM product p "
        "JOIN product_regelversie k ON k.product_id = p.id "
        "JOIN naamgevingsregel_versie v ON v.id = k.naamgevingsregel_versie_id "
        "JOIN naamgevingsregel r ON r.id = v.naamgevingsregel_id AND r.code = 'NC-05'"
    )
    with engine.connect() as connection:
        return {rij[0]: rij[1] for rij in connection.exec_driver_sql(vraag)}


def test_dr020_migratie_0006_geeft_nc05_een_nieuwe_versie(engine: Engine, factory: Fabriek) -> None:
    config = _alembic_config()
    data = load_seed_data()
    (nc05,) = (r for r in data["naamgevingsregels"] if r["code"] == "NC-05")
    nieuw = list(nc05["definitie"]["varianten"])
    nc05["definitie"]["varianten"] = nieuw[:2]
    with transaction(factory) as session:
        seed(session, data)
    actor = make_actor(factory, Rol.INVOERDER)
    maak(factory, actor, ADA, DEL)
    for letter in "OTAP":
        vm(factory, actor, "tstdel", f"MS-DBE{letter}-A91")
    database(factory, actor, "tstdel", database_rol="RAPPORTAGE")
    for _ in range(2):  # opnieuw uitvoeren voegt geen tweede versie toe
        with engine.begin() as connection:
            config.attributes["connection"] = connection
            command.downgrade(config, "0005")
        upgrade(engine)
        assert _nc05(engine) == {"tstada": 2, "tstdel": 1}
    with engine.connect() as connection:
        versies = connection.exec_driver_sql(
            "SELECT v.definitie_json FROM naamgevingsregel_versie v JOIN naamgevingsregel r "
            "ON r.id = v.naamgevingsregel_id WHERE r.code = 'NC-05' ORDER BY v.versie"
        )
        varianten = [json.loads(tekst)["varianten"] for (tekst,) in versies]
    assert varianten == [nieuw[:2], nieuw]
    for letter in "OTAP":
        vm(factory, actor, "tstada", f"MS-DBE{letter}-A92")
    namen = database(factory, actor, "tstada", database_rol="RAPPORTAGE")
    assert namen[-1] == "TSTADA_REPORTING_PRD"


def test_fr048_migratie_0007_groepeert_bestaande_databases(
    engine: Engine, seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    dbs_vms(seeded, invoerder, "tstada")
    database(seeded, invoerder, "tstada")
    database(seeded, invoerder, "tstada", database_suffix="LOG")
    for letter in "OTAP":
        vm(seeded, invoerder, "tstada", f"MS-DBE{letter}-A91")
    database(seeded, invoerder, "tstada", database_rol="RAPPORTAGE")
    eigen = {f"database_naam_{o}": f"OUD_{o}" for o in "OTAP"}
    database(seeded, invoerder, "tstada", database_rol="RAPPORTAGE", **eigen)

    def reeksen() -> list[set[str]]:
        with engine.connect() as connection:
            rijen = connection.exec_driver_sql("SELECT reeks, database_naam FROM database").all()
        per_reeks: dict[int, set[str]] = {}
        for reeks, naam in rijen:
            per_reeks.setdefault(reeks, set()).add(naam)
        return sorted(per_reeks.values(), key=min)

    voor = reeksen()
    assert [len(r) for r in voor] == [4, 4, 4, 4]
    config = _alembic_config()
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.downgrade(config, "0006")
    assert "reeks" not in {k["name"] for k in inspect(engine).get_columns("database")}
    upgrade(engine)
    assert reeksen() == voor
