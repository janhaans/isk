"""DR-025 t/m DR-030: databaseclusters (PRD §7.2, §15.1)."""

from dataclasses import replace

import pytest

from isk.domain.codes import ClusterType, DatabaseRol, Niveau, Omgeving
from isk.domain.conventions.regelset import Regelset
from isk.domain.derivation.cluster import (
    check_ag_listener_naam,
    check_database_cluster,
    cluster_type_of,
    derive_ag_listener_naam,
    derive_ag_listener_poort,
    derive_ag_naam,
    derive_ag_omgeving,
    derive_cluster_members,
    derive_clusters,
    derive_innodb_databases,
)
from isk.domain.model import Database, Vm
from isk.domain.refdata import ReferenceData

OLTP, RAPPORTAGE = DatabaseRol.OLTP, DatabaseRol.RAPPORTAGE

ADA = [
    Database(1, Omgeving.P, OLTP, "MSSQL", None, "ADA_PRD"),
    Database(2, Omgeving.P, RAPPORTAGE, "MSSQL", "REPORT", "ADA_REPORT_PRD"),
    Database(3, Omgeving.T, OLTP, "MSSQL", None, "ADA_TST"),
    Database(4, Omgeving.A, OLTP, "MSSQL", None, "ADA_ACC"),
    Database(5, Omgeving.A, OLTP, "MSSQL", "LOG", "ADA_LOG_ACC"),
]
KVL = [
    Database(11, Omgeving.A, OLTP, "MYSQL", None, "KVL_ACC"),
    Database(12, Omgeving.A, OLTP, "MYSQL", "LOG", "KVL_LOG_ACC"),
    Database(13, Omgeving.P, OLTP, "MYSQL", None, "KVL_PRD"),
    Database(14, Omgeving.O, OLTP, "MYSQL", None, "KVL_DEV"),
    Database(15, Omgeving.A, RAPPORTAGE, "MYSQL", "REP", "KVL_REP_ACC"),
]


def test_dr025_een_ag_per_mssql_oltp_database_in_a_en_p(refdata: ReferenceData) -> None:
    plan = derive_clusters(ADA, refdata)
    assert [(ag.afleidingssleutel, ag.omgeving) for ag in plan.availability_groups] == [
        ("AG:db=1", Omgeving.P),
        ("AG:db=4", Omgeving.A),
        ("AG:db=5", Omgeving.A),
    ]
    assert plan.innodb_clusters == ()
    assert plan.cluster_key_for(1) == "AG:db=1"


def test_dr025_een_innodb_cluster_per_omgeving_voor_alle_mysql_oltp(
    refdata: ReferenceData,
) -> None:
    plan = derive_clusters(KVL, refdata)
    assert [(c.afleidingssleutel, c.database_ids) for c in plan.innodb_clusters] == [
        ("INNODB:A", (11, 12)),
        ("INNODB:P", (13,)),
    ]
    assert plan.availability_groups == ()
    assert plan.cluster_key_for(12) == "INNODB:A"


@pytest.mark.parametrize("database_id", [2, 3, 14, 15, 99])
def test_dr025_geen_cluster_voor_rapportage_of_o_t(
    database_id: int, refdata: ReferenceData
) -> None:
    plan = derive_clusters(ADA + KVL, refdata)
    assert plan.cluster_key_for(database_id) is None


def test_dr025_onbekend_rdbms_geeft_geen_cluster(refdata: ReferenceData) -> None:
    assert cluster_type_of(Database(1, Omgeving.P, OLTP, "ORACLE"), refdata) is None


def test_dr025_oltp_in_ap_zonder_cluster_geeft_onvolledig(refdata: ReferenceData) -> None:
    bevinding = check_database_cluster(ADA[0], None, refdata)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.ONVOLLEDIG
    assert bevinding.melding == "OLTP-database in A/P zonder cluster"
    assert check_database_cluster(ADA[0], "AG:db=1", refdata) is None
    assert check_database_cluster(ADA[2], None, refdata) is None


@pytest.mark.parametrize(("suffix", "verwacht"), [(None, "ADA_AG"), ("REPORT", "ADA_REPORT_AG")])
def test_dr026_ag_naam_met_en_zonder_suffix(
    suffix: str | None, verwacht: str, regelset: Regelset
) -> None:
    assert derive_ag_naam("ada", suffix, regelset) == verwacht


