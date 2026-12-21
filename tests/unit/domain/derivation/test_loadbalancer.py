"""DR-015 t/m DR-019: loadbalancers (PRD §7.2)."""

from dataclasses import replace

import pytest

from isk.domain.codes import Beheer, Niveau, Omgeving
from isk.domain.conventions.regelset import Regelset
from isk.domain.derivation.loadbalancer import (
    check_type_lb,
    derive_lb_beheer,
    derive_lb_tier_omgeving,
    derive_lb_vip_naam,
    derive_loadbalancers,
    derive_server_pool,
    derive_server_poort,
    derive_type_lb,
)
from isk.domain.model import Vm
from isk.domain.refdata import ReferenceData


def vm(vm_id: int, naam: str, omgeving: Omgeving | None, tier: str | None) -> Vm:
    return Vm(vm_id, naam, omgeving, tier, "WINDOWS", naam[3:6])


ADA_VMS = [
    vm(1, "MS-WEBP-A02", Omgeving.P, "FE"),
    vm(2, "MS-WEBP-A01", Omgeving.P, "FE"),
    vm(3, "MS-APPP-A01", Omgeving.P, "BE"),
    vm(4, "MS-WEBT-A01", Omgeving.T, "FE"),
    vm(5, "MS-DBSP-A01", Omgeving.P, "DB"),
]


def test_dr015_loadbalancers_per_omgeving_ap_en_tier_fe_be(regelset: Regelset) -> None:
    lbs = derive_loadbalancers("ada", ADA_VMS, regelset)
    assert [(lb.afleidingssleutel, lb.lb_vip_naam) for lb in lbs] == [
        ("LB:P:BE", "ada-productie-be"),
        ("LB:P:FE", "ada-productie-fe"),
    ]


def test_dr015_geen_loadbalancer_in_o_t_of_voor_db_reporting_batch(regelset: Regelset) -> None:
    vms = [
        vm(1, "MS-WEBT-A01", Omgeving.T, "FE"),
        vm(2, "MS-WEBO-A01", Omgeving.O, "FE"),
        vm(3, "MS-DBSA-A01", Omgeving.A, "DB"),
        vm(4, "MS-DBEA-A01", Omgeving.A, "REPORTING"),
        vm(5, "MS-BATA-A01", Omgeving.A, "BATCH"),
        vm(6, "MSAPPPA01", None, None),
    ]
    assert derive_loadbalancers("ada", vms, regelset) == ()
    assert derive_loadbalancers("ada", [], regelset) == ()


@pytest.mark.parametrize(
    ("omgeving", "tier", "verwacht"),
    [(Omgeving.A, "BE", "ada-acceptatie-be"), (Omgeving.P, "FE", "ada-productie-fe")],
)
def test_dr015_lb_vip_naam_volgens_nc04(
    omgeving: Omgeving, tier: str, verwacht: str, regelset: Regelset
) -> None:
    assert derive_lb_vip_naam("ada", omgeving, tier, regelset) == verwacht


@pytest.mark.parametrize(
    ("product_code", "omgeving", "tier"),
    [(None, Omgeving.P, "FE"), ("ada", Omgeving.T, "FE"), ("ada", Omgeving.P, "DB")],
)
def test_dr015_geen_lb_vip_naam_zonder_code_of_buiten_conventie(
    product_code: str | None, omgeving: Omgeving, tier: str, regelset: Regelset
) -> None:
    assert derive_lb_vip_naam(product_code, omgeving, tier, regelset) is None


@pytest.mark.parametrize(
    ("naam", "verwacht"),
    [
        ("ada-acceptatie-be", ("BE", Omgeving.A)),
        ("ada-productie-fe", ("FE", Omgeving.P)),
        ("ADA-X-productie-fe", ("FE", Omgeving.P)),
    ],
)
def test_dr016_tier_en_omgeving_uit_lb_vip_naam(
    naam: str, verwacht: tuple[str, Omgeving], regelset: Regelset
) -> None:
    assert derive_lb_tier_omgeving(naam, regelset) == verwacht


@pytest.mark.parametrize("naam", ["ada-test-fe", "ada-productie-db", "eigen-naam"])
def test_dr016_niet_ontleedbare_naam_geeft_niets(naam: str, regelset: Regelset) -> None:
    assert derive_lb_tier_omgeving(naam, regelset) is None


@pytest.mark.parametrize(
    ("tenant_ap", "verwacht"),
    [("10000083", "F5"), ("10000111", "EDGE_DEZI"), ("10000141", "EDGE_OLAV")],
)
def test_dr017_type_lb_uit_tenant(tenant_ap: str, verwacht: str, refdata: ReferenceData) -> None:
    assert derive_type_lb(tenant_ap, refdata) == verwacht
    assert check_type_lb(tenant_ap, refdata) is None


@pytest.mark.parametrize("tenant_ap", [None, "99999999"])
def test_dr017_lege_tenant_geeft_geen_type_lb(
    tenant_ap: str | None, refdata: ReferenceData
) -> None:
    assert derive_type_lb(tenant_ap, refdata) is None
    assert check_type_lb(tenant_ap, refdata) is None


def test_dr017_greenfield_zonder_edge_geeft_leeg_en_onvolledig(refdata: ReferenceData) -> None:
    zonder_edge = replace(refdata, type_lb={"F5": refdata.type_lb["F5"]})
    assert derive_type_lb("10000141", zonder_edge) is None
    bevinding = check_type_lb("10000141", zonder_edge)
    assert bevinding is not None
    assert bevinding.niveau is Niveau.ONVOLLEDIG


def test_dr018_beheer_managed_en_server_poort_443(refdata: ReferenceData) -> None:
    assert derive_lb_beheer() is Beheer.MANAGED
    assert derive_server_poort(refdata) == "443"


def test_dr018_zonder_standaardpoort_geen_server_poort(refdata: ReferenceData) -> None:
    assert derive_server_poort(replace(refdata, standaardwaarden={})) is None


def test_dr019_server_pool_zelfde_tier_en_omgeving_gesorteerd() -> None:
    pool = derive_server_pool("FE", Omgeving.P, ADA_VMS)
    assert [v.server_naam for v in pool] == ["MS-WEBP-A01", "MS-WEBP-A02"]


@pytest.mark.parametrize(
    ("tier", "omgeving"), [("FE", Omgeving.A), (None, Omgeving.P), ("FE", None)]
)
def test_dr019_geen_passende_vms_geeft_lege_pool(
    tier: str | None, omgeving: Omgeving | None
) -> None:
    assert derive_server_pool(tier, omgeving, ADA_VMS) == ()
