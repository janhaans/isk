"""VM-stand: afleiden, overschrijven en controleren (DR-004 t/m DR-010, AR-1 t/m AR-6)."""

from dataclasses import replace

import pytest

from isk.domain.codes import Niveau, VeldStatusCode
from isk.domain.conventions.regelset import Regelset
from isk.domain.overrides import Veld, apply_choice
from isk.domain.refdata import ReferenceData
from isk.domain.vm_state import (
    Eigenaar,
    VmState,
    check_vm,
    current_choices,
    derive_from_owner,
    derive_vm,
    resolve_server_naam,
    settle_name_choices,
    vm_waits_for,
)

AUTO, HAND = VeldStatusCode.AUTOMATISCH, VeldStatusCode.OVERSCHREVEN


@pytest.fixture
def ada(regelset: Regelset) -> Eigenaar:
    return Eigenaar("ALGEMEEN", "10000083", "10000067", regelset)


def _vm(naam: str) -> VmState:
    return VmState(server_naam=Veld(waarde=naam))


def test_us0301_vm_in_acceptatie_wordt_volledig_afgeleid(
    ada: Eigenaar, refdata: ReferenceData
) -> None:
    vm = derive_vm(_vm("MS-WEBA-A01"), {}, ada, refdata)
    assert [
        v.waarde
        for v in (vm.tier, vm.omgeving, vm.tenant, vm.os, vm.ad_domain, vm.tier_block_storage)
    ] == ["FE", "A", "10000083", "WINDOWS", "MSA", "TIER1"]
    assert (vm.platform, vm.alias) == ("MS", "WEB")
    assert vm.tier.status is AUTO


def test_dr007_onherkenbare_omgeving_volgt_het_tabblad_als_overschreven(
    ada: Eigenaar, refdata: ReferenceData
) -> None:
    vm = derive_vm(_vm("MSAPPPA01"), {}, ada, refdata, tabblad="T")
    assert (vm.omgeving.waarde, vm.omgeving.status) == ("T", HAND)
    assert vm.ad_domain.waarde == "MST"
    assert vm.tier.waarde is None
    assert set(vm_waits_for(vm, ada)) == {"tier", "os"}


def test_dr005_os_en_omgeving_uit_de_naam_zijn_geen_overschrijving(
    ada: Eigenaar, refdata: ReferenceData
) -> None:
    keuzes = {"os": "WINDOWS", "omgeving": "P", "tier": "BE"}
    gelijk = settle_name_choices(None, "MS-APPP-A01", keuzes, ada.regelset, refdata)
    assert gelijk == {"os": None, "omgeving": None, "tier": "BE"}
    anders = settle_name_choices(None, "LX-APPT-A01", keuzes, ada.regelset, refdata)
    assert anders == keuzes


def test_ar3_al_overschreven_os_blijft_overschreven_bij_een_passende_naam(
    ada: Eigenaar, refdata: ReferenceData
) -> None:
    vm = derive_vm(_vm("MS-APPP-A01"), {"os": "UBUNTU"}, ada, refdata)
    keuzes = settle_name_choices(vm, "LX-APPP-A01", {"os": "UBUNTU"}, ada.regelset, refdata)
    assert keuzes == {"os": "UBUNTU"}


def test_ar10_afhankelijke_velden_volgen_de_overschreven_omgeving(
    ada: Eigenaar, refdata: ReferenceData
) -> None:
    vm = derive_vm(_vm("MS-APPP-A01"), {"omgeving": "T"}, ada, refdata)
    assert (vm.omgeving.waarde, vm.omgeving.afgeleide_waarde) == ("T", "P")
    assert (vm.tenant.waarde, vm.ad_domain.waarde) == ("10000067", "MST")
    meldingen = {b.regel for b in check_vm(vm, ada, refdata, {})}
    assert "VR-004" in meldingen


def test_fr026_overschreven_tenant_blijft_en_geeft_vr015(
    ada: Eigenaar, refdata: ReferenceData
) -> None:
    vm = derive_vm(_vm("MS-APPP-A01"), {"tenant": "10000141"}, ada, refdata)
    nieuw = derive_from_owner(vm, replace(ada, tenant_ap="10000082"))
    assert nieuw.tenant.waarde == "10000141"
    labels = {"tenant": {"10000082": "10000082 X", "10000141": "10000141 OLAV"}}
    drift = [b for b in check_vm(nieuw, ada, refdata, labels) if b.regel == "VR-015"]
    assert [(b.onderdeel, b.melding) for b in drift] == [
        (
            "MS-APPP-A01, Tenant",
            "De afgeleide waarde zou nu 10000082 X zijn (overschreven waarde: 10000141 OLAV).",
        )
    ]


