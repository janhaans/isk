"""DR-020 t/m DR-024: databases (PRD §7.2, §15.1)."""

import pytest

from isk.domain.codes import Beheer, DatabaseRol, Niveau, Omgeving
from isk.domain.conventions.regelset import Regelset
from isk.domain.derivation.database import (
    check_database_server_proposal,
    check_rdbms_licentie,
    derive_database_beheer,
    derive_database_naam,
    derive_database_omgeving,
    derive_rdbms_licentie,
    parse_database_omgeving,
    propose_database_server,
)
from isk.domain.model import Database, Vm
from isk.domain.refdata import ReferenceData

OLTP, RAPPORTAGE = DatabaseRol.OLTP, DatabaseRol.RAPPORTAGE


@pytest.mark.parametrize(
    ("rol", "suffix", "omgeving", "verwacht"),
    [
        (OLTP, None, Omgeving.P, "ADA_PRD"),
        (OLTP, None, Omgeving.O, "ADA_DEV"),
        (OLTP, "REPORT", Omgeving.T, "ADA_REPORT_TST"),
        (OLTP, "report", Omgeving.A, "ADA_REPORT_ACC"),
        (RAPPORTAGE, None, Omgeving.O, "ADA_REPORTING_DEV"),
        (RAPPORTAGE, None, Omgeving.P, "ADA_REPORTING_PRD"),
        (RAPPORTAGE, "log", Omgeving.A, "ADA_REPORTING_LOG_ACC"),
    ],
)
def test_dr020_database_naam_per_rol_met_en_zonder_suffix_in_hoofdletters(
    rol: DatabaseRol, suffix: str | None, omgeving: Omgeving, verwacht: str, regelset: Regelset
) -> None:
    assert derive_database_naam("ada", rol, suffix, omgeving, regelset) == verwacht


def test_dr020_zonder_product_code_geen_naam(regelset: Regelset) -> None:
    assert derive_database_naam(None, OLTP, None, Omgeving.P, regelset) is None


def test_dr021_omgeving_is_aanmaakomgeving() -> None:
    assert derive_database_omgeving(Omgeving.A) is Omgeving.A


@pytest.mark.parametrize(
    ("naam", "verwacht"),
    [("ADA_LEGACY_ACC", Omgeving.A), ("ada_prd", Omgeving.P), ("ADA_DEV", Omgeving.O)],
)
def test_dr021_omgeving_uit_laatste_deel_van_naam(
    naam: str, verwacht: Omgeving, regelset: Regelset
) -> None:
    assert parse_database_omgeving(naam, regelset) is verwacht


@pytest.mark.parametrize("naam", ["ADA_OUD", "ADA", "ADA_ACC_X"])
def test_dr021_naam_zonder_omgevingsdeel_geeft_geen_omgeving(naam: str, regelset: Regelset) -> None:
    assert parse_database_omgeving(naam, regelset) is None


def test_dr022_beheer_database_is_unmanaged() -> None:
    assert derive_database_beheer() is Beheer.UNMANAGED
    assert derive_database_beheer() is not Beheer.MANAGED


@pytest.mark.parametrize(("rdbms", "verwacht"), [("MSSQL", "STANDARD"), ("MYSQL", "STANDAARD")])
def test_dr023_standaardlicentie_bij_rdbms(
    rdbms: str, verwacht: str, refdata: ReferenceData
) -> None:
    assert derive_rdbms_licentie(rdbms, refdata) == verwacht


@pytest.mark.parametrize("rdbms", [None, "ORACLE"])
def test_dr023_leeg_of_onbekend_rdbms_geeft_geen_licentie(
    rdbms: str | None, refdata: ReferenceData
) -> None:
    assert derive_rdbms_licentie(rdbms, refdata) is None


def test_dr023_mssql_met_andere_licentie_geeft_waarschuwing(refdata: ReferenceData) -> None:
    bevinding = check_rdbms_licentie("MSSQL", "ENTERPRISE", refdata)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.WAARSCHUWING
    assert bevinding.melding == (
        "MSSQL gebruikt altijd Standard; de regel één database per AG blijft gelden"
    )
    assert check_rdbms_licentie("MSSQL", "STANDARD", refdata) is None
    assert check_rdbms_licentie("MYSQL", "ANDERS", refdata) is None
    assert check_rdbms_licentie(None, "X", refdata) is None


VMS = [
    Vm(1, "MS-DBST-A01", Omgeving.T, "DB", "WINDOWS", "DBS"),
    Vm(2, "MS-DBEP-A01", Omgeving.P, "REPORTING", "WINDOWS", "DBE"),
    Vm(3, "LX-DBST-A01", Omgeving.T, "DB", "UBUNTU", "DBS"),
    Vm(4, "MS-DBSP-A01", Omgeving.P, "DB", "WINDOWS", "DBS"),
    Vm(5, "MS-DBST-A02", Omgeving.T, "DB", "WINDOWS", "DBS"),
]


@pytest.mark.parametrize(
    ("database", "verwacht"),
    [
        (Database(10, Omgeving.T, OLTP, "MYSQL"), "LX-DBST-A01"),
        (Database(11, Omgeving.P, RAPPORTAGE, "MSSQL"), "MS-DBEP-A01"),
    ],
)
def test_dr024_een_kandidaat_wordt_voorgesteld(
    database: Database, verwacht: str, refdata: ReferenceData
) -> None:
    proposal = propose_database_server(database, VMS, refdata)
    assert proposal.van_toepassing
    assert proposal.voorstel is not None
    assert proposal.voorstel.server_naam == verwacht


def test_dr024_meerdere_kandidaten_zonder_voorselectie(refdata: ReferenceData) -> None:
    proposal = propose_database_server(Database(10, Omgeving.T, OLTP, "MSSQL"), VMS, refdata)
    assert [v.server_naam for v in proposal.kandidaten] == ["MS-DBST-A01", "MS-DBST-A02"]
    assert proposal.voorstel is None


def test_dr024_oltp_in_p_heeft_geen_database_server(refdata: ReferenceData) -> None:
    proposal = propose_database_server(Database(10, Omgeving.P, OLTP, "MSSQL"), VMS, refdata)
    assert not proposal.van_toepassing
    db = Database(10, Omgeving.P, OLTP, "MSSQL")
    assert check_database_server_proposal(db, proposal, refdata) is None


def test_dr024_geen_kandidaat_geeft_bevinding_onvolledig(refdata: ReferenceData) -> None:
    database = Database(10, Omgeving.O, OLTP, "MSSQL")
    proposal = propose_database_server(database, VMS, refdata)
    assert proposal.kandidaten == ()
    bevinding = check_database_server_proposal(database, proposal, refdata)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.ONVOLLEDIG
    assert bevinding.melding == (
        "Geen passende databaseserver (alias DBS, OS Windows) in Ontwikkel"
    )


def test_dr024_onbekend_rdbms_geeft_geen_kandidaten(refdata: ReferenceData) -> None:
    database = Database(10, Omgeving.T, OLTP, "ORACLE")
    proposal = propose_database_server(database, VMS, refdata)
    assert proposal.kandidaten == ()
    bevinding = check_database_server_proposal(database, proposal, refdata)
    assert bevinding is not None
    assert "OS ?" in bevinding.melding
