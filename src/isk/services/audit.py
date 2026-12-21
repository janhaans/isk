"""Auditregels schrijven (FR-134, FR-136).

Eén gebruikershandeling krijgt één `correlatie_id`; ook de automatische afleidingen die eruit
volgen, delen die id en staan op naam van dezelfde gebruiker (FR-136).
"""

import uuid
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from isk.domain.codes import AuditActie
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
