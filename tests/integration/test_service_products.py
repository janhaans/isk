"""Productservice: aanmaken, wijzigen en raadplegen (FR-001 t/m FR-011, FR-133, FR-134)."""

from dataclasses import replace

import pytest
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import Niveau, VeldStatusCode
from isk.domain.derivation.tenant import GEEN
from isk.persistence.db import transaction
from isk.persistence.models import AuditLog, Isk, Product, ProductRegelversie, Veldstatus
from isk.services.context import Actor
from isk.services.errors import (
    ConflictError,
    NotAuthorizedError,
    NotFoundError,
    ValidationFailedError,
)
from isk.services.products import (
    PAGINA_GROOTTE,
    ProductInvoer,
    create_product,
    current_input,
    form_options,
    get_product,
    list_products,
    revert_tenant,
    update_product,
)

ADA = ProductInvoer("Actieve Donor Administratie", " ADA ", "ALGEMEEN", "10000083")


def _regels(bevindingen: object) -> set[tuple[str, Niveau]]:
    return {(b.regel, b.niveau) for b in bevindingen}  # type: ignore[attr-defined]


def _zonder_tenant(factory: sessionmaker[Session], code: str) -> None:
    """Een product van vóór besluit 1.15 kan nog zonder Tenant_AP zijn opgeslagen."""
    with transaction(factory) as session:
        product = session.scalars(select(Product).filter_by(product_code=code)).one()
        product.tenant_ap_id = None
        session.execute(
            delete(Veldstatus).where(
                Veldstatus.entiteit_type == "product", Veldstatus.entiteit_id == product.id
            )
        )


def _fouten(exc: pytest.ExceptionInfo[ValidationFailedError]) -> set[str]:
    return {b.regel for b in exc.value.bevindingen}


