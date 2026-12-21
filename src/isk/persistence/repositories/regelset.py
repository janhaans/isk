"""Naamgevingsregels, hun versies en de regelset per product (FR-084, FR-085, ADR-007).

Versies zijn onveranderlijk: deze repository kent alleen toevoegen en lezen. Een databasetrigger
weigert daarnaast elke UPDATE of DELETE op `naamgevingsregel_versie`.
"""

import json
from collections.abc import Mapping

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from isk.domain.codes import RegelCode
from isk.domain.conventions.regelset import Regelset
from isk.domain.conventions.registry import Definitie, parse_regelset
from isk.persistence.db import utcnow
from isk.persistence.models import Naamgevingsregel, NaamgevingsregelVersie, ProductRegelversie

type Definities = dict[RegelCode, tuple[int, Definitie]]


def _versie_to_definitie(versie: NaamgevingsregelVersie) -> tuple[int, Definitie]:
    definitie: Definitie = json.loads(versie.definitie_json)
    return versie.versie, definitie


def actuele_versies(session: Session) -> dict[RegelCode, NaamgevingsregelVersie]:
    """FR-084: de actieve versie van elke regel, dat is de nieuwste.

    Args:
        session: Open sessie.

    Returns:
        Per regelcode de nieuwste versie.
    """
    nieuwste = (
        select(
            NaamgevingsregelVersie.naamgevingsregel_id,
            func.max(NaamgevingsregelVersie.versie).label("versie"),
        )
        .group_by(NaamgevingsregelVersie.naamgevingsregel_id)
        .subquery()
    )
    rows = session.execute(
        select(Naamgevingsregel.code, NaamgevingsregelVersie)
        .join(NaamgevingsregelVersie.regel)
        .join(
            nieuwste,
            (nieuwste.c.naamgevingsregel_id == NaamgevingsregelVersie.naamgevingsregel_id)
            & (nieuwste.c.versie == NaamgevingsregelVersie.versie),
        )
    )
    return {RegelCode(code): versie for code, versie in rows}


def actuele_definities(session: Session) -> Definities:
    """Geef de definities van de actieve versies, zoals de domeinparser ze verwacht.

    Args:
        session: Open sessie.

    Returns:
        Per regelcode het versienummer en de definitie.
    """
    return {code: _versie_to_definitie(v) for code, v in actuele_versies(session).items()}


def add_version(
    session: Session,
    code: RegelCode,
    definitie: Mapping[str, object],
    *,
    toelichting: str | None,
    gebruiker_id: int | None,
) -> NaamgevingsregelVersie:
    """Voeg een nieuwe versie van een regel toe (versienummer = hoogste + 1).

    De controle van de definitie (FR-082) en de verplichte toelichting vanaf versie 2 horen in
    de servicelaag; deze functie slaat alleen op.

    Args:
        session: Open sessie binnen een transactie.
        code: De regel.
        definitie: De nieuwe definitie (§6.3.3).
        toelichting: Toelichting bij de versie.
        gebruiker_id: De gebruiker die de versie maakt.

    Returns:
        De opgeslagen versie.
    """
    regel = session.scalars(select(Naamgevingsregel).filter_by(code=code.value)).one()
    hoogste = session.scalar(
        select(func.max(NaamgevingsregelVersie.versie)).filter_by(naamgevingsregel_id=regel.id)
    )
    versie = NaamgevingsregelVersie(
        naamgevingsregel_id=regel.id,
        versie=(hoogste or 0) + 1,
        definitie_json=json.dumps(definitie, ensure_ascii=False),
        toelichting=toelichting,
        aangemaakt_door=gebruiker_id,
        aangemaakt_op=utcnow(),
    )
    session.add(versie)
    session.flush()
    return versie


def record_regelset(session: Session, product_id: int) -> None:
    """FR-085: leg de actuele versie van elke NC en KT vast als regelset van een product.

    Args:
        session: Open sessie binnen de transactie die het product aanmaakt (FR-002).
        product_id: Het product.
    """
    for versie in actuele_versies(session).values():
        session.add(
            ProductRegelversie(
                product_id=product_id,
                naamgevingsregel_id=versie.naamgevingsregel_id,
                naamgevingsregel_versie_id=versie.id,
            )
        )
    session.flush()


def product_definities(session: Session, product_id: int) -> Definities:
    """Geef de definities uit de regelset van een product.

    Args:
        session: Open sessie.
        product_id: Het product.

    Returns:
        Per regelcode het versienummer en de definitie.
    """
    rows = session.execute(
        select(Naamgevingsregel.code, NaamgevingsregelVersie)
        .join(ProductRegelversie.versie)
        .join(NaamgevingsregelVersie.regel)
        .where(ProductRegelversie.product_id == product_id)
    )
    return {RegelCode(code): _versie_to_definitie(v) for code, v in rows}


def load_regelset(session: Session, product_id: int) -> Regelset:
    """Laad de regelset van een product als domeinobject.

    Args:
        session: Open sessie.
        product_id: Het product.

    Returns:
        De regelset.

    Raises:
        ConventionError: als de regelset onvolledig is of een ongeldige definitie bevat.
    """
    return parse_regelset(product_definities(session, product_id))
