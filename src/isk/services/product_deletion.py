"""Product verwijderen (FR-100, FR-101, FR-104, FR-105; S-12).

Verwijderd worden het product met ISK, ISK-versies (met PDF's), regelset en veldstatussen, en de
VM's en File Shares die geen ander product gebruikt (FR-102), en de databases, clusters en
loadbalancers. De overige objecten volgen in stap 1.6.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import AuditActie, Rol
from isk.domain.derivation.tenant import normalize_product_code
from isk.persistence.models import IskVersie, Product, ProductRegelversie
from isk.persistence.repositories import product as product_repo
from isk.persistence.repositories.infrastructure import (
    delete_infrastructure,
    object_ids,
)
from isk.persistence.repositories.sharing import SOORTEN, VM, Soort, linked_objects
from isk.persistence.repositories.veldstatus import count_fields, delete_fields
from isk.services.aggregate import change_transaction, find_product
from isk.services.audit import AuditDoel, AuditWriter
from isk.services.context import Actor, require_role
from isk.services.errors import ConfirmationError, ConflictError
from isk.services.sharing import ReleasePlan, release_object, release_plans
from isk.services.vm_aggregate import VmContext

ENTITEIT = "product"
INFRA_LABELS = {
    "database": "Databases",
    "availability_group": "Availability Groups",
    "innodb_cluster": "InnoDB Clusters",
    "loadbalancer": "Loadbalancers",
}
"""FR-101: databases, clusters en loadbalancers in het overzicht."""


@dataclass(frozen=True)
class VersieRegel:
    """Een ISK-versie die verdwijnt."""

    versienummer: str
    status: str


@dataclass(frozen=True)
class DeletionOverview:
    """FR-101: wat er bij het verwijderen verdwijnt.

    Attributes:
        product_code: Product_code.
        productnaam: Productnaam.
        versie_teller: Stand van het product bij het tonen van het overzicht.
        aantallen: Aantal per soort gegeven, in weergavevolgorde.
        versies: De ISK-versies die verdwijnen.
        verdwijnt: Per soort de namen van de VM's en File Shares die verdwijnen (FR-102).
        blijft: Per soort de objecten die een ander product nog gebruikt (FR-101, FR-103).
        verwijzingen: Databases van andere producten die hun Database_server verliezen.
    """

    product_code: str
    productnaam: str
    versie_teller: int
    aantallen: dict[str, int]
    versies: tuple[VersieRegel, ...]
    verdwijnt: Mapping[str, tuple[str, ...]]
    blijft: Mapping[str, tuple[ReleasePlan, ...]]
    verwijzingen: tuple[str, ...]


def _overview(session: Session, product: Product) -> DeletionOverview:
    plannen = {
        soort: release_plans(session, soort, product, linked_objects(session, soort, product.id))
        for soort in SOORTEN
    }
    verdwijnt = {soort: [p for p in lijst if p.verdwijnt] for soort, lijst in plannen.items()}
    isk = product_repo.get_isk(session, product.id)
    versies = session.scalars(
        select(IskVersie).filter_by(isk_id=isk.id).order_by(IskVersie.gepubliceerd_op)
    ).all()
    regelset = session.scalar(
        select(func.count()).select_from(ProductRegelversie).filter_by(product_id=product.id)
    )
    infra = object_ids(session, product.id)
    return DeletionOverview(
        product_code=product.product_code,
        productnaam=product.productnaam,
        versie_teller=product.versie_teller,
        aantallen={
            **{soort.meervoud: len(lijst) for soort, lijst in verdwijnt.items()},
            **{label: len(infra[soort]) for soort, label in INFRA_LABELS.items()},
            "ISK": 1,
            "ISK-versies (met PDF)": len(versies),
            "Regels in de regelset": regelset or 0,
            "Veldstatussen": count_fields(session, ENTITEIT, product.id)
            + sum(count_fields(session, VM.entiteit, p.id) for p in verdwijnt[VM])
            + sum(count_fields(session, s, i) for s, ids in infra.items() for i in ids),
        },
        versies=tuple(VersieRegel(v.versienummer, v.status) for v in versies),
        verdwijnt={s.meervoud: tuple(p.naam for p in lijst) for s, lijst in verdwijnt.items()},
        blijft={
            s.meervoud: tuple(p for p in lijst if not p.verdwijnt) for s, lijst in plannen.items()
        },
        verwijzingen=tuple(v for p in verdwijnt[VM] for v in p.verwijzingen),
    )


def _release(session: Session, audit: AuditWriter, soort: Soort, product: Product) -> None:
    context = VmContext.load(session)
    for obj in linked_objects(session, soort, product.id):
        release_object(context, audit, soort, product, obj, product_verdwijnt=True)


def _summary(overzicht: DeletionOverview) -> str:
    """FR-105: de aantallen, en wat bij een ander product blijft bestaan."""
    delen = [f"{k}: {v}" for k, v in overzicht.aantallen.items()]
    for soort, lijst in overzicht.blijft.items():
        if lijst:
            namen = ", ".join(f"{p.naam} ({', '.join(p.overige_producten)})" for p in lijst)
            delen.append(f"{soort} die blijven: {namen}")
    return "; ".join(delen)


def deletion_overview(
    factory: sessionmaker[Session], actor: Actor, product_code: str
) -> DeletionOverview:
    """FR-101: het overzicht vóór het verwijderen (alleen Beheerder, A-19).

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker.
        product_code: Het product.

    Returns:
        Het overzicht.

    Raises:
        NotAuthorizedError: als de gebruiker geen Beheerder is.
        NotFoundError: als het product niet bestaat.
    """
    require_role(actor, Rol.BEHEERDER)
    with factory() as session:
        return _overview(session, find_product(session, product_code))


def delete_product(
    factory: sessionmaker[Session],
    actor: Actor,
    product_code: str,
    *,
    bevestiging: str,
    versie_teller: int,
) -> DeletionOverview:
    """FR-100, FR-105: verwijder een product in één transactie, met één auditregel.

    Args:
        factory: Sessiefabriek.
        actor: De gebruiker (Beheerder).
        product_code: Het product.
        bevestiging: De door de gebruiker getypte Product_code (FR-101).
        versie_teller: De stand van het product bij het tonen van het overzicht.

    Returns:
        Het overzicht van wat is verwijderd.

    Raises:
        NotAuthorizedError: als de gebruiker geen Beheerder is.
        NotFoundError: als het product niet bestaat.
        ConflictError: als het product sinds het overzicht is gewijzigd.
        ConfirmationError: als de bevestiging niet overeenkomt met de Product_code.
    """
    require_role(actor, Rol.BEHEERDER)
    with change_transaction(factory) as session:
        product = find_product(session, product_code)
        if normalize_product_code(bevestiging) != product.product_code:
            raise ConfirmationError(
                "De ingevoerde Product_code komt niet overeen; er is niets verwijderd."
            )
        if product.versie_teller != versie_teller:
            raise ConflictError
        overzicht = _overview(session, product)
        audit = AuditWriter(session, actor)
        delete_infrastructure(session, product.id)
        for soort in SOORTEN:
            _release(session, audit, soort, product)
        delete_fields(session, ENTITEIT, product.id)
        # §6.5 / FR-002: ISK, ISK-versies, PDF's en regelset gaan via de cascade van het product.
        session.execute(delete(Product).where(Product.id == product.id))
        doel = AuditDoel(
            ENTITEIT,
            product.id,
            f"{overzicht.product_code} — {overzicht.productnaam}",
            product.id,
            overzicht.product_code,
        )
        audit.record(AuditActie.VERWIJDEREN, doel, oude_waarde=_summary(overzicht))
        return overzicht
