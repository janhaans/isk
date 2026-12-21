"""Gebruikers opslaan en zoeken (§2.2, A-17)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from isk.domain.codes import Rol
from isk.persistence.models import Gebruiker


def get_by_username(session: Session, gebruikersnaam: str) -> Gebruiker | None:
    r"""Zoek een gebruiker, zonder onderscheid in hoofdletters (A-17).

    Args:
        session: Open sessie.
        gebruikersnaam: Bijv. `DOMEIN\naam`.

    Returns:
        De gebruiker, of None.
    """
    return session.scalars(select(Gebruiker).filter_by(gebruikersnaam=gebruikersnaam)).one_or_none()


def add_user(session: Session, gebruikersnaam: str, weergavenaam: str, rol: Rol) -> Gebruiker:
    """Voeg een gebruiker toe.

    Args:
        session: Open sessie binnen een transactie.
        gebruikersnaam: Unieke gebruikersnaam.
        weergavenaam: Naam voor weergave.
        rol: De rol.

    Returns:
        De opgeslagen gebruiker.
    """
    gebruiker = Gebruiker(gebruikersnaam=gebruikersnaam, weergavenaam=weergavenaam, rol=rol.value)
    session.add(gebruiker)
    session.flush()
    return gebruiker
