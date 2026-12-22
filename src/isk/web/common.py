"""Gedeelde hulpfuncties van de routes: sessiefabriek, formulierwaarden en knoppen."""

from flask import current_app, request
from sqlalchemy.orm import Session, sessionmaker

ACTIE_VERVERSEN = "verversen"
"""Knop of HTMX-verzoek dat alleen het formulier opnieuw opbouwt (FR-056); niets opslaan."""
ACTIE_OVERNEMEN = "overnemen"
"""Knop die het Server_naam-voorstel in het formulier zet (FR-023)."""


def sessions() -> sessionmaker[Session]:
    """Geef de sessiefabriek van de applicatie.

    Returns:
        De fabriek.
    """
    factory: sessionmaker[Session] = current_app.extensions["isk.sessions"]
    return factory


def int_value(naam: str) -> int:
    """Lees een geheel getal uit formulier of URL.

    Args:
        naam: Naam van het veld.

    Returns:
        Het getal, of 0 als het ontbreekt of ongeldig is.
    """
    try:
        return int(request.values.get(naam, ""))
    except ValueError:
        return 0


def text_value(naam: str) -> str | None:
    """Lees een tekst uit formulier of URL.

    Args:
        naam: Naam van het veld.

    Returns:
        De tekst zonder spaties eromheen, of None als die leeg is.
    """
    return request.values.get(naam, "").strip() or None
