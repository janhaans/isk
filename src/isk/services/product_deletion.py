"""Product verwijderen (FR-100, FR-101, FR-104, FR-105; S-12).

Stap 1.3 verwijdert het product met ISK, ISK-versies (met PDF's), regelset en veldstatussen.
VM's, File Shares en de overige objecten volgen in de stappen 1.4 t/m 1.6.
"""

from dataclasses import dataclass

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import AuditActie, Rol
from isk.domain.derivation.tenant import normalize_product_code
from isk.persistence.db import transaction
from isk.persistence.models import IskVersie, Product, ProductRegelversie
from isk.persistence.repositories import product as product_repo
from isk.persistence.repositories.veldstatus import count_fields, delete_fields
from isk.services.audit import AuditDoel, AuditWriter
from isk.services.context import Actor, require_role
from isk.services.errors import ConfirmationError, ConflictError, NotFoundError

ENTITEIT = "product"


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
    """

    product_code: str
    productnaam: str
    versie_teller: int
    aantallen: dict[str, int]
    versies: tuple[VersieRegel, ...]


def _product(session: Session, product_code: str) -> Product:
    product = product_repo.get_by_code(session, normalize_product_code(product_code))
    if product is None:
        raise NotFoundError(f"Product {product_code} bestaat niet.")
    return product


def _overview(session: Session, product: Product) -> DeletionOverview:
    isk = product_repo.get_isk(session, product.id)
    versies = session.scalars(
        select(IskVersie).filter_by(isk_id=isk.id).order_by(IskVersie.gepubliceerd_op)
    ).all()
    regelset = session.scalar(
        select(func.count()).select_from(ProductRegelversie).filter_by(product_id=product.id)
    )
    return DeletionOverview(
        product_code=product.product_code,
        productnaam=product.productnaam,
        versie_teller=product.versie_teller,
        aantallen={
            "ISK": 1,
            "ISK-versies (met PDF)": len(versies),
            "Regels in de regelset": regelset or 0,
            "Veldstatussen": count_fields(session, ENTITEIT, product.id),
        },
        versies=tuple(VersieRegel(v.versienummer, v.status) for v in versies),
    )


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
        return _overview(session, _product(session, product_code))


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
    with transaction(factory) as session:
        product = _product(session, product_code)
        if normalize_product_code(bevestiging) != product.product_code:
            raise ConfirmationError(
                "De ingevoerde Product_code komt niet overeen; er is niets verwijderd."
            )
        if product.versie_teller != versie_teller:
            raise ConflictError
        overzicht = _overview(session, product)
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
        samenvatting = "; ".join(f"{k}: {v}" for k, v in overzicht.aantallen.items())
        AuditWriter(session, actor).record(AuditActie.VERWIJDEREN, doel, oude_waarde=samenvatting)
        return overzicht
