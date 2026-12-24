"""Product verwijderen met VM's en File Shares (FR-101 t/m FR-105, US-07.03)."""

import pytest
from sqlalchemy import select
from tests.integration.vm_helpers import (
    ADA,
    DEL,
    SHARE,
    UZI,
    Fabriek,
    audit,
    deel_share,
    deel_vm,
    maak,
    rij,
    share,
    teller,
    vm,
    vm_namen,
)

from isk.persistence.models import Base, FileShare, ProductVm, Veldstatus
from isk.services import product_deletion
from isk.services.context import Actor
from isk.services.file_shares import list_file_shares
from isk.services.product_deletion import delete_product, deletion_overview

VRIJ = {"audit_log", "gebruiker"}


def _verwijder(factory: Fabriek, actor: Actor, code: str) -> None:
    delete_product(factory, actor, code, bevestiging=code, versie_teller=teller(factory, code))


def _inhoud(factory: Fabriek) -> dict[str, list[object]]:
    with factory() as session:
        return {
            naam: [tuple(r) for r in session.execute(select(tabel).order_by(*tabel.primary_key))]
            for naam, tabel in Base.metadata.tables.items()
            if naam not in VRIJ
        }


@pytest.fixture
def gedeeld(seeded: Fabriek, invoerder: Actor) -> Fabriek:
    """Tstdel met een eigen VM; tstada met een eigen VM en gedeelde VM en File Share."""
    maak(seeded, invoerder, ADA, DEL)
    vm(seeded, invoerder, "tstdel", "MS-WEBP-A93")
    vm(seeded, invoerder, "tstada", "MS-WEBP-A91")
    deel_vm(seeded, invoerder, "tstdel", vm(seeded, invoerder, "tstada", "MS-DBSP-A91"))
    deel_share(seeded, invoerder, "tstdel", share(seeded, invoerder, "tstada"))
    return seeded


def test_fr101_overzicht_noemt_wat_verdwijnt_en_wat_blijft(
    gedeeld: Fabriek, beheerder: Actor
) -> None:
    overzicht = deletion_overview(gedeeld, beheerder, "tstada")
    assert overzicht.verdwijnt == {"VM's": ("MS-WEBP-A91",), "File Shares": ()}
    assert overzicht.aantallen["VM's"] == 1
    assert overzicht.aantallen["Veldstatussen"] == 2 + 7 + 7  # product, VM en loadbalancer
    for soort, naam in (("VM's", "MS-DBSP-A91"), ("File Shares", SHARE)):
        plan = overzicht.blijft[soort][0]
        assert (plan.naam, plan.overige_producten) == (naam, ("tstdel",))


def test_fr102_gedeelde_objecten_blijven_bij_het_andere_product(
    gedeeld: Fabriek, beheerder: Actor
) -> None:
    _verwijder(gedeeld, beheerder, "tstada")
    assert vm_namen(gedeeld) == {"MS-WEBP-A93", "MS-DBSP-A91"}
    assert rij(gedeeld, "tstdel", "P", "MS-DBSP-A91").producten == ("tstdel",)
    assert list_file_shares(gedeeld, "tstdel").rijen[0].producten == ("tstdel",)
    with gedeeld() as session:
        assert session.scalars(select(ProductVm.product_id).distinct()).all() == [2]
        assert (
            len(session.scalars(select(Veldstatus.id)).all()) == 2 + 3 * 7
        )  # twee VM's, een loadbalancer


def test_fr104_fr105_alleen_een_auditregel_komt_erbij(gedeeld: Fabriek, beheerder: Actor) -> None:
    voor, regels = _inhoud(gedeeld), {e: len(audit(gedeeld, e)) for e in ("vm", "product")}
    _verwijder(gedeeld, beheerder, "tstada")
    na = _inhoud(gedeeld)
    for tabel, rijen in na.items():
        assert set(rijen) <= set(voor[tabel]), tabel  # niets gewijzigd, ook gedeelde VM's niet
    assert [r for r in voor["product"] if r in na["product"]] == na["product"]
    assert len(audit(gedeeld, "vm")) == regels["vm"]
    nieuwe = audit(gedeeld, "product")[regels["product"] :]
    assert len(nieuwe) == 1
    assert "VM's: 1" in (nieuwe[0].oude_waarde or "")
    assert "VM's die blijven: MS-DBSP-A91 (tstdel)" in (nieuwe[0].oude_waarde or "")


def test_fr103_vm_volgt_de_producten_die_overblijven(
    seeded: Fabriek, invoerder: Actor, beheerder: Actor
) -> None:
    maak(seeded, invoerder, DEL, ADA, UZI)
    vm_id = vm(seeded, invoerder, "tstada", "MS-DBSP-A91")
    deel_vm(seeded, invoerder, "tstuzi", vm_id)
    deel_vm(seeded, invoerder, "tstdel", vm_id)
    _verwijder(seeded, beheerder, "tstada")
    r = rij(seeded, "tstuzi", "P", "MS-DBSP-A91")
    # tstdel en tstuzi verschillen nog van tenant: de VM blijft waar zij staat.
    assert (r.state.tenant.waarde, r.state.ad_domain.waarde) == ("10000083", "msp.mhscibg.nl")
    assert "VR-019" in {b.regel for b in r.bevindingen}
    _verwijder(seeded, beheerder, "tstdel")
    r = rij(seeded, "tstuzi", "P", "MS-DBSP-A91")
    assert (r.state.tenant.waarde, r.state.ad_domain.waarde) == ("10000111", "uzip.mhscibg.nl")
    assert "VR-019" not in {b.regel for b in r.bevindingen}
    laatste = [a for a in audit(seeded, "vm") if a.product_code == "tstuzi"]
    assert {(a.veld, a.automatisch) for a in laatste} == {("tenant", True), ("ad_domain", True)}


def test_fr100_fout_halverwege_laat_alles_staan(
    gedeeld: Fabriek, beheerder: Actor, monkeypatch: pytest.MonkeyPatch
) -> None:
    voor = _inhoud(gedeeld)

    def kapot(*_: object) -> str:
        raise RuntimeError("boem")

    monkeypatch.setattr(product_deletion, "_summary", kapot)
    with pytest.raises(RuntimeError):
        _verwijder(gedeeld, beheerder, "tstada")
    assert _inhoud(gedeeld) == voor


def test_fr102_eigen_file_share_verdwijnt_met_het_product(
    seeded: Fabriek, invoerder: Actor, beheerder: Actor
) -> None:
    maak(seeded, invoerder, ADA)
    share(seeded, invoerder, "tstada")
    _verwijder(seeded, beheerder, "tstada")
    with seeded() as session:
        assert session.scalars(select(FileShare)).all() == []
