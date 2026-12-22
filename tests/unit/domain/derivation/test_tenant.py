"""DR-001 t/m DR-004: Product_code en tenants (PRD §7.2, §15.1)."""

from dataclasses import replace

import pytest

from isk.domain.codes import Omgeving, VeldStatusCode
from isk.domain.derivation.tenant import (
    GEEN,
    derive_tenant_ap,
    derive_tenant_ot,
    derive_vm_tenant,
    normalize_product_code,
    resolve_tenant,
)
from isk.domain.overrides import Veld
from isk.domain.refdata import ReferenceData


@pytest.mark.parametrize(("invoer", "verwacht"), [("CISZa ", "cisza"), (" ada", "ada")])
def test_dr001_product_code_wordt_genormaliseerd(invoer: str, verwacht: str) -> None:
    assert normalize_product_code(invoer) == verwacht


def test_dr001_lege_product_code_blijft_leeg() -> None:
    assert normalize_product_code("   ") == ""


@pytest.mark.parametrize(
    ("kavel", "verwacht"),
    [("OLAV", "10000141"), ("UZI", "10000111"), ("KOPPELVLAK", "10000081")],
)
def test_dr002_kavel_met_een_tenant_wordt_voorgeselecteerd(
    kavel: str, verwacht: str, refdata: ReferenceData
) -> None:
    assert derive_tenant_ap(kavel, refdata) == verwacht


@pytest.mark.parametrize("kavel", ["ADR", "OT", "ONBEKEND", None])
def test_dr002_geen_of_meerdere_tenants_geeft_geen_voorselectie(
    kavel: str | None, refdata: ReferenceData
) -> None:
    assert derive_tenant_ap(kavel, refdata) is None


@pytest.mark.parametrize(
    ("tenant_ap", "verwacht"),
    [("10000083", "10000067"), ("10000111", "10000111"), ("10000141", "10000141")],
)
def test_dr003_tenant_ot_landingzone_naar_ot_greenfield_naar_zichzelf(
    tenant_ap: str, verwacht: str, refdata: ReferenceData
) -> None:
    assert derive_tenant_ot(tenant_ap, refdata) == verwacht


@pytest.mark.parametrize("tenant_ap", [None, "99999999", "10000067"])
def test_dr003_lege_onbekende_of_ot_tenant_geeft_geen_tenant_ot(
    tenant_ap: str | None, refdata: ReferenceData
) -> None:
    assert derive_tenant_ot(tenant_ap, refdata) is None


def test_dr003_zonder_ot_tenant_geen_tenant_ot(refdata: ReferenceData) -> None:
    zonder_ot = replace(
        refdata, tenants={k: v for k, v in refdata.tenants.items() if k != "10000067"}
    )
    assert derive_tenant_ot("10000083", zonder_ot) is None


@pytest.mark.parametrize(
    ("omgeving", "verwacht"),
    [
        (Omgeving.O, "10000067"),
        (Omgeving.T, "10000067"),
        (Omgeving.A, "10000083"),
        (Omgeving.P, "10000083"),
    ],
)
def test_dr004_tenant_van_vm_volgt_omgeving(omgeving: Omgeving, verwacht: str) -> None:
    assert derive_vm_tenant(omgeving, "10000083", "10000067") == verwacht


def test_dr004_uzi_product_heeft_ot_in_greenfield_tenant() -> None:
    assert derive_vm_tenant(Omgeving.T, "10000111", "10000111") == "10000111"


def test_dr004_onbekende_omgeving_geeft_geen_tenant() -> None:
    assert derive_vm_tenant(None, "10000083", "10000067") is None


def test_dr002_nieuw_product_zonder_keuze_krijgt_de_voorselectie() -> None:
    veld = resolve_tenant(Veld(), None, "10000141")
    assert veld == Veld(waarde="10000141", afgeleide_waarde="10000141")


def test_dr002_keuze_gelijk_aan_voorselectie_blijft_automatisch() -> None:
    veld = resolve_tenant(Veld(), "10000141", "10000141")
    assert veld.status is VeldStatusCode.AUTOMATISCH


def test_dr002_andere_keuze_dan_voorselectie_is_overschreven() -> None:
    veld = resolve_tenant(Veld(), "10000087", None)
    assert veld.waarde == "10000087"
    assert veld.status is VeldStatusCode.OVERSCHREVEN
    assert veld.afgeleide_waarde is None


def test_dr002_leegmaken_zet_terug_naar_voorselectie() -> None:
    gekozen = Veld(waarde="10000087", status=VeldStatusCode.OVERSCHREVEN)
    assert resolve_tenant(gekozen, None, None) == Veld()


def test_fr009_gekozen_tenant_blijft_staan_na_kavelwissel() -> None:
    huidig = Veld("10000087", VeldStatusCode.OVERSCHREVEN)
    veld = resolve_tenant(huidig, "10000087", "10000141")
    assert (veld.waarde, veld.afgeleide_waarde) == ("10000087", "10000141")
    assert veld.status is VeldStatusCode.OVERSCHREVEN


def test_dr002_automatische_tenant_volgt_de_kavelwissel() -> None:
    huidig = Veld(waarde="10000083", afgeleide_waarde="10000083")
    veld = resolve_tenant(huidig, None, "10000141")
    assert veld == Veld(waarde="10000141", afgeleide_waarde="10000141")


def test_dr002_dr003_geen_is_een_bewuste_keuze_die_blijft_staan() -> None:
    veld = resolve_tenant(Veld(), GEEN, "10000083")
    assert (veld.waarde, veld.status) == (None, VeldStatusCode.OVERSCHREVEN)
    assert veld.afgeleide_waarde == "10000083"
    assert resolve_tenant(veld, GEEN, "10000083") == veld
    terug = resolve_tenant(veld, None, "10000083")
    assert (terug.waarde, terug.status) == ("10000083", VeldStatusCode.AUTOMATISCH)
