"""De handelende gebruiker en rolcontrole (§2.2, FR-133)."""

from dataclasses import dataclass

from isk.domain.codes import Rol
from isk.services.errors import NotAuthorizedError

ROL_NIVEAU: dict[Rol, int] = {Rol.LEZER: 1, Rol.INVOERDER: 2, Rol.BEHEERDER: 3}
"""Rollen zijn cumulatief: een hogere rol heeft alle rechten van de lagere (§2.2)."""


@dataclass(frozen=True)
class Actor:
    r"""De gebruiker namens wie een service werkt.

    Attributes:
        gebruiker_id: ID in de tabel `gebruiker`.
        gebruikersnaam: Bijv. `DOMEIN\naam`.
        weergavenaam: Naam voor weergave.
        rol: De rol.
    """

    gebruiker_id: int
    gebruikersnaam: str
    weergavenaam: str
    rol: Rol

    def has_role(self, minimaal: Rol) -> bool:
        """Geef aan of de gebruiker minstens deze rol heeft.

        Args:
            minimaal: De benodigde rol.

        Returns:
            True als de rol van de gebruiker gelijk of hoger is.
        """
        return ROL_NIVEAU[self.rol] >= ROL_NIVEAU[minimaal]


def require_role(actor: Actor, minimaal: Rol) -> None:
    """FR-133: controleer server-side dat de gebruiker de benodigde rol heeft.

    Args:
        actor: De gebruiker.
        minimaal: De benodigde rol.

    Raises:
        NotAuthorizedError: als de rol te laag is.
    """
    if not actor.has_role(minimaal):
        raise NotAuthorizedError(f"Voor deze actie is de rol {minimaal.value} nodig.")
