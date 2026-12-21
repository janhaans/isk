"""Uitzonderingen van de domeinlaag."""


class DomainError(Exception):
    """Basisklasse voor fouten in de domeinlaag."""


class ConventionError(DomainError):
    """Een conventie of koppeltabel is ongeldig of heeft geen passende variant (FR-082)."""


class VersionError(DomainError):
    """Een versienummer is ongeldig (§10.3)."""
