"""VR-010 t/m VR-014, VR-017, VR-021 en VR-023 (Beheer LB) (PRD §7.3)."""

import pytest

from isk.domain.codes import ClusterType, DatabaseRol, Niveau, Omgeving
from isk.domain.conventions.regelset import Regelset
from isk.domain.model import Database, Vm
from isk.domain.refdata import ReferenceData
from isk.domain.validation.infrastructure import (
    check_cluster_members,
    check_cluster_placement,
    check_database_cluster_type,
    check_database_naam_omgeving,
    check_database_naam_unique,
    check_database_server,
    check_lb_beheer,
    check_loadbalancer_placement,
    check_placeholder,
    check_server_pool,
)

OLTP, RAPPORTAGE = DatabaseRol.OLTP, DatabaseRol.RAPPORTAGE
ADA_PRD = Database(1, Omgeving.P, OLTP, "MSSQL", None, "ADA_PRD")


def test_vr010_unieke_naam_in_omgeving(refdata: ReferenceData) -> None:
    andere = [Database(2, Omgeving.A, OLTP, "MSSQL", None, "ADA_PRD"), ADA_PRD]
    assert check_database_naam_unique(ADA_PRD, andere, refdata) is None
    assert (
        check_database_naam_unique(Database(3, Omgeving.P, OLTP, "MSSQL"), [ADA_PRD], refdata)
        is None
    )


def test_vr010_dubbele_naam_in_omgeving_is_fout(refdata: ReferenceData) -> None:
    dubbel = Database(2, Omgeving.P, OLTP, "MSSQL", None, "ada_prd")
    bevinding = check_database_naam_unique(dubbel, [ADA_PRD], refdata)
    assert bevinding is not None
    assert (bevinding.niveau, bevinding.melding) == (
        Niveau.FOUT,
        "Database_naam ada_prd bestaat al in Productie.",
    )


DBST = Vm(1, "MS-DBST-A01", Omgeving.T, "DB", "WINDOWS", "DBS")
ADA_TST = Database(5, Omgeving.T, OLTP, "MSSQL", None, "ADA_TST")


def test_vr011_passende_server_van_het_product(refdata: ReferenceData) -> None:
    assert check_database_server(ADA_TST, DBST, {1}, refdata) == ()
    assert check_database_server(ADA_TST, None, {1}, refdata) == ()


def test_vr011_server_van_ander_product_geeft_waarschuwing(refdata: ReferenceData) -> None:
    bevindingen = check_database_server(ADA_TST, DBST, {2}, refdata)
    assert [(b.niveau, b.melding) for b in bevindingen] == [
        (Niveau.WAARSCHUWING, "Server MS-DBST-A01 hoort niet bij dit product.")
    ]


def test_vr011_server_in_andere_omgeving_en_verkeerd_type_geeft_waarschuwingen(
    refdata: ReferenceData,
) -> None:
    server = Vm(1, "LX-DBEA-A01", Omgeving.A, "REPORTING", "UBUNTU", "DBE")
    bevindingen = check_database_server(ADA_TST, server, {1}, refdata)
    assert [b.melding for b in bevindingen] == [
        "Server LX-DBEA-A01 staat in Acceptatie, de database in Test.",
        "Server LX-DBEA-A01 past niet bij MSSQL/OLTP (verwacht alias DBS en OS Windows).",
    ]
    assert {b.niveau for b in bevindingen} == {Niveau.WAARSCHUWING}


def test_vr012_loadbalancer_in_ap_met_fe_be_is_goed(refdata: ReferenceData) -> None:
    assert check_loadbalancer_placement("ada-productie-fe", "FE", Omgeving.P, refdata) == ()


def test_vr012_overschreven_loadbalancer_in_test_met_tier_db(refdata: ReferenceData) -> None:
    bevindingen = check_loadbalancer_placement("ada-x", "DB", Omgeving.T, refdata)
    assert [b.melding for b in bevindingen] == [
        "Loadbalancer ada-x staat in Test; loadbalancers horen alleen in Acceptatie en "
        "Productie (handmatig overschreven).",
        "Loadbalancer ada-x heeft Tier DB; loadbalancers zijn er alleen voor FE en BE "
        "(handmatig overschreven).",
    ]


def test_vr012_cluster_volgens_de_regels_geeft_geen_bevinding(refdata: ReferenceData) -> None:
    assert (
        check_cluster_placement("AG ADA_AG", ClusterType.AG, Omgeving.P, [ADA_PRD], refdata) == ()
    )


def test_vr012_ag_in_test_geeft_waarschuwing(refdata: ReferenceData) -> None:
    bevindingen = check_cluster_placement("AG ADA_AG", ClusterType.AG, Omgeving.T, [], refdata)
    assert [b.melding for b in bevindingen] == [
        "AG ADA_AG staat in Test; clusters horen alleen in Acceptatie en Productie "
        "(handmatig overschreven)."
    ]


