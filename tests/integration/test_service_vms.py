"""VM's: toevoegen, overschrijven, terugzetten, delen en herberekenen (FR-020 t/m FR-043)."""

from dataclasses import replace

import pytest
from sqlalchemy import select, update
from tests.integration.vm_helpers import (
    ADA,
    DEL,
    UZI,
    Fabriek,
    audit,
    deel_vm,
    maak,
    rij,
    teller,
    vm,
    vm_namen,
)

from isk.domain.codes import Niveau, VeldStatusCode
from isk.persistence.db import transaction
from isk.persistence.models import Os, OsVersie, Tier, Vm
from isk.services.context import Actor
from isk.services.errors import (
    ConfirmationError,
    ConflictError,
    NotAuthorizedError,
    NotFoundError,
    ServiceError,
    ValidationFailedError,
)
from isk.services.products import (
    ProductInvoer,
    UpdateResult,
    get_product,
    list_products,
    revert_tenant,
    tenant_revert_preview,
    update_product,
)
from isk.services.sharing import (
    VM_SOORT,
    link_object,
    search_objects,
    unlink_object,
    unlink_preview,
)
from isk.services.vms import (
    VmInvoer,
    add_vm,
    revert_preview,
    revert_vm_field,
    update_vm,
    vm_form,
)

HAND, AUTO = VeldStatusCode.OVERSCHREVEN, VeldStatusCode.AUTOMATISCH


def _nieuw(volgnummer: str | None, tier: str | None = "BE", **velden: object) -> VmInvoer:
    basis = VmInvoer(
        gekozen_omgeving="P", keuzes={"os": "WINDOWS"}, beheer="MANAGED", os_versie="2022"
    )
    invoer = replace(basis, volgnummer=volgnummer, **velden)  # type: ignore[arg-type]
    return replace(invoer, keuzes={**(invoer.keuzes or {}), "tier": tier})