def test_dr026_zonder_product_code_geen_ag_naam(regelset: Regelset) -> None:
    assert derive_ag_naam(None, None, regelset) is None


@pytest.mark.parametrize(
    ("suffix", "omgeving", "verwacht"),
    [
        (None, Omgeving.A, "ADA_AGLA"),
        (None, Omgeving.P, "ADA_AGLP"),
        ("REPORT", Omgeving.P, "ADA_REPORT_AGLP"),
    ],
)
def test_dr027_ag_listener_naam(
    suffix: str | None, omgeving: Omgeving, verwacht: str, regelset: Regelset
) -> None:
    assert derive_ag_listener_naam("ada", suffix, omgeving, regelset) == verwacht


@pytest.mark.parametrize(
    ("product_code", "omgeving"), [("ada", Omgeving.T), (None, Omgeving.P), ("ada", None)]
)
def test_dr027_geen_listenernaam_voor_o_t_of_bij_ontbrekende_invoer(
    product_code: str | None, omgeving: Omgeving | None, regelset: Regelset
) -> None:
    assert derive_ag_listener_naam(product_code, None, omgeving, regelset) is None


def test_dr028_omgeving_database_en_poort_van_ag(refdata: ReferenceData) -> None:
    assert derive_ag_omgeving(ADA[0]) is Omgeving.P
    assert derive_ag_listener_poort(refdata) == "1433"
    assert derive_ag_listener_poort(replace(refdata, standaardwaarden={})) is None


def test_dr028_overschreven_omgeving_zonder_listenernaam_geeft_onvolledig(
    refdata: ReferenceData,
) -> None:
    bevinding = check_ag_listener_naam(None, Omgeving.T, refdata)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.ONVOLLEDIG
    assert check_ag_listener_naam("ADA_AGLP", Omgeving.P, refdata) is None
    assert check_ag_listener_naam(None, None, refdata) is None


VMS = [
    Vm(1, "MS-DBSP-A02", Omgeving.P, "DB", "WINDOWS", "DBS"),
    Vm(2, "MS-DBSP-A01", Omgeving.P, "DB", "WINDOWS", "DBS"),
    Vm(3, "MS-DBEP-A01", Omgeving.P, "REPORTING", "WINDOWS", "DBE"),
    Vm(4, "LX-DBSA-K01", Omgeving.A, "DB", "UBUNTU", "DBS"),
    Vm(5, "LX-DBSA-K02", Omgeving.A, "DB", "UBUNTU", "DBS"),
    Vm(7, "AFWIJKEND", Omgeving.P, "DB", "WINDOWS", None),
    Vm(6, "MS-DBSA-A01", Omgeving.A, "DB", "WINDOWS", "DBS"),
]


def test_dr029_ag_leden_windows_db_zelfde_omgeving(refdata: ReferenceData) -> None:
    leden = derive_cluster_members(ClusterType.AG, Omgeving.P, VMS, refdata)
    assert [v.server_naam for v in leden] == ["MS-DBSP-A01", "MS-DBSP-A02"]


def test_dr029_innodb_leden_ubuntu_db_zelfde_omgeving(refdata: ReferenceData) -> None:
    leden = derive_cluster_members(ClusterType.INNODB, Omgeving.A, VMS, refdata)
    assert [v.server_naam for v in leden] == ["LX-DBSA-K01", "LX-DBSA-K02"]


def test_dr029_geen_passende_vms_geeft_lege_lijst(refdata: ReferenceData) -> None:
    assert derive_cluster_members(ClusterType.INNODB, Omgeving.P, VMS, refdata) == ()
    assert derive_cluster_members(ClusterType.AG, None, VMS, refdata) == ()


def test_dr030_innodb_databases_alle_mysql_oltp_in_omgeving(refdata: ReferenceData) -> None:
    databases = derive_innodb_databases(Omgeving.A, KVL, refdata)
    assert [db.database_naam for db in databases] == ["KVL_ACC", "KVL_LOG_ACC"]


def test_dr030_geen_mysql_oltp_geeft_geen_databases(refdata: ReferenceData) -> None:
    assert derive_innodb_databases(Omgeving.A, ADA, refdata) == ()
    assert derive_innodb_databases(Omgeving.O, KVL, refdata) == ()
