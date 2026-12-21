"""Declaratieve basis en standaardkolommen van alle tabellen (PRD §6.1)."""

from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Integer, MetaData, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from isk.persistence.db import UtcDateTime, utcnow

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
"""Vaste namen voor constraints, zodat migraties voorspelbaar zijn (ADR-002)."""

OMGEVING_CHECK = "omgeving IN ('O', 'T', 'A', 'P')"
"""Formele controle op omgevingskolommen die geen overschrijfbaar veld zijn (AR-10)."""


class Base(DeclarativeBase):
    """Basisklasse van alle modellen."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class IdMixin:
    """Technische sleutel `id`."""

    id: Mapped[int] = mapped_column(Integer, primary_key=True)


class AuditColumnsMixin:
    """Standaardkolommen `aangemaakt_op`, `gewijzigd_op` en `gewijzigd_door` (§6.1)."""

    aangemaakt_op: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow)
    gewijzigd_op: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow, onupdate=utcnow)
    gewijzigd_door: Mapped[int | None] = mapped_column(ForeignKey("gebruiker.id"))


class EntityMixin(IdMixin, AuditColumnsMixin):
    """Technische sleutel plus standaardkolommen."""


class RefMixin(EntityMixin):
    """Kolommen die elke referentiewaarde heeft (§8: volgorde, actief, systeemwaarde)."""

    volgorde: Mapped[int] = mapped_column(Integer, default=0)
    actief: Mapped[bool] = mapped_column(Boolean, default=True)
    systeemwaarde: Mapped[bool] = mapped_column(Boolean, default=False)


def code_column(length: int = 30) -> Mapped[str]:
    """Maak een verplichte, unieke codekolom.

    Args:
        length: Maximale lengte.

    Returns:
        De kolom.
    """
    return mapped_column(String(length), unique=True)
