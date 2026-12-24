"""Stand van databases, clusters en loadbalancers (DR-015 t/m DR-030, FR-030, AR-1 t/m AR-9)."""

from dataclasses import replace

import pytest

from isk.domain.codes import Niveau, Omgeving, VeldStatusCode
from isk.domain.conventions.regelset import Regelset
from isk.domain.infra_state import (
    DatabaseState,
    InfraState,
    ProductBasis,
    apply_choices,
    assign_databases,
    choose_cluster,
    choose_database_server,
    derive_infrastructure,
    drop_vm,
    obsolete_keys,
    revert_field,
)
from isk.domain.model import Vm
from isk.domain.overrides import Veld
from isk.domain.refdata import ReferenceData
from isk.domain.validation.infra_findings import (
    InfraCheck,
    check_one_database_per_ag,
    check_suffix_free,
)

HAND = VeldStatusCode.OVERSCHREVEN
VOORSTEL = VeldStatusCode.VOORSTEL_OVERGENOMEN


def _vm(vm_id: int, naam: str) -> Vm:
    tier = {"WEB": "FE", "APP": "BE", "DBS": "DB", "DBE": "REPORTING"}[naam[3:6]]
    os = "WINDOWS" if naam.startswith("MS") else "UBUNTU"
    return Vm(vm_id, naam, Omgeving(naam[6]), tier, os, naam[3:6])


@pytest.fixture
def basis(regelset: Regelset, refdata: ReferenceData) -> ProductBasis:
    namen = ("MS-DBSO-A01", "MS-DBSP-A01", "MS-DBSP-A02", "MS-WEBP-A01", "MS-WEBP-A02")
    vms = tuple(_vm(i, naam) for i, naam in enumerate(namen, start=1))
    return ProductBasis("ada", "10000083", regelset, refdata, vms)


def _db(db_id: int, omgeving: str, **velden: str | None) -> DatabaseState:
    gegevens = {"database_rol": "OLTP", "rdbms": "MSSQL", "rdbms_versie": "2022", **velden}
    return DatabaseState(id=db_id, omgeving=Veld(omgeving, afgeleide_waarde=omgeving), **gegevens)  # type: ignore[arg-type]


def _af(basis: ProductBasis, *databases: DatabaseState) -> InfraState:
    return derive_infrastructure(InfraState(databases), basis)


def _regels(state: InfraState, basis: ProductBasis) -> set[tuple[str, Niveau]]:
    alle = InfraCheck(state, basis, {}).findings().values()
    return {(b.regel, b.niveau) for lijst in alle for b in lijst}


def test_us0303_vier_omgevingen_geven_twee_ags(basis: ProductBasis) -> None:
    state = _af(basis, *(_db(i, o) for i, o in enumerate("OTAP", start=1)))
    assert [db.naam for db in state.databases] == ["ADA_DEV", "ADA_TST", "ADA_ACC", "ADA_PRD"]
    assert {db.rdbms_licentie.waarde for db in state.databases} == {"STANDARD"}
    ags = [
        (a.naam, a.ag_listener_naam.waarde, a.omgeving.waarde) for a in state.availability_groups
    ]
    assert ags == [("ADA_AG", "ADA_AGLA", "A"), ("ADA_AG", "ADA_AGLP", "P")]
    assert {a.ag_listener_poort.waarde for a in state.availability_groups} == {"1433"}
    assert state.availability_groups[1].cluster_members.waarde == ("MS-DBSP-A01", "MS-DBSP-A02")
    assert state.innodb_clusters == ()


def test_us0304_loadbalancer_alleen_voor_fe_en_be_in_a_en_p(basis: ProductBasis) -> None:
    (lb,) = _af(basis).loadbalancers
    velden = (lb.naam, lb.type_lb.waarde, lb.beheer.waarde, lb.server_poort.waarde)
    assert velden == ("ada-productie-fe", "F5", "MANAGED", "443")
    assert lb.server_pool.waarde == ("MS-WEBP-A01", "MS-WEBP-A02")
    test = replace(basis, vms=(_vm(1, "MS-WEBT-A01"),))
    assert _af(test).loadbalancers == ()


