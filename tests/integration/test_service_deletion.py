"""Product verwijderen (FR-100, FR-101, FR-104, FR-105, A-19)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, sessionmaker

from isk.persistence.db import transaction
from isk.persistence.models import AuditLog, Base, Isk, IskVersie, IskVersiePdf, Veldstatus
from isk.services.context import Actor
from isk.services.errors import ConfirmationError, ConflictError, NotAuthorizedError
from isk.services.product_deletion import delete_product, deletion_overview
from isk.services.products import ProductInvoer, create_product, get_product, list_products

ADA = ProductInvoer("Test ADA", "tstada", "ALGEMEEN", "10000083")
ANDER = ProductInvoer("Ander product", "tstdel", "OLAV")
PRODUCTTABELLEN = {"product", "isk", "isk_versie", "isk_versie_pdf", "product_regelversie"}


def _publiceer_versie(factory: sessionmaker[Session], actor: Actor) -> None:
    """Een gepubliceerde versie met PDF, zoals stap 1.8 die maakt."""
    with transaction(factory) as session:
        isk = session.scalars(select(Isk)).first()
        assert isk is not None
        versie = IskVersie(
            isk_id=isk.id,
            versienummer="0.1",
            status="Concept",
            gepubliceerd_op=datetime(2026, 12, 21, tzinfo=UTC),
            auteur=actor.gebruiker_id,
            omschrijving="Eerste concept",
            snapshot_json="{}",
            snapshot_schema_versie=1,
            regelset_json="{}",
            bevindingen_json="[]",
        )
        session.add(versie)
        session.flush()
        session.add(
            IskVersiePdf(
                isk_versie_id=versie.id,
                inhoud=b"%PDF",
                bestandsnaam="x.pdf",
                sha256="0" * 64,
                grootte_bytes=4,
            )
        )


def _inhoud(factory: sessionmaker[Session], uitsluiten: set[str]) -> dict[str, list[tuple]]:  # type: ignore[type-arg]
    with factory() as session:
        return {
            naam: [tuple(r) for r in session.execute(select(tabel)).all()]
            for naam, tabel in Base.metadata.tables.items()
            if naam not in uitsluiten
        }


def _teller(factory: sessionmaker[Session], code: str) -> int:
    return get_product(factory, code).product.versie_teller


def test_fr101_overzicht_toont_aantallen_en_versies(
    seeded: sessionmaker[Session], invoerder: Actor, beheerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    _publiceer_versie(seeded, invoerder)
    overzicht = deletion_overview(seeded, beheerder, "tstada")
    assert overzicht.aantallen == {
        "VM's": 0,
        "File Shares": 0,
        "Databases": 0,
        "Availability Groups": 0,
        "InnoDB Clusters": 0,
        "Loadbalancers": 0,
        "ISK": 1,
        "ISK-versies (met PDF)": 1,
        "Regels in de regelset": 13,
        "Veldstatussen": 2,
    }
    assert [(v.versienummer, v.status) for v in overzicht.versies] == [("0.1", "Concept")]


def test_fr100_verwijdert_product_isk_versies_regelset_en_veldstatus(
    seeded: sessionmaker[Session], invoerder: Actor, beheerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    _publiceer_versie(seeded, invoerder)
    delete_product(
        seeded, beheerder, "tstada", bevestiging="TSTADA", versie_teller=_teller(seeded, "tstada")
    )
    with seeded() as session:
        for tabel in PRODUCTTABELLEN:
            assert session.scalar(text(f"SELECT COUNT(*) FROM {tabel}")) == 0, tabel
        assert session.scalar(select(func.count()).select_from(Veldstatus)) == 0
    assert list_products(seeded).rijen == ()


def test_fr104_verwijderen_raakt_niets_anders(
    seeded: sessionmaker[Session], invoerder: Actor, beheerder: Actor
) -> None:
    create_product(seeded, invoerder, ANDER)
    create_product(seeded, invoerder, ADA)
    uitsluiten = PRODUCTTABELLEN | {"veldstatus", "audit_log", "gebruiker"}
    voor = _inhoud(seeded, uitsluiten)
    with seeded() as session:
        audit_voor = session.scalars(select(AuditLog.id)).all()
        andere_status = session.scalars(
            select(Veldstatus.id).filter_by(entiteit_id=get_product(seeded, "tstdel").product.id)
        ).all()
    delete_product(
        seeded, beheerder, "tstada", bevestiging="tstada", versie_teller=_teller(seeded, "tstada")
    )
    assert _inhoud(seeded, uitsluiten) == voor
    with seeded() as session:
        assert session.scalars(select(AuditLog.id)).all()[: len(audit_voor)] == audit_voor
        assert session.scalars(select(Veldstatus.id)).all() == andere_status
    assert get_product(seeded, "tstdel").state.productnaam == "Ander product"


def test_fr105_verwijderen_is_een_auditregel_met_aantallen(
    seeded: sessionmaker[Session], invoerder: Actor, beheerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    delete_product(
        seeded, beheerder, "tstada", bevestiging="tstada", versie_teller=_teller(seeded, "tstada")
    )
    with seeded() as session:
        regels = session.scalars(select(AuditLog).filter_by(actie="verwijderen")).all()
        eerdere = session.scalar(
            select(func.count()).select_from(AuditLog).filter_by(product_code="tstada")
        )
    assert len(regels) == 1
    regel = regels[0]
    assert (regel.entiteit_type, regel.product_code) == ("product", "tstada")
    assert regel.entiteit_label == "tstada — Test ADA"
    assert regel.gebruiker_id == beheerder.gebruiker_id
    assert "Regels in de regelset: 13" in (regel.oude_waarde or "")
    assert (eerdere or 0) > 1  # A-21: eerdere auditregels blijven bewaard


def test_fr101_verkeerde_bevestiging_verwijdert_niets(
    seeded: sessionmaker[Session], invoerder: Actor, beheerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    with pytest.raises(ConfirmationError):
        delete_product(
            seeded, beheerder, "tstada", bevestiging="ada", versie_teller=_teller(seeded, "tstada")
        )
    assert get_product(seeded, "tstada").state.product_code == "tstada"


@pytest.mark.parametrize("rol", ["lezer", "invoerder"])
def test_a19_alleen_beheerder_mag_verwijderen(
    seeded: sessionmaker[Session], invoerder: Actor, request: pytest.FixtureRequest, rol: str
) -> None:
    create_product(seeded, invoerder, ADA)
    actor: Actor = request.getfixturevalue(rol)
    with pytest.raises(NotAuthorizedError):
        deletion_overview(seeded, actor, "tstada")
    with pytest.raises(NotAuthorizedError):
        delete_product(seeded, actor, "tstada", bevestiging="tstada", versie_teller=1)


def test_nfr021_verwijderen_na_tussentijdse_wijziging_geeft_conflict(
    seeded: sessionmaker[Session], invoerder: Actor, beheerder: Actor
) -> None:
    create_product(seeded, invoerder, ADA)
    with pytest.raises(ConflictError):
        delete_product(seeded, beheerder, "tstada", bevestiging="tstada", versie_teller=99)
