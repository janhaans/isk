"""Auditregels schrijven (FR-134, FR-136).

Eén gebruikershandeling krijgt één `correlatie_id`; ook de automatische afleidingen die eruit
volgen, delen die id en staan op naam van dezelfde gebruiker (FR-136).
"""

import uuid
from collections.abc import Collection, Iterable
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from isk.domain.codes import AuditActie, VeldStatusCode
from isk.domain.overrides import Veld
from isk.persistence.models import AuditLog
from isk.services.context import Actor


@dataclass(frozen=True)
class AuditDoel:
    """Het object waarop een auditregel betrekking heeft.

    Attributes:
        entiteit_type: Tabelnaam, bijv. `product`.
        entiteit_id: ID van het object.
        entiteit_label: Leesbare naam.
        product_id: Product (indien van toepassing).
        product_code: Product_code als tekst; blijft na verwijderen leesbaar (A-21).
    """

    entiteit_type: str
    entiteit_id: int | None
    entiteit_label: str
    product_id: int | None = None
    product_code: str | None = None


@dataclass
class AuditWriter:
    """Schrijft auditregels binnen de transactie van één gebruikershandeling."""

    session: Session
    actor: Actor
    correlatie_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def record(  # noqa: PLR0913 - een auditregel heeft deze gegevens nodig (FR-134).
        self,
        actie: AuditActie,
        doel: AuditDoel,
        *,
        veld: str | None = None,
        oude_waarde: str | None = None,
        nieuwe_waarde: str | None = None,
        automatisch: bool = False,
    ) -> None:
        """Leg één wijziging vast.

        Args:
            actie: `aanmaken`, `wijzigen` of `verwijderen`.
            doel: Het object.
            veld: Het gewijzigde veld, of None voor het hele object.
            oude_waarde: Waarde vóór de wijziging.
            nieuwe_waarde: Waarde na de wijziging.
            automatisch: True voor een door de applicatie afgeleide wijziging (FR-136).
        """
        self.session.add(
            AuditLog(
                gebruiker_id=self.actor.gebruiker_id,
                actie=actie.value,
                automatisch=automatisch,
                entiteit_type=doel.entiteit_type,
                entiteit_id=doel.entiteit_id,
                entiteit_label=doel.entiteit_label,
                product_id=doel.product_id,
                product_code=doel.product_code,
                veld=veld,
                oude_waarde=oude_waarde,
                nieuwe_waarde=nieuwe_waarde,
                correlatie_id=self.correlatie_id,
            )
        )

    def record_changes(
        self,
        doel: AuditDoel,
        velden: Iterable[str],
        oud: object,
        nieuw: object,
        *,
        gekozen: Collection[str] = (),
    ) -> None:
        """Leg per gewijzigd veld de oude en nieuwe waarde vast, en een gewijzigde veldstatus.

        Overschrijven en terugzetten zijn wijzigingen van een veld inclusief zijn veldstatus
        (FR-134); de status staat in een eigen regel met veld `<veld>.veldstatus`.

        Args:
            doel: Het object.
            velden: De velden die worden vergeleken.
            oud: De stand vóór de wijziging (dataclass met waarden of `Veld`-en).
            nieuw: De nieuwe stand.
            gekozen: Velden die de gebruiker zelf zette of terugzette; niet automatisch.
        """
        for veld in velden:
            voor, na = getattr(oud, veld), getattr(nieuw, veld)
            automatisch = (
                isinstance(na, Veld)
                and na.status is not VeldStatusCode.OVERSCHREVEN
                and veld not in gekozen
            )
            if field_value(voor) != field_value(na):
                self.record(
                    AuditActie.WIJZIGEN,
                    doel,
                    veld=veld,
                    oude_waarde=field_value(voor),
                    nieuwe_waarde=field_value(na),
                    automatisch=automatisch,
                )
            if isinstance(voor, Veld) and isinstance(na, Veld) and voor.status != na.status:
                self.record(
                    AuditActie.WIJZIGEN,
                    doel,
                    veld=f"{veld}.veldstatus",
                    oude_waarde=voor.status.value,
                    nieuwe_waarde=na.status.value,
                )


def field_value(waarde: object) -> str | None:
    """Geef de effectieve waarde van een veld met of zonder veldstatus als tekst.

    Args:
        waarde: Een `Veld` of een gewone waarde; een lijst wordt met komma's samengevoegd.

    Returns:
        De waarde, of None.
    """
    kern = waarde.waarde if isinstance(waarde, Veld) else waarde
    if isinstance(kern, tuple):
        return ", ".join(kern)
    return None if kern is None else str(kern)
