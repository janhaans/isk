"""Product, ISK en gepubliceerde versies (PRD §6.3.1, §6.3.2)."""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from isk.persistence.db import UtcDateTime
from isk.persistence.models.base import Base, EntityMixin


class Product(EntityMixin, Base):
    """Product (v2 §3.2) met optimistic locking via `versie_teller` (NFR-021)."""

    __tablename__ = "product"

    productnaam: Mapped[str] = mapped_column(String(200))
    product_code: Mapped[str] = mapped_column(String(15), unique=True)
    kavel_id: Mapped[int] = mapped_column(ForeignKey("kavel.id"))
    tenant_ap_id: Mapped[int | None] = mapped_column(ForeignKey("tenant.id"))
    tenant_ot_id: Mapped[int | None] = mapped_column(ForeignKey("tenant.id"))
    kubernetes_cluster_ota_id: Mapped[int | None] = mapped_column(
        ForeignKey("kubernetes_cluster.id")
    )
    kubernetes_cluster_p_id: Mapped[int | None] = mapped_column(ForeignKey("kubernetes_cluster.id"))
    versie_teller: Mapped[int] = mapped_column(Integer)
    aangemaakt_door: Mapped[int] = mapped_column(ForeignKey("gebruiker.id"))
    isk: Mapped["Isk"] = relationship(back_populates="product", passive_deletes=True)

    __mapper_args__ = {"version_id_col": versie_teller}  # noqa: RUF012 - SQLAlchemy-configuratie


class Isk(EntityMixin, Base):
    """De ISK van een product, precies één per product (FR-002).

    Een trigger maakt de ISK aan bij het invoegen van een product en weigert het verwijderen
    van een ISK zolang het product bestaat; `product_id` is uniek en verplicht.
    """

    __tablename__ = "isk"

    product_id: Mapped[int] = mapped_column(
        ForeignKey("product.id", ondelete="CASCADE"), unique=True
    )
    laatste_hoofdversie: Mapped[int] = mapped_column(Integer, default=0)
    laatste_subversie: Mapped[int] = mapped_column(Integer, default=0)
    product: Mapped[Product] = relationship(back_populates="isk")


class IskVersie(EntityMixin, Base):
    """Gepubliceerde, onveranderlijke ISK-versie (FR-071, FR-072)."""

    __tablename__ = "isk_versie"
    __table_args__ = (
        UniqueConstraint("isk_id", "versienummer"),
        CheckConstraint("status IN ('Concept', 'Definitief')", name="status"),
    )

    isk_id: Mapped[int] = mapped_column(ForeignKey("isk.id", ondelete="CASCADE"))
    versienummer: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(20))
    gepubliceerd_op: Mapped[datetime] = mapped_column(UtcDateTime)
    auteur: Mapped[int] = mapped_column(ForeignKey("gebruiker.id"))
    omschrijving: Mapped[str] = mapped_column(String(500))
    snapshot_json: Mapped[str] = mapped_column(Text)
    snapshot_schema_versie: Mapped[int] = mapped_column(Integer)
    regelset_json: Mapped[str] = mapped_column(Text)
    bevindingen_json: Mapped[str] = mapped_column(Text)
    bevestigde_waarschuwingen: Mapped[int] = mapped_column(Integer, default=0)


class IskVersiePdf(EntityMixin, Base):
    """De PDF van een ISK-versie, apart zodat lijsten geen BLOB's laden (ADR-008)."""

    __tablename__ = "isk_versie_pdf"

    isk_versie_id: Mapped[int] = mapped_column(
        ForeignKey("isk_versie.id", ondelete="CASCADE"), unique=True
    )
    inhoud: Mapped[bytes] = mapped_column(LargeBinary)
    bestandsnaam: Mapped[str] = mapped_column(String(100))
    sha256: Mapped[str] = mapped_column(String(64))
    grootte_bytes: Mapped[int] = mapped_column(Integer)
