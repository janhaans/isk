"""Producten opslaan en zoeken (FR-002, NFR-021)."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from isk.persistence.models import Isk, Product
from isk.persistence.repositories.regelset import record_regelset

EERSTE_VERSIE_TELLER = 1
"""Startwaarde van `versie_teller` (optimistic locking, NFR-021)."""


@dataclass(frozen=True)
class NewProduct:
    """De gegevens waarmee een product wordt aangemaakt (§6.3.1).

    De servicelaag levert ook de afgeleide waarde van Tenant_OT, zodat het product in één keer
    wordt ingevoegd en `versie_teller` op 1 begint.
    """

    productnaam: str
    product_code: str
    kavel_id: int
    tenant_ap_id: int | None = None
    tenant_ot_id: int | None = None
    kubernetes_cluster_ota_id: int | None = None
    kubernetes_cluster_p_id: int | None = None


def create_product(session: Session, nieuw: NewProduct, gebruiker_id: int) -> Product:
    """FR-002: maak een product aan, met ISK en regelset in dezelfde transactie.

    De ISK ontstaat via een databasetrigger bij het invoegen van het product, zodat een product
    zonder ISK niet kan bestaan; de regelset bevat de actuele versie van elke NC en KT (FR-085).

    Args:
        session: Open sessie binnen een transactie.
        nieuw: De gegevens van het product.
        gebruiker_id: De gebruiker die het product aanmaakt.

    Returns:
        Het opgeslagen product.
    """
    product = Product(
        productnaam=nieuw.productnaam,
        product_code=nieuw.product_code,
        kavel_id=nieuw.kavel_id,
        tenant_ap_id=nieuw.tenant_ap_id,
        tenant_ot_id=nieuw.tenant_ot_id,
        kubernetes_cluster_ota_id=nieuw.kubernetes_cluster_ota_id,
        kubernetes_cluster_p_id=nieuw.kubernetes_cluster_p_id,
        versie_teller=EERSTE_VERSIE_TELLER,
        aangemaakt_door=gebruiker_id,
        gewijzigd_door=gebruiker_id,
    )
    session.add(product)
    session.flush()
    record_regelset(session, product.id)
    return product


def get_by_code(session: Session, product_code: str) -> Product | None:
    """Zoek een product op Product_code.

    Args:
        session: Open sessie.
        product_code: De Product_code (al genormaliseerd, DR-001).

    Returns:
        Het product, of None.
    """
    return session.scalars(select(Product).filter_by(product_code=product_code)).one_or_none()


def get_isk(session: Session, product_id: int) -> Isk:
    """Geef de ISK van een product (er is er altijd precies één, FR-002).

    Args:
        session: Open sessie.
        product_id: Het product.

    Returns:
        De ISK.
    """
    return session.scalars(select(Isk).filter_by(product_id=product_id)).one()
