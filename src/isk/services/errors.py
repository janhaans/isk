"""Fouten die services aan de weblaag en de CLI teruggeven."""

from collections.abc import Sequence

from isk.domain.validation.findings import Bevinding


class ServiceError(Exception):
    """Basis voor fouten uit de servicelaag; de melding is geschikt voor de gebruiker."""


class NotAuthorizedError(ServiceError):
    """De gebruiker heeft niet de rol die voor de actie nodig is (FR-133)."""


class NotFoundError(ServiceError):
    """Het gevraagde object bestaat niet."""


class ConflictError(ServiceError):
    """Een ander heeft het product intussen gewijzigd (optimistic locking, NFR-021)."""

    def __init__(self) -> None:
        """Maak de fout met de vaste melding."""
        super().__init__(
            "Het product is intussen door iemand anders gewijzigd. Laad de pagina opnieuw en "
            "voer de wijziging nogmaals in."
        )


class ValidationFailedError(ServiceError):
    """Opslaan is geweigerd door bevindingen van niveau Fout (FR-060)."""

    def __init__(self, bevindingen: Sequence[Bevinding]) -> None:
        """Maak de fout met de bevindingen.

        Args:
            bevindingen: Alle bevindingen; minstens één heeft niveau Fout.
        """
        super().__init__("; ".join(b.melding for b in bevindingen))
        self.bevindingen = tuple(bevindingen)


class ConfirmationError(ServiceError):
    """De bevestiging (bijv. de getypte Product_code, FR-101) klopt niet."""
