"""Gedeelde hulpfuncties van de routes: sessiefabriek, formulierwaarden en knoppen."""

from collections.abc import Iterable

from flask import current_app, request
from sqlalchemy.orm import Session, sessionmaker

from isk.domain.codes import Niveau, Omgeving
from isk.domain.validation.findings import Bevinding

ACTIE_VERVERSEN = "verversen"
"""Knop of HTMX-verzoek dat alleen het formulier opnieuw opbouwt (FR-056); niets opslaan."""


def sessions() -> sessionmaker[Session]:
    """Geef de sessiefabriek van de applicatie.

    Returns:
        De fabriek.
    """
    factory: sessionmaker[Session] = current_app.extensions["isk.sessions"]
    return factory


def request_value(naam: str) -> str:
    """Lees een waarde uit het formulier, of anders uit de URL.

    Het formulier gaat voor: `request.values` geeft de URL voorrang, waardoor een keuze in het
    formulier verloren gaat als de URL dezelfde parameter heeft.

    Args:
        naam: Naam van het veld.

    Returns:
        De waarde, of een lege tekst.
    """
    return request.form.get(naam, request.args.get(naam, ""))


def omgeving_tab() -> Omgeving:
    """Lees het sub-tabblad van de omgeving.

    Returns:
        De omgeving; Ontwikkel als die ontbreekt of niet bestaat.
    """
    try:
        return Omgeving(request_value("omgeving_tab"))
    except ValueError:
        return Omgeving.O


def refused_before() -> bool:
    """FR-063: is opslaan van dit formulier al eens geweigerd?

    Zo blijft de rode rand staan als het formulier zichzelf bijwerkt, tot het veld is ingevuld.

    Returns:
        True na een geweigerde opslag.
    """
    return request.form.get("geweigerd") == "ja"


def marked_fields(bevindingen: Iterable[Bevinding]) -> frozenset[str]:
    """FR-063, §9.1: de velden die een rode rand krijgen.

    Args:
        bevindingen: De bevindingen bij het formulier.

    Returns:
        De velden met een Fout.
    """
    return frozenset(b.veld for b in bevindingen if b.niveau is Niveau.FOUT and b.veld)


def int_value(naam: str) -> int:
    """Lees een geheel getal uit formulier of URL.

    Args:
        naam: Naam van het veld.

    Returns:
        Het getal, of 0 als het ontbreekt of ongeldig is.
    """
    try:
        return int(request_value(naam))
    except ValueError:
        return 0


def text_value(naam: str) -> str | None:
    """Lees een tekst uit formulier of URL.

    Args:
        naam: Naam van het veld.

    Returns:
        De tekst zonder spaties eromheen, of None als die leeg is.
    """
    return request_value(naam).strip() or None
