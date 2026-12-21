"""Gebruikers, audit trail, veldstatus en de regelset (PRD §6.3.3, §6.4, §6.5)."""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from isk.persistence.db import UtcDateTime, utcnow
from isk.persistence.models.base import Base, EntityMixin, IdMixin


class Gebruiker(EntityMixin, Base):
    """Gebruiker met rol (§2.2, A-17, A-18)."""

    __tablename__ = "gebruiker"
    __table_args__ = (CheckConstraint("rol IN ('Lezer', 'Invoerder', 'Beheerder')", name="rol"),)

    # A-17: gebruikersnamen zoals `DOMEIN\naam` zijn hoofdletterongevoelig.
    gebruikersnaam: Mapped[str] = mapped_column(String(100, collation="NOCASE"), unique=True)
    weergavenaam: Mapped[str] = mapped_column(String(200))
    rol: Mapped[str] = mapped_column(String(20))
    actief: Mapped[bool] = mapped_column(Boolean, default=True)
    laatst_gezien_op: Mapped[datetime | None] = mapped_column(UtcDateTime)


class AuditLog(IdMixin, Base):
    """Audit trail (FR-134); geen vreemde sleutel naar product, zodat regels blijven (A-21)."""

    __tablename__ = "audit_log"
    __table_args__ = (
        CheckConstraint("actie IN ('aanmaken', 'wijzigen', 'verwijderen')", name="actie"),
    )

    tijdstip: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow)
    gebruiker_id: Mapped[int] = mapped_column(ForeignKey("gebruiker.id"))
    actie: Mapped[str] = mapped_column(String(20))
    automatisch: Mapped[bool] = mapped_column(Boolean, default=False)
    entiteit_type: Mapped[str] = mapped_column(String(50))
    entiteit_id: Mapped[int | None] = mapped_column(Integer)
    entiteit_label: Mapped[str | None] = mapped_column(String(300))
    product_id: Mapped[int | None] = mapped_column(Integer, index=True)
    product_code: Mapped[str | None] = mapped_column(String(15))
    veld: Mapped[str | None] = mapped_column(String(50))
    oude_waarde: Mapped[str | None] = mapped_column(Text)
    nieuwe_waarde: Mapped[str | None] = mapped_column(Text)
    correlatie_id: Mapped[str] = mapped_column(String(36), index=True)


class Veldstatus(EntityMixin, Base):
    """Status en herkomst van een afleidbaar veld (§6.4, ADR-006)."""

    __tablename__ = "veldstatus"
    __table_args__ = (
        UniqueConstraint("entiteit_type", "entiteit_id", "veldnaam"),
        CheckConstraint(
            "status IN ('automatisch', 'overschreven', 'voorstel_overgenomen')", name="status"
        ),
    )

    entiteit_type: Mapped[str] = mapped_column(String(50))
    entiteit_id: Mapped[int] = mapped_column(Integer)
    veldnaam: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(30))
    afgeleide_waarde: Mapped[str | None] = mapped_column(Text)
    afgeleide_waarde_bij_overschrijving: Mapped[str | None] = mapped_column(Text)
    waarde_bron: Mapped[str] = mapped_column(String(50), default="afgeleid")


class Naamgevingsregel(EntityMixin, Base):
    """Naamgevingsconventie (NC) of naamgevende koppeltabel (KT) (§6.3.3)."""

    __tablename__ = "naamgevingsregel"
    __table_args__ = (CheckConstraint("soort IN ('conventie', 'koppeltabel')", name="soort"),)

    code: Mapped[str] = mapped_column(String(10), unique=True)
    soort: Mapped[str] = mapped_column(String(20))
    omschrijving: Mapped[str] = mapped_column(String(200))
    versies: Mapped[list["NaamgevingsregelVersie"]] = relationship(
        order_by="NaamgevingsregelVersie.versie", back_populates="regel"
    )


class NaamgevingsregelVersie(IdMixin, Base):
    """Onveranderlijke versie van een NC of KT (ADR-007); een trigger weigert UPDATE en DELETE."""

    __tablename__ = "naamgevingsregel_versie"
    __table_args__ = (UniqueConstraint("naamgevingsregel_id", "versie"),)

    naamgevingsregel_id: Mapped[int] = mapped_column(ForeignKey("naamgevingsregel.id"))
    versie: Mapped[int] = mapped_column(Integer)
    definitie_json: Mapped[str] = mapped_column(Text)
    toelichting: Mapped[str | None] = mapped_column(Text)
    aangemaakt_door: Mapped[int | None] = mapped_column(ForeignKey("gebruiker.id"))
    aangemaakt_op: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow)
    regel: Mapped[Naamgevingsregel] = relationship(back_populates="versies")


class ProductRegelversie(Base):
    """Regelset van een product: precies één versie per NC/KT (FR-085)."""

    __tablename__ = "product_regelversie"

    product_id: Mapped[int] = mapped_column(
        ForeignKey("product.id", ondelete="CASCADE"), primary_key=True
    )
    naamgevingsregel_id: Mapped[int] = mapped_column(
        ForeignKey("naamgevingsregel.id"), primary_key=True
    )
    naamgevingsregel_versie_id: Mapped[int] = mapped_column(
        ForeignKey("naamgevingsregel_versie.id")
    )
    versie: Mapped[NaamgevingsregelVersie] = relationship()
