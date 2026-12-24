"""Infrastructuurobjecten van een product (PRD §6.3.4 t/m §6.3.11).

Afgeleide waarden staan in de kolom van het veld zelf; of ze afgeleid of overschreven zijn,
staat in `veldstatus` (ADR-006). Afgeleide objecten hebben een interne `afleidingssleutel`,
uniek per product (AR-9). Alleen zuivere onderdelen van een product hebben `ON DELETE CASCADE`;
`vm` en `file_share` nooit (§6.5).
"""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    Column,
    ForeignKey,
    Integer,
    String,
    Table,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from isk.persistence.db import UtcDateTime, utcnow
from isk.persistence.models.base import OMGEVING_CHECK, Base, EntityMixin

PRODUCT_FK = "product.id"
KEUZELIJST_FK = "keuzelijst_waarde.id"
AFLEIDINGSSLEUTEL_LENGTE = 50


def _product_id() -> Mapped[int]:
    """Verwijzing naar het product, verwijderd met het product (zuiver onderdeel)."""
    return mapped_column(ForeignKey(PRODUCT_FK, ondelete="CASCADE"), index=True)


def _omgeving() -> Mapped[str]:
    """Omgevingscode O/T/A/P (A-31)."""
    return mapped_column(String(1))


def _member_table(name: str, owner: str) -> Table:
    """Maak een koppeltabel van een eigenaarobject naar VM's (lijstvelden).

    Args:
        name: Tabelnaam.
        owner: Tabel van het eigenaarobject.

    Returns:
        De tabel.
    """
    return Table(
        name,
        Base.metadata,
        Column(f"{owner}_id", ForeignKey(f"{owner}.id", ondelete="CASCADE"), primary_key=True),
        Column("vm_id", ForeignKey("vm.id"), primary_key=True),
    )


loadbalancer_server = _member_table("loadbalancer_server", "loadbalancer")
"""Server_pool van een loadbalancer (DR-019)."""
ag_cluster_member = _member_table("ag_cluster_member", "availability_group")
"""Cluster_members van een AG (DR-029)."""
innodb_cluster_member = _member_table("innodb_cluster_member", "innodb_cluster")
"""Cluster_members van een InnoDB Cluster (DR-029)."""

portaal_api_authenticatiemiddel = Table(
    "portaal_api_authenticatiemiddel",
    Base.metadata,
    Column("portaal_api_id", ForeignKey("portaal_api.id", ondelete="CASCADE"), primary_key=True),
    Column("authenticatiemiddel_id", ForeignKey("authenticatiemiddel.id"), primary_key=True),
)
"""Authenticatiemiddelen van een portaal/API (RD-09, VR-022)."""


class Vm(EntityMixin, Base):
    """VM (v2 §3.3); draait voor één of meer producten, zonder eigenaar (A-06)."""

    __tablename__ = "vm"
    __table_args__ = (CheckConstraint(OMGEVING_CHECK, name="omgeving"),)

    server_naam: Mapped[str] = mapped_column(String(30), unique=True)
    tier_id: Mapped[int | None] = mapped_column(ForeignKey("tier.id"))
    omgeving: Mapped[str] = _omgeving()
    tenant_id: Mapped[int | None] = mapped_column(ForeignKey("tenant.id"))
    beheer_id: Mapped[int | None] = mapped_column(ForeignKey(KEUZELIJST_FK))
    vlan: Mapped[str | None] = mapped_column(String(100))
    ip: Mapped[str | None] = mapped_column(String(45))
    os_id: Mapped[int | None] = mapped_column(ForeignKey("os.id"))
    os_versie_id: Mapped[int | None] = mapped_column(ForeignKey("os_versie.id"))
    ad_domain: Mapped[str | None] = mapped_column(String(255))
    tier_block_storage_id: Mapped[int] = mapped_column(ForeignKey(KEUZELIJST_FK))
    # B-11: toekomstig veld, verborgen en zonder afleiding.
    dfw_tag: Mapped[str | None] = mapped_column(String(100))
    platform_id: Mapped[int | None] = mapped_column(ForeignKey("platform.id"))
    alias: Mapped[str | None] = mapped_column(String(3))


class ProductVm(Base):
    """Koppeling product ↔ VM met het moment van koppelen."""

    __tablename__ = "product_vm"

    product_id: Mapped[int] = mapped_column(
        ForeignKey(PRODUCT_FK, ondelete="CASCADE"), primary_key=True
    )
    vm_id: Mapped[int] = mapped_column(ForeignKey("vm.id"), primary_key=True)
    gekoppeld_op: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow)
    gekoppeld_door: Mapped[int | None] = mapped_column(ForeignKey("gebruiker.id"))