def test_dr024_enige_kandidaat_wordt_vastgelegd_en_wijzigt_niet_meer(basis: ProductBasis) -> None:
    state = _af(basis, _db(1, "O"))
    server = state.databases[0].database_server
    assert (server.waarde, server.status) == ("MS-DBSO-A01", VOORSTEL)
    andere = replace(basis, vms=(*basis.vms, _vm(9, "MS-DBSO-A02")))
    assert derive_infrastructure(state, andere).databases[0].database_server.waarde == "MS-DBSO-A01"


def test_dr024_twee_of_geen_kandidaten_laten_de_server_leeg(basis: ProductBasis) -> None:
    twee = replace(basis, vms=(*basis.vms, _vm(9, "MS-DBSO-A02")))
    state = _af(twee, _db(1, "O"), _db(2, "T"), _db(3, "P"))
    assert [db.database_server.waarde for db in state.databases] == [None, None, None]
    assert ("VR-016", Niveau.ONVOLLEDIG) in _regels(state, twee)


def test_fr023_keuze_van_de_server(basis: ProductBasis) -> None:
    huidig = _af(basis, _db(1, "O")).databases[0].database_server
    assert choose_database_server(huidig, "MS-DBSO-A01") == huidig
    assert choose_database_server(huidig, None) == Veld()
    assert choose_database_server(huidig, "MS-DBSP-A01").status is HAND


def test_dr030_mysql_databases_delen_een_innodb_cluster(basis: ProductBasis) -> None:
    leden = tuple(_vm(i, f"LX-DBSP-A0{i}") for i in (1, 2, 3))
    mysql = {"rdbms": "MYSQL", "rdbms_versie": "8.4"}
    state = _af(
        replace(basis, vms=leden), _db(1, "P", **mysql), _db(2, "P", database_suffix="LOG", **mysql)
    )
    (cluster,) = state.innodb_clusters
    assert len(state.databases_in(cluster.sleutel)) == 2
    assert cluster.cluster_members.waarde == ("LX-DBSP-A01", "LX-DBSP-A02", "LX-DBSP-A03")
    assert state.availability_groups == ()


def test_fr030_ag_zonder_database_verdwijnt(basis: ProductBasis) -> None:
    state = _af(basis, _db(1, "P"))
    assert len(state.availability_groups) == 1
    assert derive_infrastructure(replace(state, databases=()), basis).availability_groups == ()


def test_vr018_ag_met_live_veld_blijft_staan(basis: ProductBasis) -> None:
    state = _af(basis, _db(1, "P"))
    ag = replace(state.availability_groups[0], ag_listener_vip="192.0.2.20")
    state = derive_infrastructure(replace(state.with_object(ag), databases=()), basis)
    assert state.availability_groups[0].naam == "ADA_AG"
    assert obsolete_keys(state, basis) == {ag.sleutel}
    assert ("VR-018", Niveau.WAARSCHUWING) in _regels(state, basis)


def test_dr025_overschreven_omgeving_verplaatst_de_database(basis: ProductBasis) -> None:
    state = _af(basis, _db(1, "P"))
    db = apply_choices(state.databases[0], {"omgeving": "O"})
    state = derive_infrastructure(state.with_object(db), basis)
    db = state.databases[0]
    assert (db.naam, db.database_server.waarde, db.cluster.waarde) == (
        "ADA_DEV",
        "MS-DBSO-A01",
        None,
    )
    assert state.availability_groups == ()
    terug = derive_infrastructure(revert_field(state, db, "omgeving"), basis)
    assert terug.databases[0].naam == "ADA_PRD"
    assert len(terug.availability_groups) == 1


def test_dr028_andere_database_in_een_ag_laat_de_vorige_zonder_cluster(
    basis: ProductBasis,
) -> None:
    state = _af(basis, _db(1, "P"), _db(2, "P", database_suffix="REPORT"))
    eerste = state.databases[0].cluster.waarde
    assert eerste is not None
    state = derive_infrastructure(assign_databases(state, eerste, {2}), basis)
    assert [db.cluster.waarde for db in state.databases] == [None, eerste]
    assert state.availability_groups[0].naam == "ADA_REPORT_AG"
    assert check_one_database_per_ag(state) == ()
    terug = assign_databases(state, eerste, {1})
    assert terug.databases[0].cluster.status is VeldStatusCode.AUTOMATISCH