@pytest.mark.parametrize(
    ("database", "fragment"),
    [
        (Database(2, Omgeving.P, RAPPORTAGE, "MSSQL", "R", "ADA_R_PRD"), "geen OLTP-database"),
        (Database(3, Omgeving.P, OLTP, "MYSQL", None, None), "#3 (MySQL) hoort niet"),
        (Database(4, Omgeving.A, OLTP, "MSSQL", None, "ADA_ACC"), "staat in Acceptatie"),
    ],
)
def test_vr012_database_hoort_niet_in_dit_cluster(
    database: Database, fragment: str, refdata: ReferenceData
) -> None:
    bevindingen = check_cluster_placement(
        "AG ADA_AG", ClusterType.AG, Omgeving.P, [database], refdata
    )
    assert len(bevindingen) == 1
    assert fragment in bevindingen[0].melding


def test_vr012_database_handmatig_in_verkeerd_cluster(refdata: ReferenceData) -> None:
    assert check_database_cluster_type(ADA_PRD, ClusterType.AG, refdata) is None
    assert check_database_cluster_type(ADA_PRD, None, refdata) is None
    bevinding = check_database_cluster_type(ADA_TST, ClusterType.AG, refdata)
    assert bevinding is not None
    assert bevinding.melding == (
        "Database ADA_TST hoort volgens de regels niet in dit cluster (handmatig overschreven)."
    )


@pytest.mark.parametrize(("aantal", "niveau"), [(0, Niveau.ONVOLLEDIG), (1, Niveau.WAARSCHUWING)])
def test_vr013_te_weinig_leden(aantal: int, niveau: Niveau) -> None:
    bevinding = check_cluster_members("ADA_AG", aantal)
    assert bevinding is not None
    assert bevinding.niveau is niveau
    assert bevinding.melding == (
        f"Cluster ADA_AG heeft {aantal} databaseserver(s); hoge beschikbaarheid vraagt er "
        "minstens 2."
    )


def test_vr013_twee_leden_is_genoeg() -> None:
    assert check_cluster_members("ADA_AG", 2) is None


def test_vr014_placeholder_url_geeft_waarschuwing(refdata: ReferenceData) -> None:
    url = refdata.kubernetes_clusters["MCP_OTA"].url_api_server
    bevinding = check_placeholder("MCP_OTA", url, refdata)
    assert bevinding is not None
    assert bevinding.melding == "URL_API_Server is nog niet bekend (placeholder)."


@pytest.mark.parametrize(
    ("cluster", "url"), [("MCP_OTA", "https://echt.example:6443"), (None, None), ("X", "y")]
)
def test_vr014_echte_of_overschreven_url_geeft_geen_waarschuwing(
    cluster: str | None, url: str | None, refdata: ReferenceData
) -> None:
    assert check_placeholder(cluster, url, refdata) is None


def test_vr017_lege_server_pool(refdata: ReferenceData) -> None:
    bevinding = check_server_pool("ada-productie-fe", [])
    assert bevinding is not None
    assert bevinding.melding == "Loadbalancer ada-productie-fe heeft geen servers in de pool."
    assert check_server_pool("ada-productie-fe", [DBST]) is None


@pytest.mark.parametrize(
    ("naam", "omgeving"),
    [("ADA_LEGACY_ACC", Omgeving.A), ("ADA_PRD", Omgeving.P), (None, Omgeving.P)],
)
def test_vr021_overschreven_naam_past_bij_omgeving(
    naam: str | None, omgeving: Omgeving, regelset: Regelset, refdata: ReferenceData
) -> None:
    database = Database(1, omgeving, OLTP, "MSSQL", None, naam)
    assert check_database_naam_omgeving(database, regelset, refdata) is None


@pytest.mark.parametrize(("naam", "omgeving"), [("ADA_OUD", Omgeving.A), ("ADA_PRD", Omgeving.A)])
def test_vr021_overschreven_naam_past_niet_bij_omgeving(
    naam: str, omgeving: Omgeving, regelset: Regelset, refdata: ReferenceData
) -> None:
    database = Database(1, omgeving, OLTP, "MSSQL", None, naam)
    bevinding = check_database_naam_omgeving(database, regelset, refdata)
    assert bevinding is not None
    assert bevinding.melding == (
        f"Database_naam {naam}: de omgeving is niet uit de naam af te leiden of past niet bij "
        "Acceptatie."
    )


def test_vr023_beheer_loadbalancer_anders_dan_managed() -> None:
    assert check_lb_beheer("MANAGED") is None
    assert check_lb_beheer(None) is None
    bevinding = check_lb_beheer("UNMANAGED")
    assert bevinding is not None
    assert bevinding.melding == "Loadbalancers zijn volgens ISK_data_v2 altijd Managed"
