"""Referentietabellen RD-01 t/m RD-12 (PRD §8.1)."""

from sqlalchemy import Boolean, CheckConstraint, Column, ForeignKey, String, Table, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from isk.persistence.models.base import OMGEVING_CHECK, Base, RefMixin, code_column

kavel_tenant = Table(
    "kavel_tenant",
    Base.metadata,
    Column("kavel_id", ForeignKey("kavel.id", ondelete="CASCADE"), primary_key=True),
    Column("tenant_id", ForeignKey("tenant.id", ondelete="CASCADE"), primary_key=True),
)
"""RD-02: koppeltabel kavel ↔ tenant."""


class Kavel(RefMixin, Base):
    """RD-01."""

    __tablename__ = "kavel"

    code: Mapped[str] = code_column()
    label: Mapped[str] = mapped_column(String(100))
    productkavel: Mapped[bool] = mapped_column(Boolean, default=True)


class Tenant(RefMixin, Base):
    """RD-02."""

    __tablename__ = "tenant"
    __table_args__ = (
        CheckConstraint("soort IN ('LANDINGZONE', 'GREENFIELD', 'OT')", name="soort"),
    )

    tenant_id: Mapped[str] = code_column(20)
    naam: Mapped[str] = mapped_column(String(100))
    soort: Mapped[str] = mapped_column(String(20))
    beheer_id: Mapped[int] = mapped_column(ForeignKey("keuzelijst_waarde.id"))
    # B-8: de Edge-waarde van `type_lb` die bij deze Greenfield-tenant hoort. De koppeling staat
    # aan de tenantkant, zodat er geen kringverwijzing tenant ↔ keuzelijst_waarde ontstaat.
    edge_type_lb_id: Mapped[int | None] = mapped_column(
        ForeignKey("keuzelijst_waarde.id"), unique=True
    )
    beheer: Mapped["KeuzelijstWaarde"] = relationship(foreign_keys=[beheer_id])
    edge_type_lb: Mapped["KeuzelijstWaarde | None"] = relationship(foreign_keys=[edge_type_lb_id])
    kavels: Mapped[list[Kavel]] = relationship(secondary=kavel_tenant)


class KubernetesCluster(RefMixin, Base):
    """RD-03."""

    __tablename__ = "kubernetes_cluster"

    code: Mapped[str] = code_column()
    naam: Mapped[str] = mapped_column(String(100))
    url_api_server: Mapped[str] = mapped_column(String(255))
    is_placeholder: Mapped[bool] = mapped_column(Boolean, default=False)
    omgevingen: Mapped[list["KubernetesClusterOmgeving"]] = relationship(
        cascade="all, delete-orphan"
    )


class KubernetesClusterOmgeving(Base):
    """RD-03: de omgevingen die een cluster bedient."""

    __tablename__ = "kubernetes_cluster_omgeving"
    __table_args__ = (CheckConstraint(OMGEVING_CHECK, name="omgeving"),)

    kubernetes_cluster_id: Mapped[int] = mapped_column(
        ForeignKey("kubernetes_cluster.id", ondelete="CASCADE"), primary_key=True
    )
    omgeving: Mapped[str] = mapped_column(String(1), primary_key=True)


class Context(RefMixin, Base):
    """RD-05."""

    __tablename__ = "context"

    code: Mapped[str] = code_column()
    label: Mapped[str] = mapped_column(String(100))
    alleen_backend: Mapped[bool] = mapped_column(Boolean, default=False)


class Tier(RefMixin, Base):
    """RD-11."""

    __tablename__ = "tier"

    code: Mapped[str] = code_column()
    label: Mapped[str] = mapped_column(String(100))
    loadbalancer_mogelijk: Mapped[bool] = mapped_column(Boolean, default=False)


class Serverrol(RefMixin, Base):
    """RD-06: alias → Tier."""

    __tablename__ = "serverrol"

    alias: Mapped[str] = code_column(3)
    rol: Mapped[str] = mapped_column(String(100))
    tier_id: Mapped[int | None] = mapped_column(ForeignKey("tier.id"))
    tier: Mapped[Tier | None] = relationship()


class Os(RefMixin, Base):
    """RD-07: besturingssysteem."""

    __tablename__ = "os"

    code: Mapped[str] = code_column()
    label: Mapped[str] = mapped_column(String(100))


class OsVersie(RefMixin, Base):
    """RD-07: versie van een besturingssysteem."""

    __tablename__ = "os_versie"
    __table_args__ = (UniqueConstraint("os_id", "code"),)

    os_id: Mapped[int] = mapped_column(ForeignKey("os.id"))
    code: Mapped[str] = mapped_column(String(30))
    label: Mapped[str] = mapped_column(String(100))


class Platform(RefMixin, Base):
    """RD-10: platform → OS."""

    __tablename__ = "platform"

    code: Mapped[str] = code_column(10)
    omschrijving: Mapped[str] = mapped_column(String(100))
    os_id: Mapped[int | None] = mapped_column(ForeignKey("os.id"))
    os: Mapped[Os | None] = relationship()


class Rdbms(RefMixin, Base):
    """RD-08, met de systeemwaarden OS van de databaseserver en clustertype (B-9)."""

    __tablename__ = "rdbms"
    __table_args__ = (CheckConstraint("cluster_type IN ('AG', 'INNODB')", name="cluster_type"),)

    code: Mapped[str] = code_column()
    label: Mapped[str] = mapped_column(String(100))
    os_id: Mapped[int] = mapped_column(ForeignKey("os.id"))
    cluster_type: Mapped[str] = mapped_column(String(10))
    os: Mapped[Os] = relationship()


class RdbmsVersie(RefMixin, Base):
    """RD-08: versie van een RDBMS."""

    __tablename__ = "rdbms_versie"
    __table_args__ = (UniqueConstraint("rdbms_id", "code"),)

    rdbms_id: Mapped[int] = mapped_column(ForeignKey("rdbms.id"))
    code: Mapped[str] = mapped_column(String(30))
    label: Mapped[str] = mapped_column(String(100))


class RdbmsLicentie(RefMixin, Base):
    """RD-08: licentie van een RDBMS, met de standaardlicentie (DR-023)."""

    __tablename__ = "rdbms_licentie"
    __table_args__ = (UniqueConstraint("rdbms_id", "code"),)

    rdbms_id: Mapped[int] = mapped_column(ForeignKey("rdbms.id"))
    code: Mapped[str] = mapped_column(String(30))
    label: Mapped[str] = mapped_column(String(100))
    standaard: Mapped[bool] = mapped_column(Boolean, default=False)


class Authenticatiemiddel(RefMixin, Base):
    """RD-09."""

    __tablename__ = "authenticatiemiddel"

    code: Mapped[str] = code_column()
    label: Mapped[str] = mapped_column(String(100))


class KeuzelijstWaarde(RefMixin, Base):
    """RD-12: waarde van een eenvoudige keuzelijst (kolom `lijst`)."""

    __tablename__ = "keuzelijst_waarde"
    __table_args__ = (UniqueConstraint("lijst", "code"),)

    lijst: Mapped[str] = mapped_column(String(30))
    code: Mapped[str] = mapped_column(String(30))
    label: Mapped[str] = mapped_column(String(100))
    standaard: Mapped[bool] = mapped_column(Boolean, default=False)