class FileShare(EntityMixin, Base):
    """NAS / File Share (v2 §3.4); uniek zonder onderscheid in hoofdletters."""

    __tablename__ = "file_share"

    file_share: Mapped[str] = mapped_column(String(260, collation="NOCASE"), unique=True)
    omgevingen: Mapped[list["FileShareOmgeving"]] = relationship(cascade="all, delete-orphan")


class FileShareOmgeving(Base):
    """Omgevingen van een File Share (1..4)."""

    __tablename__ = "file_share_omgeving"
    __table_args__ = (CheckConstraint(OMGEVING_CHECK, name="omgeving"),)

    file_share_id: Mapped[int] = mapped_column(
        ForeignKey("file_share.id", ondelete="CASCADE"), primary_key=True
    )
    omgeving: Mapped[str] = mapped_column(String(1), primary_key=True)


class ProductFileShare(Base):
    """Koppeling product ↔ File Share met het moment van koppelen."""

    __tablename__ = "product_file_share"

    product_id: Mapped[int] = mapped_column(
        ForeignKey(PRODUCT_FK, ondelete="CASCADE"), primary_key=True
    )
    file_share_id: Mapped[int] = mapped_column(ForeignKey("file_share.id"), primary_key=True)
    gekoppeld_op: Mapped[datetime] = mapped_column(UtcDateTime, default=utcnow)
    gekoppeld_door: Mapped[int | None] = mapped_column(ForeignKey("gebruiker.id"))


class Loadbalancer(EntityMixin, Base):
    """Loadbalancer (v2 §3.5), afgeleid per omgeving A/P en tier FE/BE (DR-015)."""

    __tablename__ = "loadbalancer"
    __table_args__ = (
        UniqueConstraint("product_id", "afleidingssleutel"),
        CheckConstraint(OMGEVING_CHECK, name="omgeving"),
    )

    lb_vip_naam: Mapped[str] = mapped_column(String(100))
    lb_vip: Mapped[str | None] = mapped_column(String(45))
    # DR-017: leeg als het product geen Tenant_AP heeft.
    type_lb_id: Mapped[int | None] = mapped_column(ForeignKey(KEUZELIJST_FK))
    tier_id: Mapped[int] = mapped_column(ForeignKey("tier.id"))
    omgeving: Mapped[str] = _omgeving()
    afleidingssleutel: Mapped[str] = mapped_column(String(AFLEIDINGSSLEUTEL_LENGTE))
    beheer_id: Mapped[int] = mapped_column(ForeignKey(KEUZELIJST_FK))
    server_poort_id: Mapped[int] = mapped_column(ForeignKey(KEUZELIJST_FK))
    product_id: Mapped[int] = _product_id()
    server_pool: Mapped[list[Vm]] = relationship(secondary=loadbalancer_server)


class Database(EntityMixin, Base):
    """Database (v2 §3.6)."""

    __tablename__ = "database"
    __table_args__ = (
        UniqueConstraint("product_id", "omgeving", "database_naam"),
        CheckConstraint(OMGEVING_CHECK, name="omgeving"),
    )

    database_suffix: Mapped[str | None] = mapped_column(String(20))
    database_naam: Mapped[str | None] = mapped_column(String(128))
    database_rol_id: Mapped[int] = mapped_column(ForeignKey(KEUZELIJST_FK))
    omgeving: Mapped[str] = _omgeving()
    beheer_id: Mapped[int] = mapped_column(ForeignKey(KEUZELIJST_FK))
    rdbms_id: Mapped[int] = mapped_column(ForeignKey("rdbms.id"))
    rdbms_versie_id: Mapped[int | None] = mapped_column(ForeignKey("rdbms_versie.id"))
    rdbms_licentie_id: Mapped[int] = mapped_column(ForeignKey("rdbms_licentie.id"))
    database_server_id: Mapped[int | None] = mapped_column(ForeignKey("vm.id"))
    innodb_cluster_id: Mapped[int | None] = mapped_column(ForeignKey("innodb_cluster.id"))
    # FR-048: hetzelfde nummer voor dezelfde database in O, T, A en P; uniek binnen het product.
    reeks: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    product_id: Mapped[int] = _product_id()


