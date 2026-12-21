"""Versienummering van ISK-versies (PRD §10.3, A-15)."""

import re
from dataclasses import dataclass

from isk.domain.codes import VersieStatus
from isk.domain.errors import VersionError

_VERSIE = re.compile(r"^(\d+)\.(\d+)$")


@dataclass(frozen=True, order=True)
class Versienummer:
    """Versienummer `{hoofd}.{sub}`; `0.0` betekent: nog niets gepubliceerd.

    Attributes:
        hoofd: Hoofdversie.
        sub: Subversie.
    """

    hoofd: int = 0
    sub: int = 0

    def __str__(self) -> str:
        """Geef het versienummer als tekst, bijv. `1.2`."""
        return f"{self.hoofd}.{self.sub}"

    @classmethod
    def parse(cls, tekst: str) -> "Versienummer":
        """Lees een versienummer.

        Args:
            tekst: Bijv. `0.4`.

        Returns:
            Het versienummer.

        Raises:
            VersionError: als de tekst geen geldig versienummer is.
        """
        match = _VERSIE.match(tekst.strip())
        if match is None:
            raise VersionError(f"Ongeldig versienummer '{tekst}'.")
        return cls(int(match[1]), int(match[2]))


def next_version(laatste: Versienummer, status: VersieStatus) -> Versienummer:
    """§10.3: bepaal het nummer van de volgende gepubliceerde versie.

    Concept verhoogt de subversie (0.0 → 0.1, 0.3 → 0.4, 1.0 → 1.1); definitief verhoogt de
    hoofdversie en zet de subversie op 0 (0.4 → 1.0, 1.2 → 2.0).

    Args:
        laatste: Het laatst gepubliceerde versienummer (`0.0` als er nog niets is).
        status: Status van de nieuwe versie.

    Returns:
        Het nieuwe versienummer.
    """
    if status is VersieStatus.DEFINITIEF:
        return Versienummer(laatste.hoofd + 1, 0)
    return Versienummer(laatste.hoofd, laatste.sub + 1)
