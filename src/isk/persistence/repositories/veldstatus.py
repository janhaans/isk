"""Veldstatus lezen en schrijven (§6.4, ADR-006).

De effectieve waarde staat in de kolom van het veld zelf; deze tabel bewaart de status en de
afgeleide waarden. Ontbreekt een rij, dan geldt status `automatisch` (§6.4).
"""

from collections.abc import Collection

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from isk.domain.codes import VeldStatusCode
from isk.domain.overrides import Veld
from isk.persistence.models import Veldstatus

WAARDE_BRON_AFGELEID = "afgeleid"
WAARDE_BRON_HANDMATIG = "handmatig"


def load_field(
    session: Session, entiteit_type: str, entiteit_id: int, veldnaam: str, waarde: str | None
) -> Veld[str]:
    """Combineer de kolomwaarde van een veld met zijn veldstatus.

    Args:
        session: Open sessie.
        entiteit_type: Tabel van het object, bijv. `product`.
        entiteit_id: ID van het object.
        veldnaam: Veld in v2-naam, bijv. `tenant_ot`.
        waarde: De effectieve waarde (uit de kolom).

    Returns:
        Het veld; zonder rij in `veldstatus` met status `automatisch`.
    """
    return to_field(_find(session, entiteit_type, entiteit_id, veldnaam), waarde)


def load_rows(
    session: Session, entiteit_type: str, entiteit_ids: Collection[int]
) -> dict[tuple[int, str], Veldstatus]:
    """Laad de veldstatussen van veel objecten in één query (NFR-001).

    Args:
        session: Open sessie.
        entiteit_type: Tabel van de objecten, bijv. `vm`.
        entiteit_ids: De objecten.

    Returns:
        De rij per (entiteit-ID, veldnaam).
    """
    rijen = session.scalars(
        select(Veldstatus).where(
            Veldstatus.entiteit_type == entiteit_type, Veldstatus.entiteit_id.in_(entiteit_ids)
        )
    )
    return {(r.entiteit_id, r.veldnaam): r for r in rijen}


def to_field(rij: Veldstatus | None, waarde: str | None) -> Veld[str]:
    """Combineer een kolomwaarde met een (mogelijk ontbrekende) veldstatusrij.

    Args:
        rij: De rij, of None.
        waarde: De effectieve waarde (uit de kolom).

    Returns:
        Het veld; zonder rij met status `automatisch` (§6.4).
    """
    if rij is None:
        return Veld(waarde=waarde, afgeleide_waarde=waarde)
    return Veld(
        waarde=waarde,
        status=VeldStatusCode(rij.status),
        afgeleide_waarde=rij.afgeleide_waarde,
        afgeleide_waarde_bij_overschrijving=rij.afgeleide_waarde_bij_overschrijving,
    )


def store_field(  # noqa: PLR0913 - sleutel (3 delen), veld en gebruiker horen bij elkaar.
    session: Session,
    entiteit_type: str,
    entiteit_id: int,
    veldnaam: str,
    veld: Veld[str],
    *,
    gebruiker_id: int,
) -> None:
    """Sla de veldstatus van een veld op (de kolomwaarde schrijft de aanroeper).

    Args:
        session: Open sessie binnen een transactie.
        entiteit_type: Tabel van het object.
        entiteit_id: ID van het object.
        veldnaam: Veld in v2-naam.
        veld: Het veld met status en afgeleide waarden.
        gebruiker_id: De gebruiker die de wijziging veroorzaakte.
    """
    rij = _find(session, entiteit_type, entiteit_id, veldnaam)
    if rij is None:
        rij = Veldstatus(entiteit_type=entiteit_type, entiteit_id=entiteit_id, veldnaam=veldnaam)
        session.add(rij)
    rij.status = veld.status.value
    rij.afgeleide_waarde = veld.afgeleide_waarde
    rij.afgeleide_waarde_bij_overschrijving = veld.afgeleide_waarde_bij_overschrijving
    automatisch = veld.status is VeldStatusCode.AUTOMATISCH
    rij.waarde_bron = WAARDE_BRON_AFGELEID if automatisch else WAARDE_BRON_HANDMATIG
    rij.gewijzigd_door = gebruiker_id


def delete_fields(session: Session, entiteit_type: str, entiteit_id: int) -> int:
    """Verwijder alle veldstatussen van een object (§6.4: bij verwijderen van de entiteit).

    Args:
        session: Open sessie binnen een transactie.
        entiteit_type: Tabel van het object.
        entiteit_id: ID van het object.

    Returns:
        Het aantal verwijderde rijen.
    """
    result = session.execute(
        delete(Veldstatus).filter_by(entiteit_type=entiteit_type, entiteit_id=entiteit_id)
    )
    return int(getattr(result, "rowcount", 0))


def count_fields(session: Session, entiteit_type: str, entiteit_id: int) -> int:
    """Tel de veldstatussen van een object.

    Args:
        session: Open sessie.
        entiteit_type: Tabel van het object.
        entiteit_id: ID van het object.

    Returns:
        Het aantal rijen.
    """
    rijen = session.scalars(
        select(Veldstatus.id).filter_by(entiteit_type=entiteit_type, entiteit_id=entiteit_id)
    )
    return len(rijen.all())


def _find(
    session: Session, entiteit_type: str, entiteit_id: int, veldnaam: str
) -> Veldstatus | None:
    return session.scalars(
        select(Veldstatus).filter_by(
            entiteit_type=entiteit_type, entiteit_id=entiteit_id, veldnaam=veldnaam
        )
    ).one_or_none()