def test_us0202_dr005_naam_volgt_uit_de_keuzes_en_het_volgnummer(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    formulier = vm_form(seeded, invoerder, "tstada", _nieuw("1"))
    assert (formulier.naam, formulier.invoer.server_naam) == ("MS-APPP-A01", "")
    assert formulier.bevindingen == ()
    add_vm(seeded, invoerder, "tstada", _nieuw("1"), versie_teller=1)
    r = rij(seeded, "tstada", "P", "MS-APPP-A01")
    assert r.state.server_naam.status is VeldStatusCode.VOORSTEL_OVERGENOMEN
    assert (r.state.os.status, r.state.omgeving.status) == (AUTO, AUTO)


def test_dr005_velden_zijn_al_ingevuld_zonder_volgnummer(seeded: Fabriek, invoerder: Actor) -> None:
    maak(seeded, invoerder, ADA)
    formulier = vm_form(seeded, invoerder, "tstada", _nieuw(None))
    assert (formulier.naam, formulier.opbouw.melding) == ("", "Wacht op: Volgnummer")
    assert formulier.opbouw.vrij_volgnummer == "01"
    assert formulier.state.tier.waarde == "BE"
    assert formulier.state.ad_domain.waarde == "msp.mhscibg.nl"
    assert formulier.bevindingen == ()
    with pytest.raises(ValidationFailedError, match="Volgnummer is verplicht"):
        add_vm(seeded, invoerder, "tstada", _nieuw(None), versie_teller=1)


def test_fr040_dr005_bezet_volgnummer_wordt_geweigerd(seeded: Fabriek, invoerder: Actor) -> None:
    maak(seeded, invoerder, ADA)
    vm(seeded, invoerder, "tstada", "MS-APPP-A01")
    formulier = vm_form(seeded, invoerder, "tstada", _nieuw("01"))
    assert formulier.bevindingen == ()
    assert formulier.bestaand is not None
    assert formulier.bestaand.gekoppeld  # al van dit product: er valt niets te koppelen
    with pytest.raises(ValidationFailedError, match="niet vrij") as exc:
        add_vm(seeded, invoerder, "tstada", _nieuw("01"), versie_teller=2)
    melding = exc.value.bevindingen[0].melding
    assert "Volgnummer is niet vrij: Server_naam MS-APPP-A01 bestaat al" in melding
    assert "Eerstvolgende vrije nummer: 02" in melding
    assert vm_namen(seeded) == {"MS-APPP-A01"}
    add_vm(seeded, invoerder, "tstada", _nieuw("02"), versie_teller=2)
    andere_tier = vm_form(seeded, invoerder, "tstada", _nieuw("01", "FE"))
    assert andere_tier.bevindingen == ()  # vrij per combinatie van OS, rol, omgeving en kavel


@pytest.mark.parametrize("naam", ["", "ms-appp-a01"])
def test_fr042_bestaande_vm_van_ander_product_is_te_koppelen_vanuit_toevoegen(
    seeded: Fabriek, invoerder: Actor, naam: str
) -> None:
    maak(seeded, invoerder, ADA, DEL)
    vm_id = vm(seeded, invoerder, "tstdel", "MS-APPP-A01")
    invoer = _nieuw("01", server_naam=naam)
    formulier = vm_form(seeded, invoerder, "tstada", invoer)
    assert formulier.bevindingen == ()  # nog geen fout: het kan dezelfde VM zijn
    bestaand = formulier.bestaand
    assert bestaand is not None
    assert not bestaand.gekoppeld
    assert (bestaand.id, bestaand.naam) == (vm_id, "MS-APPP-A01")
    assert (bestaand.producten, bestaand.omgevingen) == (("tstdel",), ("P",))
    with pytest.raises(ValidationFailedError, match="bestaat al"):  # geen tweede VM met die naam
        add_vm(seeded, invoerder, "tstada", invoer, versie_teller=1)
    link_object(seeded, invoerder, VM_SOORT, "tstada", bestaand.id, versie_teller=1)
    assert rij(seeded, "tstada", "P", "MS-APPP-A01").producten == ("tstada", "tstdel")
    assert vm_namen(seeded) == {"MS-APPP-A01"}
    daarna = vm_form(seeded, invoerder, "tstada", invoer).bestaand
    assert daarna is not None
    assert daarna.gekoppeld


@pytest.mark.parametrize("nummer", ["0", "100", "A1"])
def test_dr005_ongeldig_volgnummer_wordt_geweigerd(
    seeded: Fabriek, invoerder: Actor, nummer: str
) -> None:
    maak(seeded, invoerder, ADA)
    formulier = vm_form(seeded, invoerder, "tstada", _nieuw(nummer))
    assert [b.veld for b in formulier.bevindingen] == ["volgnummer"]
    with pytest.raises(ValidationFailedError, match="getal van 01 tot en met 99"):
        add_vm(seeded, invoerder, "tstada", _nieuw(nummer), versie_teller=1)


def test_ar10_zelf_getypte_naam_gaat_voor_de_samengestelde(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    invoer = _nieuw("01", server_naam="ms-appp-a77")
    assert vm_form(seeded, invoerder, "tstada", invoer).naam == "MS-APPP-A77"
    add_vm(seeded, invoerder, "tstada", invoer, versie_teller=1)
    assert rij(seeded, "tstada", "P", "MS-APPP-A77").state.server_naam.status is HAND


@pytest.mark.parametrize(
    ("keuzes", "tabblad", "naam"),
    [
        ({"os": "WINDOWS"}, "P", "MS-APPP-A01"),
        ({"os": "UBUNTU"}, "T", "LX-APPT-A01"),
        ({"os": "UBUNTU", "omgeving": "A"}, "P", "LX-APPA-A01"),  # keuze gaat voor het tabblad
        ({"omgeving": "A"}, "P", None),  # zonder OS geen naam
    ],
)
def test_fr041_dr005_os_en_omgeving_bepalen_de_naam(
    seeded: Fabriek, invoerder: Actor, keuzes: dict[str, str], tabblad: str, naam: str | None
) -> None:
    maak(seeded, invoerder, ADA)
    invoer = _nieuw("01", gekozen_omgeving=tabblad, keuzes=keuzes)
    formulier = vm_form(seeded, invoerder, "tstada", invoer)
    assert formulier.opbouw.server_naam == naam
    assert "platform" not in formulier.keuzelijsten


def test_dr005_os_zonder_platform_geeft_een_melding(seeded: Fabriek, invoerder: Actor) -> None:
    maak(seeded, invoerder, ADA)
    with transaction(seeded) as session:
        session.add(Os(code="AIX", label="AIX", volgorde=9, actief=True))
    invoer = VmInvoer(keuzes={"os": "AIX", "tier": "BE"})
    opbouw = vm_form(seeded, invoerder, "tstada", invoer).opbouw
    assert (opbouw.server_naam, opbouw.melding) == (
        None,
        "OS AIX heeft geen platform in de referentiedata",
    )


def test_ar10_vr004_vr006_afwijkende_os_en_omgeving_blijven_handmatig(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    vm(seeded, invoerder, "tstada", "LX-APPP-A01", keuzes={"os": "WINDOWS", "omgeving": "A"})
    r = rij(seeded, "tstada", "A", "LX-APPP-A01")
    assert (r.state.os.status, r.state.omgeving.status) == (HAND, HAND)
    assert {"VR-004", "VR-006"} <= {b.regel for b in r.bevindingen}


def test_fr040_bepalende_gegevens_van_een_opgeslagen_vm_liggen_vast(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    vm_id = vm(seeded, invoerder, "tstada", "MS-APPP-A01", os_versie="2019")
    voor = rij(seeded, "tstada", "P", "MS-APPP-A01").state
    # Ook een verzoek buiten het formulier om wijzigt alleen wat gewijzigd mag worden.
    invoer = VmInvoer(
        server_naam="LX-WEBT-A05",
        keuzes={"os": "UBUNTU", "omgeving": "T", "tenant": "10000141", "tier": "FE"},
        beheer="MANAGED",
        os_versie="2022",
        vlan="v12",
    )
    formulier = vm_form(seeded, invoerder, "tstada", invoer, vm_id)
    assert formulier.vast == {"os", "omgeving", "tier"}
    assert (formulier.naam, formulier.labels["alias"][:3]) == ("MS-APPP-A01", "APP")
    stand = teller(seeded, "tstada")
    update_vm(seeded, invoerder, "tstada", vm_id, invoer, versie_teller=stand)
    na = rij(seeded, "tstada", "P", "MS-APPP-A01").state
    assert (na.server_naam, na.os, na.omgeving, na.tier, na.alias) == (
        voor.server_naam,
        voor.os,
        voor.omgeving,
        voor.tier,
        voor.alias,
    )
    assert (na.beheer, na.os_versie, na.vlan) == ("MANAGED", "2022", "v12")
    assert (na.tenant.waarde, na.tenant.status) == ("10000141", HAND)


def test_fr040_leeg_os_is_na_opslaan_nog_een_keer_in_te_vullen(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    keuzes = {"os": "UBUNTU", "tier": "BE"}
    vm_id = vm(seeded, invoerder, "tstada", "AFWIJKEND", keuzes=keuzes, gekozen_omgeving="P")
    # Een VM van vóór besluit 1.15 kan nog zonder OS zijn opgeslagen.
    with transaction(seeded) as session:
        session.execute(update(Vm).values(os_id=None, os_versie_id=None))
    with pytest.raises(ValidationFailedError, match="OS is verplicht"):
        _wijzig(seeded, invoerder, vm_id, os=None)
    versie = {"os_versie": "22.04"}
    _wijzig(seeded, invoerder, vm_id, versie, os="UBUNTU")
    _wijzig(seeded, invoerder, vm_id, os="WINDOWS")
    assert rij(seeded, "tstada", "P", "AFWIJKEND").state.os.waarde == "UBUNTU"


@pytest.mark.parametrize(
    ("naam", "omgeving", "afgeleid"),
    [
        ("ms-weba-a01", "A", ("10000083", "msa.mhscibg.nl")),
        ("MS-WEBT-A01", "T", ("10000067", "mst.mhsrijk.nl")),
    ],
)
def test_us0301_vm_toevoegen_leidt_velden_af(
    seeded: Fabriek, invoerder: Actor, naam: str, omgeving: str, afgeleid: tuple[str, str]
) -> None:
    maak(seeded, invoerder, ADA)
    vm(seeded, invoerder, "tstada", naam, os_versie="2022", beheer="MANAGED")
    r = rij(seeded, "tstada", omgeving, naam.upper())
    assert (r.state.tenant.waarde, r.state.ad_domain.waarde) == afgeleid
    assert (r.labels["tier"], r.labels["os"], r.labels["os_versie"]) == ("FE", "Windows", "2022")
    assert r.labels["tier_block_storage"] == "Tier1"
    assert r.bevindingen == ()


@pytest.mark.parametrize(
    ("invoer", "regel"),
    [
        (VmInvoer(""), "VR-016"),
        (VmInvoer("X" * 31), "AR-10"),
        (VmInvoer("MS-APPP-A01", keuzes={"tier": "ONZIN"}), "AR-10"),
        (VmInvoer("MS-APPP-A01", keuzes={"omgeving": "B"}), "AR-10"),
        (VmInvoer("MS-APPP-A01", beheer="ONZIN"), "AR-10"),
        (VmInvoer("LX-APPP-A01", os_versie="ONZIN"), "AR-10"),
    ],
)
def test_ar10_niet_op_te_slaan_vm_wordt_geweigerd(
    seeded: Fabriek, invoerder: Actor, invoer: VmInvoer, regel: str
) -> None:
    maak(seeded, invoerder, ADA)
    with pytest.raises(ValidationFailedError) as exc:
        add_vm(seeded, invoerder, "tstada", invoer, versie_teller=1)
    assert regel in {b.regel for b in exc.value.bevindingen}
    assert vm_namen(seeded) == set()


@pytest.mark.parametrize(
    ("naam", "stand", "keuzes"),
    [
        ("MS-APPB-A01", ("A", HAND), {}),
        ("MS-WEBOTA-S01", ("A", HAND), {}),
        ("MS-DEVO-001", ("A", HAND), {"os": "WINDOWS", "tier": "BE"}),
        ("MS-DEVO-U01", ("O", AUTO), {"tier": "BE"}),  # leest als rol DEV in omgeving O
    ],
)
def test_fr043_vr020_beheerserver_en_devo_worden_opgeslagen_met_waarschuwing(
    seeded: Fabriek,
    invoerder: Actor,
    naam: str,
    stand: tuple[str, VeldStatusCode],
    keuzes: dict[str, str],
) -> None:
    maak(seeded, invoerder, ADA)
    vm(seeded, invoerder, "tstada", naam, gekozen_omgeving="A", keuzes=keuzes)
    omgeving, status = stand
    r = rij(seeded, "tstada", omgeving, naam)
    assert r.state.omgeving.status is status
    assert [b.niveau for b in r.bevindingen if b.regel == "VR-020"] == [Niveau.WAARSCHUWING]


def test_vr025_os_versie_van_ander_os_wordt_opgeslagen_met_waarschuwing(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    vm(seeded, invoerder, "tstada", "LX-APPP-A01", os_versie="2022")
    r = rij(seeded, "tstada", "P", "LX-APPP-A01")
    assert (r.state.os_versie, r.labels["os_versie"]) == ("2022", "2022")
    assert ("VR-025", Niveau.WAARSCHUWING) in {(b.regel, b.niveau) for b in r.bevindingen}


def test_fr040_server_naam_is_globaal_uniek(seeded: Fabriek, invoerder: Actor) -> None:
    maak(seeded, invoerder, ADA, DEL)
    vm(seeded, invoerder, "tstada", "MS-APPP-A01")
    with pytest.raises(ValidationFailedError, match="bestaat al"):
        vm(seeded, invoerder, "tstdel", "ms-appp-a01")


def test_vr007_afwijkende_kavelletter_is_waarschuwing_op_het_product(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    vm(seeded, invoerder, "tstada", "MS-WEBP-X99")
    bevindingen = get_product(seeded, "tstada").bevindingen
    assert ("VR-007", Niveau.WAARSCHUWING, "MS-WEBP-X99") in {
        (b.regel, b.niveau, b.onderdeel) for b in bevindingen
    }
    overzicht = list_products(seeded).rijen[0]
    assert (overzicht.waarschuwingen, overzicht.blokkerend) == (1, 0)


def _wijzig(
    factory: Fabriek,
    actor: Actor,
    vm_id: int,
    los: dict[str, str] | None = None,
    **velden: object,
) -> None:
    basis = vm_form(factory, actor, "tstada", None, vm_id).invoer
    keuzes = {**(basis.keuzes or {}), **velden}
    update_vm(
        factory,
        actor,
        "tstada",
        vm_id,
        replace(basis, keuzes=keuzes, **(los or {})),  # type: ignore[arg-type]
        versie_teller=teller(factory, "tstada"),
    )


def test_us0203_us0204_overschrijven_melding_en_terugzetten(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    vm_id = vm(seeded, invoerder, "tstada", "MS-APPP-A01")
    _wijzig(seeded, invoerder, vm_id, ad_domain="EIGEN")
    assert rij(seeded, "tstada", "P", "MS-APPP-A01").state.ad_domain.status is HAND
    # Kavelwissel: de handmatige waarde blijft, de tenant volgt (FR-026, AR-2).
    invoer = replace(ADA, kavel="UZI", tenant_ap="10000111")
    update_product(
        seeded,
        invoerder,
        "tstada",
        invoer,
        versie_teller=teller(seeded, "tstada"),
        bevestigd=True,
    )
    r = rij(seeded, "tstada", "P", "MS-APPP-A01")
    assert (r.state.ad_domain.waarde, r.state.tenant.waarde) == ("EIGEN", "10000111")
    assert "De afgeleide waarde zou nu uzip.mhscibg.nl zijn (overschreven waarde: EIGEN)." in {
        b.melding for b in r.bevindingen
    }
    voorbeeld = revert_preview(seeded, invoerder, "tstada", vm_id, "ad_domain")
    assert (voorbeeld.huidig, voorbeeld.afgeleid) == ("EIGEN", "uzip.mhscibg.nl")
    revert_vm_field(
        seeded, invoerder, "tstada", vm_id, "ad_domain", versie_teller=voorbeeld.versie_teller
    )
    veld = rij(seeded, "tstada", "P", "MS-APPP-A01").state.ad_domain
    assert (veld.waarde, veld.status) == ("uzip.mhscibg.nl", AUTO)
    regels = [r for r in audit(seeded, "vm") if (r.veld or "").startswith("ad_domain")]
    assert [(r.veld, r.nieuwe_waarde, r.automatisch) for r in regels] == [
        ("ad_domain", "msp.mhscibg.nl", True),
        ("ad_domain", "EIGEN", False),
        ("ad_domain.veldstatus", "overschreven", False),
        ("ad_domain", "uzip.mhscibg.nl", False),
        ("ad_domain.veldstatus", "automatisch", False),
    ]


def test_fr027_fr040_terugzetten_van_een_vast_of_automatisch_veld_wordt_geweigerd(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    keuzes = {"os": "WINDOWS", "tier": "BE"}
    vm_id = vm(seeded, invoerder, "tstada", "AFWIJKEND", keuzes=keuzes, gekozen_omgeving="T")
    with pytest.raises(ServiceError, match="ligt vast"):
        revert_preview(seeded, invoerder, "tstada", vm_id, "omgeving")
    with pytest.raises(ServiceError, match="al automatisch"):
        revert_preview(seeded, invoerder, "tstada", vm_id, "tenant")
    with pytest.raises(NotFoundError):
        revert_preview(seeded, invoerder, "tstada", vm_id, "vlan")


def test_fr056_fr090_os_versies_horen_bij_het_os_en_gedeactiveerd_blijft_zichtbaar(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    vm_id = vm(seeded, invoerder, "tstada", "MS-APPP-A01", os_versie="2019")
    with transaction(seeded) as session:
        session.execute(update(OsVersie).where(OsVersie.code == "2019").values(actief=False))
    nieuw = vm_form(seeded, invoerder, "tstada", VmInvoer("MS-APPP-A02"))
    versies = nieuw.keuzelijsten["os_versie"]
    assert [k.label for k in versies] == ["2022", "2025"]
    bestaand = vm_form(seeded, invoerder, "tstada", None, vm_id)
    assert "2019 (gedeactiveerd)" in [k.label for k in bestaand.keuzelijsten["os_versie"]]
    _wijzig(seeded, invoerder, vm_id, ad_domain="X")  # ongewijzigde versie blijft toegestaan
    with pytest.raises(ValidationFailedError, match="gedeactiveerd"):
        vm(seeded, invoerder, "tstada", "MS-APPP-A03", os_versie="2019")


@pytest.mark.parametrize(
    ("invoer", "os", "aantal"),
    [
        (VmInvoer(keuzes={"os": "WINDOWS"}), "Windows", 3),  # nog geen Tier, dus nog geen naam
        (VmInvoer(keuzes={"os": "UBUNTU", "tier": "BE"}), "Ubuntu", 2),
        (VmInvoer("LX-APPO-A01"), "Ubuntu", 2),  # de naam bepaalt het OS
        (VmInvoer("MS-APPO-A01", keuzes={"os": "UBUNTU"}), "Ubuntu", 2),  # AR-10
    ],
)
def test_fr056_os_versie_toont_alleen_versies_van_het_os(
    seeded: Fabriek, invoerder: Actor, invoer: VmInvoer, os: str, aantal: int
) -> None:
    maak(seeded, invoerder, ADA)
    formulier = vm_form(seeded, invoerder, "tstada", invoer)
    with transaction(seeded) as session:
        verwacht = set(session.scalars(select(OsVersie.code).join(Os).where(Os.label == os)))
    versies = {k.code for k in formulier.keuzelijsten["os_versie"]}
    assert (versies, len(versies)) == (verwacht, aantal)


def test_fr056_onbekend_os_toont_alle_versies_met_hun_os(seeded: Fabriek, invoerder: Actor) -> None:
    maak(seeded, invoerder, ADA)
    formulier = vm_form(seeded, invoerder, "tstada", VmInvoer("AFWIJKEND"))
    labels = [k.label for k in formulier.keuzelijsten["os_versie"]]
    assert "2022 (Windows)" in labels
    assert any(label.endswith("(Ubuntu)") for label in labels)


def test_fr056_ander_os_wist_de_niet_passende_versie_in_het_formulier(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    past = vm_form(seeded, invoerder, "tstada", VmInvoer("MS-APPP-A01", os_versie="2022"))
    assert past.invoer.os_versie == "2022"
    weg = vm_form(seeded, invoerder, "tstada", VmInvoer("LX-APPP-A01", os_versie="2022"))
    assert (weg.invoer.os_versie, weg.state.os_versie) == (None, None)
    assert "VR-025" not in {b.regel for b in weg.bevindingen}


def test_fr056_opgeslagen_versie_van_ander_os_blijft_zichtbaar_bij_wijzigen(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    vm_id = vm(seeded, invoerder, "tstada", "LX-APPP-A01", os_versie="2022")
    formulier = vm_form(seeded, invoerder, "tstada", None, vm_id)
    windows = [k.label for k in formulier.keuzelijsten["os_versie"] if "Windows" in k.label]
    assert (formulier.invoer.os_versie, windows) == ("2022", ["2022 (Windows)"])
    assert "VR-025" in {b.regel for b in formulier.bevindingen}


def test_fr008_ar2_kavelwissel_toont_impact_en_herberekent_alleen_eigen_vms(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA, DEL)
    vm(seeded, invoerder, "tstada", "MS-APPP-A01")
    gedeeld = vm(seeded, invoerder, "tstdel", "MS-DBSP-A01")
    deel_vm(seeded, invoerder, "tstada", gedeeld)
    invoer = ProductInvoer("Test ADA", "tstada", "UZI", "10000111")
    stand = teller(seeded, "tstada")
    uitkomst = update_product(
        seeded, invoerder, "tstada", invoer, versie_teller=stand, bevestigd=False
    )
    assert uitkomst.impact is not None
    velden = {r.veld: (r.huidig, r.nieuw) for r in uitkomst.impact.afgeleid_wijzigt}
    assert velden["AD_domain van MS-APPP-A01"] == ("msp.mhscibg.nl", "uzip.mhscibg.nl")
    assert not any("MS-DBSP-A01" in v for v in velden)
    assert "VR-007" in {b.regel for b in uitkomst.impact.nieuwe_bevindingen}
    assert rij(seeded, "tstada", "P", "MS-APPP-A01").state.ad_domain.waarde == "msp.mhscibg.nl"
    update_product(seeded, invoerder, "tstada", invoer, versie_teller=stand, bevestigd=True)
    assert rij(seeded, "tstada", "P", "MS-APPP-A01").state.ad_domain.waarde == "uzip.mhscibg.nl"
    assert rij(seeded, "tstada", "P", "MS-DBSP-A01").state.ad_domain.waarde == "msp.mhscibg.nl"
    regels = audit(seeded, "vm")
    kavel = next(r for r in audit(seeded, "product") if r.veld == "kavel")
    domein = next(
        r for r in regels if r.veld == "ad_domain" and r.nieuwe_waarde == "uzip.mhscibg.nl"
    )
    assert (domein.automatisch, domein.correlatie_id) == (True, kavel.correlatie_id)


def test_us0302_vm_delen_dupliceert_niet_en_toont_beide_producten(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA, UZI)
    vm_id = vm(seeded, invoerder, "tstada", "MS-DBSP-A01")
    gevonden = search_objects(seeded, invoerder, VM_SOORT, "tstuzi", "dbsp")
    assert [(g.naam, g.producten) for g in gevonden] == [("MS-DBSP-A01", ("tstada",))]
    assert search_objects(seeded, invoerder, VM_SOORT, "tstuzi", " ") == ()
    assert search_objects(seeded, invoerder, VM_SOORT, "tstuzi", "%") == ()
    deel_vm(seeded, invoerder, "tstuzi", vm_id)
    r = rij(seeded, "tstuzi", "P", "MS-DBSP-A01")
    assert r.producten == ("tstada", "tstuzi")
    # Q-07: een VM staat in één tenant; koppelen verhuist haar niet, maar waarschuwt wel.
    assert r.state.tenant.waarde == "10000083"
    assert "VR-007" not in {b.regel for b in r.bevindingen}
    assert "VR-019" in {b.regel for b in r.bevindingen}
    assert "VR-019" in {b.regel for b in get_product(seeded, "tstuzi").bevindingen}
    assert search_objects(seeded, invoerder, VM_SOORT, "tstuzi", "dbsp") == ()
    with pytest.raises(ServiceError, match="al gekoppeld"):
        deel_vm(seeded, invoerder, "tstuzi", vm_id)
    koppelingen = audit(seeded, "product_vm")
    assert [(k.actie, k.product_code) for k in koppelingen] == [
        ("aanmaken", "tstada"),
        ("aanmaken", "tstuzi"),
    ]


def test_fr042_na_ontkoppelen_volgt_de_vm_het_product_dat_overblijft(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA, UZI)
    vm_id = vm(seeded, invoerder, "tstada", "MS-DBSP-A01")
    deel_vm(seeded, invoerder, "tstuzi", vm_id)
    plan = unlink_preview(seeded, invoerder, VM_SOORT, "tstada", vm_id).plan
    assert (plan.verdwijnt, plan.overige_producten) == (False, ("tstuzi",))
    _ontkoppel(seeded, invoerder, "tstada", vm_id, bevestigd=False)
    r = rij(seeded, "tstuzi", "P", "MS-DBSP-A01")
    assert (r.state.tenant.waarde, r.state.ad_domain.waarde) == ("10000111", "uzip.mhscibg.nl")


def test_fr008_vr019_gedeelde_vm_verhuist_pas_als_alle_producten_verhuizen(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA, DEL)
    vm_id = vm(seeded, invoerder, "tstada", "MS-DBSP-A01")
    deel_vm(seeded, invoerder, "tstdel", vm_id)

    def naar_vws(product: ProductInvoer, *, bevestigd: bool) -> UpdateResult:
        invoer, code = replace(product, tenant_ap="10000087"), product.product_code
        stand = teller(seeded, code)
        return update_product(
            seeded, invoerder, code, invoer, versie_teller=stand, bevestigd=bevestigd
        )

    # Het later gekoppelde product telt net zo zwaar mee als het eerste.
    impact = naar_vws(DEL, bevestigd=False).impact
    assert impact is not None
    assert "VR-019" in {b.regel for b in impact.nieuwe_bevindingen}
    assert impact.afgeleid_wijzigt == ()
    naar_vws(DEL, bevestigd=True)
    assert rij(seeded, "tstada", "P", "MS-DBSP-A01").state.tenant.waarde == "10000083"
    impact = naar_vws(ADA, bevestigd=False).impact
    assert impact is not None
    assert [(r.veld, r.nieuw) for r in impact.afgeleid_wijzigt] == [
        ("Tenant van MS-DBSP-A01", "10000087 VWS")
    ]
    naar_vws(ADA, bevestigd=True)
    r = rij(seeded, "tstdel", "P", "MS-DBSP-A01")
    assert r.state.tenant.waarde == "10000087"
    assert "VR-019" not in {b.regel for b in r.bevindingen}


def _ontkoppel(factory: Fabriek, actor: Actor, code: str, vm_id: int, *, bevestigd: bool) -> None:
    unlink_object(
        factory,
        actor,
        VM_SOORT,
        code,
        vm_id,
        versie_teller=teller(factory, code),
        verwijderen_bevestigd=bevestigd,
    )


def test_fr042_laatste_ontkoppeling_verwijdert_alleen_na_bevestiging(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    vm_id = vm(seeded, invoerder, "tstada", "MS-APPP-A01")
    with pytest.raises(ConfirmationError):
        _ontkoppel(seeded, invoerder, "tstada", vm_id, bevestigd=False)
    assert vm_namen(seeded) == {"MS-APPP-A01"}
    _ontkoppel(seeded, invoerder, "tstada", vm_id, bevestigd=True)
    assert vm_namen(seeded) == set()


def test_nfr021_wijziging_van_gedeelde_vm_geeft_conflict_bij_het_andere_product(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA, DEL)
    vm_id = vm(seeded, invoerder, "tstada", "MS-DBSP-A01")
    deel_vm(seeded, invoerder, "tstdel", vm_id)
    oud = teller(seeded, "tstdel")
    formulier = vm_form(seeded, invoerder, "tstdel", None, vm_id)
    _wijzig(seeded, invoerder, vm_id, ad_domain="X")
    with pytest.raises(ConflictError):
        update_vm(seeded, invoerder, "tstdel", vm_id, formulier.invoer, versie_teller=oud)


def test_opslaan_zonder_wijziging_verandert_niets(seeded: Fabriek, invoerder: Actor) -> None:
    maak(seeded, invoerder, ADA)
    vm_id = vm(seeded, invoerder, "tstada", "MS-APPP-A01")
    voor, regels = teller(seeded, "tstada"), len(audit(seeded, "vm"))
    _wijzig(seeded, invoerder, vm_id)
    assert (teller(seeded, "tstada"), len(audit(seeded, "vm"))) == (voor, regels)


def test_fr133_lezer_mag_vms_niet_wijzigen(seeded: Fabriek, invoerder: Actor, lezer: Actor) -> None:
    maak(seeded, invoerder, ADA)
    vm_id = vm(seeded, invoerder, "tstada", "MS-APPP-A01")
    stand = teller(seeded, "tstada")
    with pytest.raises(NotAuthorizedError):
        add_vm(seeded, lezer, "tstada", VmInvoer("MS-APPP-A02"), versie_teller=stand)
    with pytest.raises(NotAuthorizedError):
        update_vm(seeded, lezer, "tstada", vm_id, VmInvoer("MS-APPP-A02"), versie_teller=stand)
    with pytest.raises(NotAuthorizedError):
        link_object(seeded, lezer, VM_SOORT, "tstada", vm_id, versie_teller=stand)
    with pytest.raises(NotAuthorizedError):
        _ontkoppel(seeded, lezer, "tstada", vm_id, bevestigd=True)


def test_vm_van_ander_product_is_niet_te_wijzigen(seeded: Fabriek, invoerder: Actor) -> None:
    maak(seeded, invoerder, ADA, DEL)
    vm_id = vm(seeded, invoerder, "tstada", "MS-APPP-A01")
    with pytest.raises(NotFoundError):
        vm_form(seeded, invoerder, "tstdel", None, vm_id)
    with pytest.raises(NotFoundError):
        link_object(seeded, invoerder, VM_SOORT, "tstdel", 999, versie_teller=1)


def test_fr063_verplichte_velden_worden_allemaal_tegelijk_gemeld(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    alles = {"os", "tier", "volgnummer", "beheer", "os_versie"}
    leeg = vm_form(seeded, invoerder, "tstada", VmInvoer())
    assert {b.veld for b in leeg.ontbreekt} == alles
    with pytest.raises(ValidationFailedError) as exc:
        add_vm(seeded, invoerder, "tstada", VmInvoer(), versie_teller=1)
    assert {b.veld for b in exc.value.bevindingen} == alles
    vol = vm_form(seeded, invoerder, "tstada", _nieuw("01"))
    assert vol.ontbreekt == ()


@pytest.mark.parametrize(
    ("tier", "naam"),
    [
        ("FE", "MS-WEBP-A01"),
        ("BE", "MS-APPP-A01"),
        ("DB", "MS-DBSP-A01"),
        ("REPORTING", "MS-DBEP-A01"),
        ("BATCH", "MS-BATP-A01"),
    ],
)
def test_dr006_gekozen_tier_bepaalt_de_rol_in_de_naam(
    seeded: Fabriek, invoerder: Actor, tier: str, naam: str
) -> None:
    maak(seeded, invoerder, ADA)
    formulier = vm_form(seeded, invoerder, "tstada", _nieuw("01", tier))
    assert (formulier.naam, formulier.bevindingen) == (naam, ())
    assert "alias" not in formulier.keuzelijsten  # rol is geen invoer (besluit 1.16)
    # De Tier volgt ook uit de opgeslagen naam en is dus geen overschrijving.
    add_vm(seeded, invoerder, "tstada", _nieuw("01", tier), versie_teller=1)
    opgeslagen = rij(seeded, "tstada", "P", naam).state
    assert (opgeslagen.tier.waarde, opgeslagen.tier.status) == (tier, AUTO)


def test_dr006_tier_zonder_rol_in_de_referentiedata_geeft_een_melding(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    with transaction(seeded) as session:
        session.add(Tier(code="CACHE", label="Cache", volgorde=9, actief=True))
    opbouw = vm_form(seeded, invoerder, "tstada", _nieuw("01", "CACHE")).opbouw
    assert opbouw.melding == "Tier Cache heeft geen rol in de referentiedata"


def test_vr005_tier_die_niet_bij_de_getypte_naam_hoort_wordt_geweigerd(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    invoer = _nieuw(None, "FE", server_naam="MS-APPP-A01")
    formulier = vm_form(seeded, invoerder, "tstada", invoer)
    assert [(b.regel, b.niveau) for b in formulier.bevindingen] == [("VR-005", Niveau.FOUT)]
    with pytest.raises(ValidationFailedError, match="Tier FE past niet bij rol APP"):
        add_vm(seeded, invoerder, "tstada", invoer, versie_teller=1)


def test_dr006_getypte_naam_bepaalt_de_tier(seeded: Fabriek, invoerder: Actor) -> None:
    maak(seeded, invoerder, ADA)
    invoer = _nieuw(None, server_naam="MS-WEBP-A05", gewijzigd="server_naam")
    formulier = vm_form(seeded, invoerder, "tstada", invoer)
    assert formulier.state.tier.waarde == "FE"  # de Tier stond op BE
    onbekend = _nieuw(None, None, server_naam="MS-XYZP-A05", gewijzigd="server_naam")
    formulier = vm_form(seeded, invoerder, "tstada", onbekend)
    assert formulier.state.tier.waarde is None
    assert {b.veld for b in formulier.ontbreekt} == {"tier"}


def test_vr005_opgeslagen_vm_met_andere_tier_blijft_te_wijzigen(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    vm_id = vm(seeded, invoerder, "tstada", "MS-APPP-A01")
    with transaction(seeded) as session:
        fe = select(Tier.id).where(Tier.code == "FE").scalar_subquery()
        session.execute(update(Vm).values(tier_id=fe))
    _wijzig(seeded, invoerder, vm_id, {"vlan": "v12"})
    r = rij(seeded, "tstada", "P", "MS-APPP-A01")
    assert (r.state.vlan, r.state.tier.waarde) == ("v12", "FE")
    assert ("VR-005", Niveau.WAARSCHUWING) in {(b.regel, b.niveau) for b in r.bevindingen}


def test_fr044_dfw_tag_en_ip_blijven_leeg(seeded: Fabriek, invoerder: Actor) -> None:
    maak(seeded, invoerder, ADA)
    vm_id = vm(seeded, invoerder, "tstada", "MS-APPP-A01")
    with seeded() as session:
        rij_db = session.get_one(Vm, vm_id)
        assert (rij_db.dfw_tag, rij_db.ip) == (None, None)


def test_dr003_tenant_ot_overschrijven_en_terugzetten_werkt_door_in_vms(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    vm(seeded, invoerder, "tstada", "MS-APPT-A01")
    update_product(
        seeded,
        invoerder,
        "tstada",
        replace(ADA, tenant_ot="10000141"),
        versie_teller=teller(seeded, "tstada"),
        bevestigd=True,
    )
    assert get_product(seeded, "tstada").state.tenant_ot.status is HAND
    assert rij(seeded, "tstada", "T", "MS-APPT-A01").state.tenant.waarde == "10000141"
    voorbeeld = tenant_revert_preview(seeded, invoerder, "tstada", "tenant_ot")
    assert voorbeeld.afgeleid == "10000067 O/T"
    revert_tenant(seeded, invoerder, "tstada", "tenant_ot", versie_teller=voorbeeld.versie_teller)
    assert get_product(seeded, "tstada").state.tenant_ot.status is AUTO
    assert rij(seeded, "tstada", "T", "MS-APPT-A01").state.tenant.waarde == "10000067"
    with pytest.raises(ServiceError, match="al automatisch"):
        tenant_revert_preview(seeded, invoerder, "tstada", "tenant_ot")
    with pytest.raises(NotFoundError):
        tenant_revert_preview(seeded, invoerder, "tstada", "kavel")


def test_dr003_onbekende_tenant_ot_wordt_geweigerd(seeded: Fabriek, invoerder: Actor) -> None:
    with pytest.raises(ValidationFailedError, match="Tenant_OT 1 bestaat niet"):
        maak(seeded, invoerder, replace(ADA, tenant_ot="1"))


def test_fr063_tenant_is_verplicht_als_het_product_er_geen_heeft(
    seeded: Fabriek, invoerder: Actor
) -> None:
    maak(seeded, invoerder, replace(ADA, tenant_ap="GEEN"))
    with pytest.raises(ValidationFailedError) as geweigerd:
        vm(seeded, invoerder, "tstada", "MS-WEBP-A01")
    assert [b.melding for b in geweigerd.value.bevindingen] == ["Tenant is verplicht."]
    assert vm_namen(seeded) == set()
    vm(seeded, invoerder, "tstada", "MS-WEBP-A01", keuzes={"tenant": "10000083"})
    assert rij(seeded, "tstada", "P", "MS-WEBP-A01").state.tenant.waarde == "10000083"