def test_vr012_twee_databases_in_een_ag_is_een_fout(basis: ProductBasis) -> None:
    state = _af(basis, _db(1, "P"), _db(2, "P", database_suffix="REPORT"))
    ander = choose_cluster(state.databases[1], state.databases[0].cluster.waarde)
    state = derive_infrastructure(state.with_object(ander), basis)
    (fout,) = check_one_database_per_ag(state)
    assert fout.niveau is Niveau.FOUT
    assert "kan maar één database bevatten" in fout.melding


def test_vr010_dubbele_database_naam_is_een_fout(basis: ProductBasis) -> None:
    assert ("VR-010", Niveau.FOUT) in _regels(_af(basis, _db(1, "P"), _db(2, "P")), basis)
    uniek = _af(basis, _db(1, "P"), _db(2, "P", database_suffix="REPORT"))
    assert ("VR-010", Niveau.FOUT) not in _regels(uniek, basis)


def test_dr019_ontkoppelde_vm_verdwijnt_uit_een_eigen_lijst(basis: ProductBasis) -> None:
    state = _af(basis, _db(1, "O"))
    lb = apply_choices(state.loadbalancers[0], {"server_pool": ("MS-WEBP-A01", "MS-WEBP-A02")})
    state = drop_vm(state.with_object(lb), "MS-WEBP-A01", verdwijnt=False)
    assert state.loadbalancers[0].server_pool.waarde == ("MS-WEBP-A02",)
    assert state.loadbalancers[0].server_pool.status is HAND


def test_vr011_server_blijft_tot_de_vm_verdwijnt(basis: ProductBasis) -> None:
    state = _af(basis, _db(1, "O"))
    blijft = drop_vm(state, "MS-DBSO-A01", verdwijnt=False)
    assert blijft.databases[0].database_server.waarde == "MS-DBSO-A01"
    weg = drop_vm(state, "MS-DBSO-A01", verdwijnt=True)
    assert weg.databases[0].database_server == Veld()


def test_vr015_vr023_overschreven_naam_die_afwijkt(basis: ProductBasis) -> None:
    state = _af(basis, _db(1, "P"))
    ag = apply_choices(state.availability_groups[0], {"ag_naam": "EIGEN_AG"})
    state = derive_infrastructure(state.with_object(ag), basis)
    assert ("VR-023", Niveau.WAARSCHUWING) in _regels(state, basis)
    assert ("VR-015", Niveau.WAARSCHUWING) not in _regels(state, basis)
    ander = replace(basis, product_code="cef")
    state = derive_infrastructure(state, ander)
    assert state.availability_groups[0].naam == "EIGEN_AG"
    assert ("VR-015", Niveau.WAARSCHUWING) in _regels(state, ander)


def test_ar10_ongeldig_ip_adres_is_een_waarschuwing(basis: ProductBasis) -> None:
    state = _af(basis)
    for adres, verwacht in (("192.0.2.10", False), ("geen ip", True)):
        met = state.with_object(replace(state.loadbalancers[0], lb_vip=adres))
        assert (("AR-10", Niveau.WAARSCHUWING) in _regels(met, basis)) is verwacht


def test_dr016_zonder_tenant_blijft_type_lb_leeg(basis: ProductBasis) -> None:
    zonder = replace(basis, tenant_ap=None)
    state = _af(zonder)
    assert state.loadbalancers[0].type_lb.waarde is None


@pytest.mark.parametrize(
    ("nieuw", "geweigerd"),
    [
        ({}, True),
        ({"database_suffix": "LOG"}, True),
        ({"database_suffix": "REPORT"}, False),
        ({"rdbms": "MYSQL"}, False),
        ({"database_rol": "RAPPORTAGE"}, False),
    ],
)
def test_vr009_oltp_database_heeft_een_eigen_suffix(nieuw: dict[str, str], geweigerd: bool) -> None:
    andere = [_db(1, "P"), _db(2, "P", database_suffix="LOG")]
    bevinding = check_suffix_free(_db(3, "P", **nieuw), andere)
    assert (bevinding is not None) is geweigerd
    assert check_suffix_free(_db(3, "P"), andere[1:]) is None
