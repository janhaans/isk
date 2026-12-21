"""Weergave van tijdstippen in Europe/Amsterdam (NFR-041, A-42).

Windows levert geen IANA-tijdzonedatabase mee en `tzdata` is geen toegestane dependency
(PRD §12.5). Daarom staat hier de vaste EU-regel voor zomertijd (sinds 1996): CEST (UTC+2) van
de laatste zondag van maart 01:00 UTC tot de laatste zondag van oktober 01:00 UTC, daarbuiten
CET (UTC+1).
"""

from datetime import UTC, datetime, timedelta, timezone

CET = timezone(timedelta(hours=1), "CET")
CEST = timezone(timedelta(hours=2), "CEST")
_MAART, _OKTOBER = 3, 10
_ZONDAG = 6
_OMSCHAKELUUR_UTC = 1


def _last_sunday(jaar: int, maand: int) -> datetime:
    volgende = datetime(jaar, maand + 1, 1, tzinfo=UTC)
    laatste_dag = volgende - timedelta(days=1)
    terug = (laatste_dag.weekday() - _ZONDAG) % 7
    return (laatste_dag - timedelta(days=terug)).replace(hour=_OMSCHAKELUUR_UTC)


def to_amsterdam(tijdstip: datetime) -> datetime:
    """Zet een tijdzonebewust tijdstip om naar de lokale tijd van Europe/Amsterdam.

    Args:
        tijdstip: Tijdstip met tijdzone (opslag is UTC).

    Returns:
        Hetzelfde moment in CET of CEST.

    Raises:
        ValueError: bij een tijdstip zonder tijdzone.
    """
    if tijdstip.tzinfo is None:
        raise ValueError("Tijdstip zonder tijdzone kan niet worden omgezet.")
    utc = tijdstip.astimezone(UTC)
    zomer = _last_sunday(utc.year, _MAART) <= utc < _last_sunday(utc.year, _OKTOBER)
    return utc.astimezone(CEST if zomer else CET)


def format_datum_tijd(tijdstip: datetime | None) -> str:
    """Toon een tijdstip als `dd-mm-jjjj uu:mm` in Europe/Amsterdam (NFR-041).

    Args:
        tijdstip: Tijdstip met tijdzone, of None.

    Returns:
        De tekst, of een lege tekst bij None.
    """
    return "" if tijdstip is None else to_amsterdam(tijdstip).strftime("%d-%m-%Y %H:%M")