def test_fr001_fr002_product_aanmaken_met_isk_en_regelset(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    code = create_product(seeded, invoerder, ADA)
    assert code == "ada"
    view = get_product(seeded, "ada")
    assert view.state.productnaam == "Actieve Donor Administratie"
    assert view.kavel == "Algemeen"
    assert view.tenant_ap == "10000083 VGA"
    assert view.versie == ""
    with seeded() as session:
        assert session.scalar(select(func.count()).select_from(Isk)) == 1
        assert session.scalar(select(func.count()).select_from(ProductRegelversie)) == 13


def test_fr006_dr003_tenant_ot_wordt_afgeleid(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    state = get_product(seeded, "ada").state
    assert state.tenant_ot.waarde == "10000067"
    assert state.tenant_ot.status is VeldStatusCode.AUTOMATISCH


def test_dr002_kavel_met_een_tenant_kiest_die_automatisch(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ProductInvoer("Olav", "olav", "OLAV"))
    state = get_product(seeded, "olav").state
    assert state.tenant_ap.waarde == "10000141"
    assert state.tenant_ap.status is VeldStatusCode.AUTOMATISCH
    assert state.tenant_ot.waarde == "10000141"


@pytest.mark.parametrize(
    ("kavel", "ap", "ot", "verwacht"),
    [
        (None, None, None, (None, None)),
        ("ALGEMEEN", None, None, ("10000083 VGA", "10000067 O/T")),
        ("OLAV", None, None, ("10000141 OLAV", "10000141 OLAV")),
        ("ADR", None, None, (None, None)),
        ("ADR", "10000087", None, (None, "10000067 O/T")),
        ("ALGEMEEN", GEEN, None, ("10000083 VGA", "geen")),
        ("ALGEMEEN", None, GEEN, ("10000083 VGA", "10000067 O/T")),
    ],
)
def test_fr005_fr022_formulier_toont_de_automatische_tenants(
    seeded: sessionmaker[Session],
    kavel: str | None,
    ap: str | None,
    ot: str | None,
    verwacht: tuple[str | None, str | None],
) -> None:
    opties = form_options(seeded, ProductInvoer("", "", kavel, ap, tenant_ot=ot))
    labels = [k.label if k else None for k in opties.automatisch.values()]
    assert tuple(labels) == verwacht
    leeg = {b.veld for b in opties.ontbreekt}
    assert ("tenant_ap" in leeg) is (verwacht[0] is None and ap is None)
    assert opties.tenants[0].code == opties.tenants_ot[0].code == GEEN


def test_fr005_fr063_product_zonder_tenant_is_compleet(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    invoer = ProductInvoer("K8s", "k8s", "ALGEMEEN", GEEN, "MCP_OTA", "MCP_PROD")
    create_product(seeded, invoerder, invoer)
    view = get_product(seeded, "k8s")
    assert (view.tenant_ap, view.tenant_ot) == ("geen", "geen")
    assert (view.state.tenant_ap.waarde, view.state.tenant_ot.waarde) == (None, None)
    assert view.bevindingen == ()
    assert list_products(seeded).rijen[0].tenant_ap == "geen"
    assert current_input(view.state) == invoer
    revert_tenant(seeded, invoerder, "k8s", "tenant_ap", versie_teller=1)
    view = get_product(seeded, "k8s")
    assert (view.tenant_ap, view.tenant_ot) == ("10000083 VGA", "10000067 O/T")


def test_dr003_alleen_tenant_ot_op_geen(seeded: sessionmaker[Session], invoerder: Actor) -> None:
    create_product(seeded, invoerder, ProductInvoer("X", "x1", "ALGEMEEN", tenant_ot=GEEN))
    view = get_product(seeded, "x1")
    assert (view.tenant_ap, view.tenant_ot) == ("10000083 VGA", "geen")


def test_dr002_automatische_tenant_volgt_een_kavelwissel(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ProductInvoer("Olav", "ada", "OLAV"))
    invoer = ProductInvoer("Olav", "ada", "ALGEMEEN")
    impact = _wijzig(seeded, invoerder, invoer, bevestigd=False).impact  # type: ignore[attr-defined]
    assert [(r.veld, r.nieuw) for r in impact.afgeleid_wijzigt] == [
        ("Tenant_AP", "10000083 VGA"),
        ("Tenant_OT", "10000067 O/T"),
    ]
    _wijzig(seeded, invoerder, invoer, bevestigd=True)
    assert get_product(seeded, "ada").tenant_ap == "10000083 VGA"


def test_dr002_fr063_kavel_met_meerdere_tenants_vraagt_om_een_keuze(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    invoer = ProductInvoer("Donor", "adr", "ADR", "10000087")
    with pytest.raises(ValidationFailedError, match="Tenant_AP is verplicht") as exc:
        create_product(seeded, invoerder, replace(invoer, tenant_ap=None))
    assert [b.veld for b in exc.value.bevindingen] == ["tenant_ap"]
    create_product(seeded, invoerder, invoer)
    _zonder_tenant(seeded, "adr")
    view = get_product(seeded, "adr")
    assert view.state.tenant_ap.waarde is None
    assert ("VR-016", Niveau.ONVOLLEDIG) in _regels(view.bevindingen)


@pytest.mark.parametrize(
    "code",
    ["", "a/b", "nieuw", "x" * 16],
)
def test_fr003_vr001_onbruikbare_product_code_wordt_geweigerd(
    seeded: sessionmaker[Session], invoerder: Actor, code: str
) -> None:
    with pytest.raises(ValidationFailedError) as exc:
        create_product(seeded, invoerder, ProductInvoer("X", code, "ALGEMEEN"))
    assert "VR-001" in _fouten(exc)


def test_ar10_afwijkende_productgegevens_worden_opgeslagen_met_waarschuwingen(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    invoer = ProductInvoer("X", "1-ada", "OT", "10000141", kubernetes_cluster_ota="MCP_PROD")
    create_product(seeded, invoerder, invoer)
    view = get_product(seeded, "1-ada")
    assert view.state.tenant_ap.waarde == "10000141"
    assert _regels(view.bevindingen) >= {
        (regel, Niveau.WAARSCHUWING) for regel in ("VR-001", "VR-002", "VR-003", "FR-007")
    }
    assert {b.niveau for b in view.bevindingen} == {Niveau.WAARSCHUWING}


def test_fr003_vr001_dubbele_product_code_wordt_geweigerd(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    with pytest.raises(ValidationFailedError, match="al in gebruik"):
        create_product(seeded, invoerder, ProductInvoer("Ander", "ADA", "ZORRO"))


@pytest.mark.parametrize("kavel", ["BESTAAT_NIET", None])
def test_fr004_vr002_kavel_is_verplicht_en_bestaat(
    seeded: sessionmaker[Session], invoerder: Actor, kavel: str | None
) -> None:
    with pytest.raises(ValidationFailedError) as exc:
        create_product(seeded, invoerder, ProductInvoer("X", "xyz", kavel))
    assert "VR-002" in _fouten(exc)


def test_fr001_productnaam_is_verplicht(seeded: sessionmaker[Session], invoerder: Actor) -> None:
    with pytest.raises(ValidationFailedError, match="Productnaam is verplicht"):
        create_product(seeded, invoerder, ProductInvoer("  ", "xyz", "ALGEMEEN"))


def test_fr005_vr003_onbekende_tenant_wordt_geweigerd(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    with pytest.raises(ValidationFailedError) as exc:
        create_product(seeded, invoerder, ProductInvoer("X", "xyz", "ALGEMEEN", "1"))
    assert "VR-003" in _fouten(exc)


def test_fr005_keuzelijst_toont_eerst_de_tenants_van_de_kavel(
    seeded: sessionmaker[Session],
) -> None:
    opties = form_options(seeded, ProductInvoer("", "", "ADR"))
    assert [t.code for t in opties.tenants][:3] == [GEEN, "10000083", "10000087"]
    assert len(opties.tenants) == 10
    assert all("(hoort niet bij deze kavel)" in t.label for t in opties.tenants[3:])
    assert (opties.kavels[-1].code, opties.kavels[-1].label) == ("OT", "O&T (geen productkavel)")


def test_fr007_clusterlijsten_per_omgeving(seeded: sessionmaker[Session]) -> None:
    opties = form_options(seeded, ProductInvoer("", "", None))
    assert [t.code for t in opties.tenants] == [GEEN]
    assert [c.code for c in opties.kubernetes_clusters_ota] == ["MCP_OTA", "MCP_PROD"]
    assert [c.code for c in opties.kubernetes_clusters_p] == ["MCP_PROD", "MCP_OTA"]
    assert opties.kubernetes_clusters_p[1].label.endswith("(bedient niet P)")


def test_fr007_onbekend_cluster_wordt_geweigerd(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    invoer = ProductInvoer("X", "xyz", "ALGEMEEN", "10000083", kubernetes_cluster_ota="ONZIN")
    with pytest.raises(ValidationFailedError) as exc:
        create_product(seeded, invoerder, invoer)
    assert "FR-007" in _fouten(exc)


def test_fr133_lezer_mag_geen_product_aanmaken(seeded: sessionmaker[Session], lezer: Actor) -> None:
    with pytest.raises(NotAuthorizedError):
        create_product(seeded, lezer, ADA)


def _wijzig(
    seeded: sessionmaker[Session], actor: Actor, invoer: ProductInvoer, *, bevestigd: bool
) -> object:
    teller = get_product(seeded, "ada").product.versie_teller
    return update_product(seeded, actor, "ada", invoer, versie_teller=teller, bevestigd=bevestigd)


def test_fr008_kavelwissel_toont_eerst_impactoverzicht(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    invoer = ProductInvoer(ADA.productnaam, "ada", "OLAV", "10000083")
    uitkomst = _wijzig(seeded, invoerder, invoer, bevestigd=False)
    assert not uitkomst.opgeslagen  # type: ignore[attr-defined]
    impact = uitkomst.impact  # type: ignore[attr-defined]
    assert ("VR-003", Niveau.WAARSCHUWING) in _regels(impact.nieuwe_bevindingen)
    assert get_product(seeded, "ada").state.kavel == "ALGEMEEN"


def test_fr009_kavelwissel_houdt_tenant_en_geeft_waarschuwing(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    invoer = ProductInvoer(ADA.productnaam, "ada", "OLAV", "10000083")
    assert _wijzig(seeded, invoerder, invoer, bevestigd=True).opgeslagen  # type: ignore[attr-defined]
    view = get_product(seeded, "ada")
    assert view.state.kavel == "OLAV"
    assert view.state.tenant_ap.waarde == "10000083"
    assert ("VR-003", Niveau.WAARSCHUWING) in _regels(view.bevindingen)


def test_fr008_tenantwijziging_herberekent_tenant_ot(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ProductInvoer("Uzi", "uzi", "UZI"))
    assert get_product(seeded, "uzi").state.tenant_ot.waarde == "10000111"
    teller = get_product(seeded, "uzi").product.versie_teller
    invoer = ProductInvoer("Uzi", "uzi", "ALGEMEEN", "10000083")
    uitkomst = update_product(
        seeded, invoerder, "uzi", invoer, versie_teller=teller, bevestigd=False
    )
    assert [(r.veld, r.nieuw) for r in uitkomst.impact.afgeleid_wijzigt] == [  # type: ignore[union-attr]
        ("Tenant_OT", "10000067 O/T")
    ]


def test_fr008_overschreven_tenant_blijft_en_verschijnt_in_impact(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ProductInvoer("Donor", "ada", "ADR", "10000087"))
    assert get_product(seeded, "ada").state.tenant_ap.status is VeldStatusCode.OVERSCHREVEN
    invoer = ProductInvoer("Donor", "ada", "VIR", "10000087")
    uitkomst = _wijzig(seeded, invoerder, invoer, bevestigd=False)
    blijft = uitkomst.impact.overschreven_blijft  # type: ignore[attr-defined]
    assert [r.veld for r in blijft] == ["Tenant_AP"]
    assert "10000088 VIR" in blijft[0].nieuw


def test_fr008_alleen_naam_wijzigen_vraagt_geen_bevestiging(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    invoer = ProductInvoer("Nieuwe naam", "ada", "ALGEMEEN", "10000083")
    assert _wijzig(seeded, invoerder, invoer, bevestigd=False).opgeslagen  # type: ignore[attr-defined]
    assert get_product(seeded, "ada").state.productnaam == "Nieuwe naam"


def test_a36_product_code_wijzigen_na_bevestiging(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    invoer = ProductInvoer(ADA.productnaam, "ADA2", "ALGEMEEN", "10000083")
    uitkomst = _wijzig(seeded, invoerder, invoer, bevestigd=True)
    assert uitkomst.product_code == "ada2"  # type: ignore[attr-defined]
    with pytest.raises(NotFoundError):
        get_product(seeded, "ada")


def test_fr011_nfr021_verouderde_versie_teller_geeft_conflict(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    teller = get_product(seeded, "ada").product.versie_teller
    invoer = ProductInvoer("Naam 2", "ada", "ALGEMEEN", "10000083")
    update_product(seeded, invoerder, "ada", invoer, versie_teller=teller, bevestigd=True)
    assert get_product(seeded, "ada").product.versie_teller == teller + 1
    with pytest.raises(ConflictError):
        update_product(seeded, invoerder, "ada", invoer, versie_teller=teller, bevestigd=True)


def test_fr011_aangemaakt_en_gewijzigd_door_worden_vastgelegd(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    view = get_product(seeded, "ada")
    assert view.aangemaakt_door == invoerder.weergavenaam
    assert view.gewijzigd_door == invoerder.weergavenaam
    assert view.product.aangemaakt_op is not None


def test_fr134_fr136_aanmaken_en_afleiding_delen_een_correlatie_id(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    with seeded() as session:
        regels = session.scalars(select(AuditLog).filter_by(entiteit_type="product")).all()
    assert {(r.actie, r.veld, r.automatisch) for r in regels} == {
        ("aanmaken", None, False),
        ("wijzigen", "tenant_ot", True),
    }
    assert len({r.correlatie_id for r in regels}) == 1
    assert {r.gebruiker_id for r in regels} == {invoerder.gebruiker_id}


def test_fr134_wijziging_wordt_per_veld_vastgelegd(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    invoer = ProductInvoer("Nieuwe naam", "ada", "ALGEMEEN", "10000083")
    _wijzig(seeded, invoerder, invoer, bevestigd=True)
    with seeded() as session:
        regel = session.scalars(select(AuditLog).filter_by(veld="productnaam")).one()
    assert (regel.oude_waarde, regel.nieuwe_waarde) == (ADA.productnaam, "Nieuwe naam")
    assert regel.product_code == "ada"


def test_s01_overzicht_toont_producten_met_bevindingen_per_pagina(
    seeded: sessionmaker[Session], invoerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    create_product(seeded, invoerder, ProductInvoer("Donor", "adr", "ADR", "10000087"))
    _zonder_tenant(seeded, "adr")
    pagina = list_products(seeded)
    assert [r.product_code for r in pagina.rijen] == ["ada", "adr"]
    assert (pagina.rijen[1].blokkerend, pagina.rijen[1].kavel) == (1, "Actieve Donorregister")
    assert list_products(seeded, pagina=9).pagina == 1
    assert PAGINA_GROOTTE == 50


def test_product_dat_niet_bestaat_geeft_niet_gevonden(seeded: sessionmaker[Session]) -> None:
    with pytest.raises(NotFoundError):
        get_product(seeded, "bestaatniet")
