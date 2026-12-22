"""Een product openen voor wijziging, met optimistic locking op het hele aggregaat (NFR-021)."""

from collections.abc import Iterable, Iterator
from contextlib import contextmanager

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy.orm.exc import StaleDataError

from isk.domain.derivation.tenant import normalize_product_code
from isk.persistence.db import transaction, utcnow
from isk.persistence.models import Product
from isk.persistence.repositories import product as product_repo
from isk.services.errors import ConflictError, NotFoundError


@contextmanager
def change_transaction(factory: sessionmaker[Session]) -> Iterator[Session]:
    """Eén transactie voor een wijziging; een gelijktijdige wijziging wordt een conflict.

    Args:
        factory: Sessiefabriek.

    Yields:
        De sessie.

    Raises:
        ConflictError: als een ander tussen lezen en schrijven hetzelfde wijzigde.
    """
    try:
        with transaction(factory) as session:
            yield session
    except StaleDataError:
        raise ConflictError from None
    except IntegrityError as exc:
        # De service controleert uniciteit vooraf; faalt ze toch, dan was een ander net eerder.
        if "UNIQUE constraint failed" in str(exc.orig):
            raise ConflictError from exc
        raise


def find_product(session: Session, product_code: str) -> Product:
    """Zoek een product op Product_code.

    Args:
        session: Open sessie.
        product_code: De Product_code.

    Returns:
        Het product.

    Raises:
        NotFoundError: als het product niet bestaat.
    """
    product = product_repo.get_by_code(session, normalize_product_code(product_code))
    if product is None:
        raise NotFoundError(f"Product {product_code} bestaat niet.")
    return product


def open_for_change(session: Session, product_code: str, versie_teller: int) -> Product:
    """NFR-021: open een product voor wijziging als de `versie_teller` nog klopt.

    Args:
        session: Open sessie.
        product_code: De Product_code.
        versie_teller: De stand waarop het formulier is gebaseerd.

    Returns:
        Het product.

    Raises:
        NotFoundError: als het product niet bestaat.
        ConflictError: als het product intussen is gewijzigd.
    """
    product = find_product(session, product_code)
    if product.versie_teller != versie_teller:
        raise ConflictError
    return product


def touch_products(session: Session, producten: Iterable[Product], gebruiker_id: int) -> None:
    """Verhoog `versie_teller` van producten waarvan een onderdeel is gewijzigd (FR-011).

    Een gedeelde VM of File Share hoort bij elk gekoppeld product; die worden allemaal geraakt,
    zodat een formulier dat bij een ander product openstaat een conflict geeft.

    Args:
        session: Open sessie binnen een transactie.
        producten: De producten.
        gebruiker_id: Wie de wijziging deed.
    """
    for product in producten:
        product.gewijzigd_op = utcnow()
        product.gewijzigd_door = gebruiker_id
        # Ook als de klok niet is verschoven, moet de rij worden bijgewerkt.
        flag_modified(product, "gewijzigd_op")
    session.flush()