@pytest.mark.parametrize("naam", ["MS-APPP-A01", "MS-APPT-A01"])
def test_fr022_zonder_tenant_wacht_de_vm_op_tenant_ap(
    ada: Eigenaar, refdata: ReferenceData, naam: str
) -> None:
    leeg = replace(ada, tenant_ap=None, tenant_ot=None)
    vm = derive_vm(_vm(naam), {}, leeg, refdata)
    assert vm_waits_for(vm, leeg) == {"tenant": "Product heeft geen Tenant_AP"}


def test_fr022_vm_in_test_wacht_op_tenant_ot_als_alleen_die_ontbreekt(
    ada: Eigenaar, refdata: ReferenceData
) -> None:
    zonder_ot = replace(ada, tenant_ot=None)
    vm = derive_vm(_vm("MS-APPT-A01"), {}, zonder_ot, refdata)
    assert vm_waits_for(vm, zonder_ot) == {"tenant": "Product heeft geen Tenant_OT"}


@pytest.mark.parametrize("platform", ["LB", "VA", "NS", "PD"])
def test_vr004_platform_dat_geen_vm_is_geeft_waarschuwing(
    ada: Eigenaar, refdata: ReferenceData, platform: str
) -> None:
    vm = derive_vm(_vm(f"{platform}-APPP-A01"), {}, ada, refdata)
    vr004 = [b.niveau for b in check_vm(vm, ada, refdata, {}) if b.regel == "VR-004"]
    assert vr004 == [Niveau.WAARSCHUWING]
    assert (vm.platform, vm.os.waarde) == (None, None)


def test_ar4_keuze_automatisch_zet_terug_en_ongewijzigd_blijft_ongewijzigd() -> None:
    veld = Veld("B", HAND, "C", "A")
    assert apply_choice(veld, "B") == veld
    assert apply_choice(veld, None) == Veld("C", AUTO, "C", None)
    assert apply_choice(Veld("C", AUTO, "C"), "C").status is HAND


def test_dr005_status_van_server_naam() -> None:
    overgenomen = resolve_server_naam(Veld(), "MS-APPP-A01", "MS-APPP-A01")
    assert overgenomen.status is VeldStatusCode.VOORSTEL_OVERGENOMEN
    assert resolve_server_naam(overgenomen, "MS-APPP-A01", "MS-APPP-A02") is overgenomen
    vrij = resolve_server_naam(Veld(), "MS-APPP-A09", "MS-APPP-A01")
    assert (vrij.status, vrij.afgeleide_waarde) == (HAND, "MS-APPP-A01")


def test_vr016_ontbrekende_velden_noemen_de_vm(ada: Eigenaar, refdata: ReferenceData) -> None:
    vm = derive_vm(_vm("MS-APPP-A01"), {}, ada, refdata)
    ontbreekt = [b for b in check_vm(vm, ada, refdata, {}) if b.niveau is Niveau.ONVOLLEDIG]
    assert {b.melding for b in ontbreekt} == {"Beheer ontbreekt.", "OS_versie ontbreekt."}
    assert {b.onderdeel for b in ontbreekt} == {"MS-APPP-A01"}


def test_dr009_kavel_zonder_domein_is_onvolledig(ada: Eigenaar, refdata: ReferenceData) -> None:
    zonder = replace(ada, kavel="ONBEKEND")
    vm = derive_vm(_vm("MS-APPP-A01"), {}, zonder, refdata)
    assert vm.ad_domain.waarde is None
    assert "DR-009" in {b.regel for b in check_vm(vm, zonder, refdata, {})}
    handmatig = derive_vm(_vm("MS-APPP-A01"), {"ad_domain": "X"}, zonder, refdata)
    assert "DR-009" not in {b.regel for b in check_vm(handmatig, zonder, refdata, {})}
    assert current_choices(handmatig)["ad_domain"] == "X"