class AvailabilityGroup(EntityMixin, Base):
    """Always-On Availability Group (v2 §3.7): één database per AG (B-9)."""

    __tablename__ = "availability_group"
    __table_args__ = (
        UniqueConstraint("product_id", "afleidingssleutel"),
        CheckConstraint(OMGEVING_CHECK, name="omgeving"),
        CheckConstraint("ag_listener_poort BETWEEN 1 AND 65535", name="ag_listener_poort"),
    )

    ag_naam: Mapped[str] = mapped_column(String(128))
    omgeving: Mapped[str] = _omgeving()
    # FR-030: een AG met handmatige gegevens blijft staan als haar database verdwijnt.
    database_id: Mapped[int | None] = mapped_column(ForeignKey("database.id"), unique=True)
    afleidingssleutel: Mapped[str] = mapped_column(String(AFLEIDINGSSLEUTEL_LENGTE))
    # DR-028: leeg bij een overschreven omgeving O of T.
    ag_listener_naam: Mapped[str | None] = mapped_column(String(128))
    ag_listener_vip: Mapped[str | None] = mapped_column(String(45))
    ag_listener_poort: Mapped[int] = mapped_column(Integer)
    product_id: Mapped[int] = _product_id()
    cluster_members: Mapped[list[Vm]] = relationship(secondary=ag_cluster_member)


class InnodbCluster(EntityMixin, Base):
    """MySQL InnoDB Cluster (v2 §3.8); databases verwijzen via `database.innodb_cluster_id`."""

    __tablename__ = "innodb_cluster"
    __table_args__ = (
        UniqueConstraint("product_id", "afleidingssleutel"),
        CheckConstraint(OMGEVING_CHECK, name="omgeving"),
    )

    omgeving: Mapped[str] = _omgeving()
    afleidingssleutel: Mapped[str] = mapped_column(String(AFLEIDINGSSLEUTEL_LENGTE))
    product_id: Mapped[int] = _product_id()
    cluster_members: Mapped[list[Vm]] = relationship(secondary=innodb_cluster_member)


class KubernetesDeployment(EntityMixin, Base):
    """Kubernetes-record (v2 §3.9), afgeleid per omgeving (DR-031)."""

    __tablename__ = "kubernetes_deployment"
    __table_args__ = (
        UniqueConstraint("product_id", "afleidingssleutel"),
        CheckConstraint(OMGEVING_CHECK, name="omgeving"),
    )

    kubernetes_cluster_id: Mapped[int] = mapped_column(ForeignKey("kubernetes_cluster.id"))
    url_api_server: Mapped[str] = mapped_column(String(255))
    omgeving: Mapped[str] = _omgeving()
    afleidingssleutel: Mapped[str] = mapped_column(String(AFLEIDINGSSLEUTEL_LENGTE))
    namespace: Mapped[str] = mapped_column(String(63))
    kubernetes_manifests: Mapped[str | None] = mapped_column(String(500))
    product_id: Mapped[int] = _product_id()


class PortaalApi(EntityMixin, Base):
    """Portaal / API (v2 §3.10)."""

    __tablename__ = "portaal_api"
    __table_args__ = (
        UniqueConstraint("product_id", "naam"),
        CheckConstraint(
            "poort_extern_koppelvlak BETWEEN 1 AND 65535", name="poort_extern_koppelvlak"
        ),
    )

    naam: Mapped[str] = mapped_column(String(200))
    context_id: Mapped[int] = mapped_column(ForeignKey("context.id"))
    portaal_type_id: Mapped[int] = mapped_column(ForeignKey(KEUZELIJST_FK))
    # DR-014: alleen gevuld bij een backend-context.
    endpoint_extern_koppelvlak: Mapped[str | None] = mapped_column(String(255))
    poort_extern_koppelvlak: Mapped[int | None] = mapped_column(Integer)
    jwt_authenticatie_id: Mapped[int | None] = mapped_column(ForeignKey(KEUZELIJST_FK))
    product_id: Mapped[int] = _product_id()
    omgevingen: Mapped[list["PortaalApiOmgeving"]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True
    )


class PortaalApiOmgeving(EntityMixin, Base):
    """Endpoints van een portaal/API per omgeving: precies vier rijen (§6.3.11)."""

    __tablename__ = "portaal_api_omgeving"
    __table_args__ = (
        UniqueConstraint("portaal_api_id", "omgeving"),
        CheckConstraint(OMGEVING_CHECK, name="omgeving"),
    )

    portaal_api_id: Mapped[int] = mapped_column(ForeignKey("portaal_api.id", ondelete="CASCADE"))
    omgeving: Mapped[str] = _omgeving()
    endpoint_fe: Mapped[str | None] = mapped_column(String(255))
    endpoint_be: Mapped[str | None] = mapped_column(String(255))
    # DR-013: alleen gevuld bij een niet-backend-context.
    endpoint_extern_koppelvlak: Mapped[str | None] = mapped_column(String(255))
