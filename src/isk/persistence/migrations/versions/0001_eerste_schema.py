"""Eerste schema: alle tabellen uit PRD §6 en §8 (stap 1.2).

Naast de tabellen legt deze migratie drie triggers vast:

- FR-002: bij elk nieuw product ontstaat in dezelfde transactie de ISK, en een ISK kan niet
  los van een bestaand product worden verwijderd (wel samen met het product, via cascade);
- ADR-007: versies van naamgevingsregels zijn onveranderlijk (geen UPDATE of DELETE);
- FR-085: een regelversie in de regelset van een product hoort bij de regel van die rij.

Revisie: 0001
Vorige: geen
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


TRIGGERS = {
    "trg_product_maakt_isk": """
        CREATE TRIGGER trg_product_maakt_isk AFTER INSERT ON product
        BEGIN
            INSERT INTO isk (product_id, laatste_hoofdversie, laatste_subversie,
                             aangemaakt_op, gewijzigd_op, gewijzigd_door)
            VALUES (NEW.id, 0, 0, NEW.aangemaakt_op, NEW.aangemaakt_op, NEW.gewijzigd_door);
        END
    """,
    "trg_isk_niet_zonder_product": """
        CREATE TRIGGER trg_isk_niet_zonder_product BEFORE DELETE ON isk
        WHEN EXISTS (SELECT 1 FROM product WHERE id = OLD.product_id)
        BEGIN
            SELECT RAISE(ABORT, 'FR-002: een ISK wordt alleen samen met het product verwijderd');
        END
    """,
    "trg_regelversie_geen_update": """
        CREATE TRIGGER trg_regelversie_geen_update BEFORE UPDATE ON naamgevingsregel_versie
        BEGIN
            SELECT RAISE(ABORT, 'ADR-007: een versie van een naamgevingsregel is onveranderlijk');
        END
    """,
    "trg_regelversie_geen_delete": """
        CREATE TRIGGER trg_regelversie_geen_delete BEFORE DELETE ON naamgevingsregel_versie
        BEGIN
            SELECT RAISE(ABORT, 'ADR-007: een versie van een naamgevingsregel is onveranderlijk');
        END
    """,
    "trg_product_regelversie_hoort_bij_regel": """
        CREATE TRIGGER trg_product_regelversie_hoort_bij_regel
        BEFORE INSERT ON product_regelversie
        WHEN (SELECT naamgevingsregel_id FROM naamgevingsregel_versie
              WHERE id = NEW.naamgevingsregel_versie_id) IS NOT NEW.naamgevingsregel_id
        BEGIN
            SELECT RAISE(ABORT, 'FR-085: de versie hoort niet bij deze naamgevingsregel');
        END
    """,
}
"""Triggers die regels uit het PRD in de database afdwingen (zie de moduledocstring)."""


def upgrade() -> None:
    """Voer de migratie uit."""
    op.create_table(
        "gebruiker",
        sa.Column("gebruikersnaam", sa.String(length=100, collation="NOCASE"), nullable=False),
        sa.Column("weergavenaam", sa.String(length=200), nullable=False),
        sa.Column("rol", sa.String(length=20), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("laatst_gezien_op", sa.DateTime(), nullable=True),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "rol IN ('Lezer', 'Invoerder', 'Beheerder')", name=op.f("ck_gebruiker_rol")
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_gebruiker_gewijzigd_door_gebruiker")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gebruiker")),
        sa.UniqueConstraint("gebruikersnaam", name=op.f("uq_gebruiker_gebruikersnaam")),
    )
    op.create_table(
        "audit_log",
        sa.Column("tijdstip", sa.DateTime(), nullable=False),
        sa.Column("gebruiker_id", sa.Integer(), nullable=False),
        sa.Column("actie", sa.String(length=20), nullable=False),
        sa.Column("automatisch", sa.Boolean(), nullable=False),
        sa.Column("entiteit_type", sa.String(length=50), nullable=False),
        sa.Column("entiteit_id", sa.Integer(), nullable=True),
        sa.Column("entiteit_label", sa.String(length=300), nullable=True),
        sa.Column("product_id", sa.Integer(), nullable=True),
        sa.Column("product_code", sa.String(length=15), nullable=True),
        sa.Column("veld", sa.String(length=50), nullable=True),
        sa.Column("oude_waarde", sa.Text(), nullable=True),
        sa.Column("nieuwe_waarde", sa.Text(), nullable=True),
        sa.Column("correlatie_id", sa.String(length=36), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "actie IN ('aanmaken', 'wijzigen', 'verwijderen')", name=op.f("ck_audit_log_actie")
        ),
        sa.ForeignKeyConstraint(
            ["gebruiker_id"], ["gebruiker.id"], name=op.f("fk_audit_log_gebruiker_id_gebruiker")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_log")),
    )
    with op.batch_alter_table("audit_log", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_audit_log_correlatie_id"), ["correlatie_id"], unique=False
        )
        batch_op.create_index(batch_op.f("ix_audit_log_product_id"), ["product_id"], unique=False)

    op.create_table(
        "authenticatiemiddel",
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_authenticatiemiddel_gewijzigd_door_gebruiker"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_authenticatiemiddel")),
        sa.UniqueConstraint("code", name=op.f("uq_authenticatiemiddel_code")),
    )
    op.create_table(
        "context",
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("alleen_backend", sa.Boolean(), nullable=False),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_context_gewijzigd_door_gebruiker")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_context")),
        sa.UniqueConstraint("code", name=op.f("uq_context_code")),
    )
    op.create_table(
        "kavel",
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("productkavel", sa.Boolean(), nullable=False),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_kavel_gewijzigd_door_gebruiker")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_kavel")),
        sa.UniqueConstraint("code", name=op.f("uq_kavel_code")),
    )
    op.create_table(
        "keuzelijst_waarde",
        sa.Column("lijst", sa.String(length=30), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("standaard", sa.Boolean(), nullable=False),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_keuzelijst_waarde_gewijzigd_door_gebruiker"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_keuzelijst_waarde")),
        sa.UniqueConstraint("lijst", "code", name=op.f("uq_keuzelijst_waarde_lijst_code")),
    )
    op.create_table(
        "kubernetes_cluster",
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("naam", sa.String(length=100), nullable=False),
        sa.Column("url_api_server", sa.String(length=255), nullable=False),
        sa.Column("is_placeholder", sa.Boolean(), nullable=False),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_kubernetes_cluster_gewijzigd_door_gebruiker"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_kubernetes_cluster")),
        sa.UniqueConstraint("code", name=op.f("uq_kubernetes_cluster_code")),
    )
    op.create_table(
        "naamgevingsregel",
        sa.Column("code", sa.String(length=10), nullable=False),
        sa.Column("soort", sa.String(length=20), nullable=False),
        sa.Column("omschrijving", sa.String(length=200), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "soort IN ('conventie', 'koppeltabel')", name=op.f("ck_naamgevingsregel_soort")
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_naamgevingsregel_gewijzigd_door_gebruiker"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_naamgevingsregel")),
        sa.UniqueConstraint("code", name=op.f("uq_naamgevingsregel_code")),
    )
    op.create_table(
        "os",
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_os_gewijzigd_door_gebruiker")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_os")),
        sa.UniqueConstraint("code", name=op.f("uq_os_code")),
    )
    op.create_table(
        "tier",
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("loadbalancer_mogelijk", sa.Boolean(), nullable=False),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_tier_gewijzigd_door_gebruiker")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tier")),
        sa.UniqueConstraint("code", name=op.f("uq_tier_code")),
    )
    op.create_table(
        "veldstatus",
        sa.Column("entiteit_type", sa.String(length=50), nullable=False),
        sa.Column("entiteit_id", sa.Integer(), nullable=False),
        sa.Column("veldnaam", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("afgeleide_waarde", sa.Text(), nullable=True),
        sa.Column("afgeleide_waarde_bij_overschrijving", sa.Text(), nullable=True),
        sa.Column("waarde_bron", sa.String(length=50), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "status IN ('automatisch', 'overschreven', 'voorstel_overgenomen')",
            name=op.f("ck_veldstatus_status"),
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_veldstatus_gewijzigd_door_gebruiker"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_veldstatus")),
        sa.UniqueConstraint(
            "entiteit_type",
            "entiteit_id",
            "veldnaam",
            name=op.f("uq_veldstatus_entiteit_type_entiteit_id_veldnaam"),
        ),
    )
    op.create_table(
        "kubernetes_cluster_omgeving",
        sa.Column("kubernetes_cluster_id", sa.Integer(), nullable=False),
        sa.Column("omgeving", sa.String(length=1), nullable=False),
        sa.CheckConstraint(
            "omgeving IN ('O', 'T', 'A', 'P')", name=op.f("ck_kubernetes_cluster_omgeving_omgeving")
        ),
        sa.ForeignKeyConstraint(
            ["kubernetes_cluster_id"],
            ["kubernetes_cluster.id"],
            name=op.f("fk_kubernetes_cluster_omgeving_kubernetes_cluster_id_kubernetes_cluster"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "kubernetes_cluster_id", "omgeving", name=op.f("pk_kubernetes_cluster_omgeving")
        ),
    )
    op.create_table(
        "naamgevingsregel_versie",
        sa.Column("naamgevingsregel_id", sa.Integer(), nullable=False),
        sa.Column("versie", sa.Integer(), nullable=False),
        sa.Column("definitie_json", sa.Text(), nullable=False),
        sa.Column("toelichting", sa.Text(), nullable=True),
        sa.Column("aangemaakt_door", sa.Integer(), nullable=True),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["aangemaakt_door"],
            ["gebruiker.id"],
            name=op.f("fk_naamgevingsregel_versie_aangemaakt_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["naamgevingsregel_id"],
            ["naamgevingsregel.id"],
            name=op.f("fk_naamgevingsregel_versie_naamgevingsregel_id_naamgevingsregel"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_naamgevingsregel_versie")),
        sa.UniqueConstraint(
            "naamgevingsregel_id",
            "versie",
            name=op.f("uq_naamgevingsregel_versie_naamgevingsregel_id_versie"),
        ),
    )
    op.create_table(
        "os_versie",
        sa.Column("os_id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_os_versie_gewijzigd_door_gebruiker")
        ),
        sa.ForeignKeyConstraint(["os_id"], ["os.id"], name=op.f("fk_os_versie_os_id_os")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_os_versie")),
        sa.UniqueConstraint("os_id", "code", name=op.f("uq_os_versie_os_id_code")),
    )
    op.create_table(
        "platform",
        sa.Column("code", sa.String(length=10), nullable=False),
        sa.Column("omschrijving", sa.String(length=100), nullable=False),
        sa.Column("os_id", sa.Integer(), nullable=True),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_platform_gewijzigd_door_gebruiker")
        ),
        sa.ForeignKeyConstraint(["os_id"], ["os.id"], name=op.f("fk_platform_os_id_os")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_platform")),
        sa.UniqueConstraint("code", name=op.f("uq_platform_code")),
    )
    op.create_table(
        "rdbms",
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("os_id", sa.Integer(), nullable=False),
        sa.Column("cluster_type", sa.String(length=10), nullable=False),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint("cluster_type IN ('AG', 'INNODB')", name=op.f("ck_rdbms_cluster_type")),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_rdbms_gewijzigd_door_gebruiker")
        ),
        sa.ForeignKeyConstraint(["os_id"], ["os.id"], name=op.f("fk_rdbms_os_id_os")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rdbms")),
        sa.UniqueConstraint("code", name=op.f("uq_rdbms_code")),
    )
    op.create_table(
        "serverrol",
        sa.Column("alias", sa.String(length=3), nullable=False),
        sa.Column("rol", sa.String(length=100), nullable=False),
        sa.Column("tier_id", sa.Integer(), nullable=True),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_serverrol_gewijzigd_door_gebruiker")
        ),
        sa.ForeignKeyConstraint(["tier_id"], ["tier.id"], name=op.f("fk_serverrol_tier_id_tier")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_serverrol")),
        sa.UniqueConstraint("alias", name=op.f("uq_serverrol_alias")),
    )
    op.create_table(
        "tenant",
        sa.Column("tenant_id", sa.String(length=20), nullable=False),
        sa.Column("naam", sa.String(length=100), nullable=False),
        sa.Column("soort", sa.String(length=20), nullable=False),
        sa.Column("beheer_id", sa.Integer(), nullable=False),
        sa.Column("edge_type_lb_id", sa.Integer(), nullable=True),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "soort IN ('LANDINGZONE', 'GREENFIELD', 'OT')", name=op.f("ck_tenant_soort")
        ),
        sa.ForeignKeyConstraint(
            ["beheer_id"],
            ["keuzelijst_waarde.id"],
            name=op.f("fk_tenant_beheer_id_keuzelijst_waarde"),
        ),
        sa.ForeignKeyConstraint(
            ["edge_type_lb_id"],
            ["keuzelijst_waarde.id"],
            name=op.f("fk_tenant_edge_type_lb_id_keuzelijst_waarde"),
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_tenant_gewijzigd_door_gebruiker")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_tenant")),
        sa.UniqueConstraint("edge_type_lb_id", name=op.f("uq_tenant_edge_type_lb_id")),
        sa.UniqueConstraint("tenant_id", name=op.f("uq_tenant_tenant_id")),
    )
    op.create_table(
        "kavel_tenant",
        sa.Column("kavel_id", sa.Integer(), nullable=False),
        sa.Column("tenant_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["kavel_id"],
            ["kavel.id"],
            name=op.f("fk_kavel_tenant_kavel_id_kavel"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id"],
            ["tenant.id"],
            name=op.f("fk_kavel_tenant_tenant_id_tenant"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("kavel_id", "tenant_id", name=op.f("pk_kavel_tenant")),
    )
    op.create_table(
        "product",
        sa.Column("productnaam", sa.String(length=200), nullable=False),
        sa.Column("product_code", sa.String(length=15), nullable=False),
        sa.Column("kavel_id", sa.Integer(), nullable=False),
        sa.Column("tenant_ap_id", sa.Integer(), nullable=True),
        sa.Column("tenant_ot_id", sa.Integer(), nullable=True),
        sa.Column("kubernetes_cluster_ota_id", sa.Integer(), nullable=True),
        sa.Column("kubernetes_cluster_p_id", sa.Integer(), nullable=True),
        sa.Column("versie_teller", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_door", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["aangemaakt_door"], ["gebruiker.id"], name=op.f("fk_product_aangemaakt_door_gebruiker")
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_product_gewijzigd_door_gebruiker")
        ),
        sa.ForeignKeyConstraint(["kavel_id"], ["kavel.id"], name=op.f("fk_product_kavel_id_kavel")),
        sa.ForeignKeyConstraint(
            ["kubernetes_cluster_ota_id"],
            ["kubernetes_cluster.id"],
            name=op.f("fk_product_kubernetes_cluster_ota_id_kubernetes_cluster"),
        ),
        sa.ForeignKeyConstraint(
            ["kubernetes_cluster_p_id"],
            ["kubernetes_cluster.id"],
            name=op.f("fk_product_kubernetes_cluster_p_id_kubernetes_cluster"),
        ),
        sa.ForeignKeyConstraint(
            ["tenant_ap_id"], ["tenant.id"], name=op.f("fk_product_tenant_ap_id_tenant")
        ),
        sa.ForeignKeyConstraint(
            ["tenant_ot_id"], ["tenant.id"], name=op.f("fk_product_tenant_ot_id_tenant")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_product")),
        sa.UniqueConstraint("product_code", name=op.f("uq_product_product_code")),
    )
    op.create_table(
        "rdbms_licentie",
        sa.Column("rdbms_id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("standaard", sa.Boolean(), nullable=False),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_rdbms_licentie_gewijzigd_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["rdbms_id"], ["rdbms.id"], name=op.f("fk_rdbms_licentie_rdbms_id_rdbms")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rdbms_licentie")),
        sa.UniqueConstraint("rdbms_id", "code", name=op.f("uq_rdbms_licentie_rdbms_id_code")),
    )
    op.create_table(
        "rdbms_versie",
        sa.Column("rdbms_id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("label", sa.String(length=100), nullable=False),
        sa.Column("volgorde", sa.Integer(), nullable=False),
        sa.Column("actief", sa.Boolean(), nullable=False),
        sa.Column("systeemwaarde", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_rdbms_versie_gewijzigd_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["rdbms_id"], ["rdbms.id"], name=op.f("fk_rdbms_versie_rdbms_id_rdbms")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rdbms_versie")),
        sa.UniqueConstraint("rdbms_id", "code", name=op.f("uq_rdbms_versie_rdbms_id_code")),
    )
    op.create_table(
        "file_share",
        sa.Column("file_share", sa.String(length=260, collation="NOCASE"), nullable=False),
        sa.Column("eigenaar_product_id", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["eigenaar_product_id"],
            ["product.id"],
            name=op.f("fk_file_share_eigenaar_product_id_product"),
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_file_share_gewijzigd_door_gebruiker"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_file_share")),
        sa.UniqueConstraint("file_share", name=op.f("uq_file_share_file_share")),
    )
    with op.batch_alter_table("file_share", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_file_share_eigenaar_product_id"), ["eigenaar_product_id"], unique=False
        )

    op.create_table(
        "innodb_cluster",
        sa.Column("omgeving", sa.String(length=1), nullable=False),
        sa.Column("afleidingssleutel", sa.String(length=50), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "omgeving IN ('O', 'T', 'A', 'P')", name=op.f("ck_innodb_cluster_omgeving")
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_innodb_cluster_gewijzigd_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_innodb_cluster_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_innodb_cluster")),
        sa.UniqueConstraint(
            "product_id",
            "afleidingssleutel",
            name=op.f("uq_innodb_cluster_product_id_afleidingssleutel"),
        ),
    )
    with op.batch_alter_table("innodb_cluster", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_innodb_cluster_product_id"), ["product_id"], unique=False
        )

    op.create_table(
        "isk",
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("laatste_hoofdversie", sa.Integer(), nullable=False),
        sa.Column("laatste_subversie", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_isk_gewijzigd_door_gebruiker")
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_isk_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_isk")),
        sa.UniqueConstraint("product_id", name=op.f("uq_isk_product_id")),
    )
    op.create_table(
        "kubernetes_deployment",
        sa.Column("kubernetes_cluster_id", sa.Integer(), nullable=False),
        sa.Column("url_api_server", sa.String(length=255), nullable=False),
        sa.Column("omgeving", sa.String(length=1), nullable=False),
        sa.Column("afleidingssleutel", sa.String(length=50), nullable=False),
        sa.Column("namespace", sa.String(length=63), nullable=False),
        sa.Column("kubernetes_manifests", sa.String(length=500), nullable=True),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "omgeving IN ('O', 'T', 'A', 'P')", name=op.f("ck_kubernetes_deployment_omgeving")
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_kubernetes_deployment_gewijzigd_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["kubernetes_cluster_id"],
            ["kubernetes_cluster.id"],
            name=op.f("fk_kubernetes_deployment_kubernetes_cluster_id_kubernetes_cluster"),
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_kubernetes_deployment_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_kubernetes_deployment")),
        sa.UniqueConstraint(
            "product_id",
            "afleidingssleutel",
            name=op.f("uq_kubernetes_deployment_product_id_afleidingssleutel"),
        ),
    )
    with op.batch_alter_table("kubernetes_deployment", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_kubernetes_deployment_product_id"), ["product_id"], unique=False
        )

    op.create_table(
        "loadbalancer",
        sa.Column("lb_vip_naam", sa.String(length=100), nullable=False),
        sa.Column("lb_vip", sa.String(length=45), nullable=True),
        sa.Column("type_lb_id", sa.Integer(), nullable=False),
        sa.Column("tier_id", sa.Integer(), nullable=False),
        sa.Column("omgeving", sa.String(length=1), nullable=False),
        sa.Column("afleidingssleutel", sa.String(length=50), nullable=False),
        sa.Column("beheer_id", sa.Integer(), nullable=False),
        sa.Column("server_poort_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "omgeving IN ('O', 'T', 'A', 'P')", name=op.f("ck_loadbalancer_omgeving")
        ),
        sa.ForeignKeyConstraint(
            ["beheer_id"],
            ["keuzelijst_waarde.id"],
            name=op.f("fk_loadbalancer_beheer_id_keuzelijst_waarde"),
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_loadbalancer_gewijzigd_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_loadbalancer_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["server_poort_id"],
            ["keuzelijst_waarde.id"],
            name=op.f("fk_loadbalancer_server_poort_id_keuzelijst_waarde"),
        ),
        sa.ForeignKeyConstraint(
            ["tier_id"], ["tier.id"], name=op.f("fk_loadbalancer_tier_id_tier")
        ),
        sa.ForeignKeyConstraint(
            ["type_lb_id"],
            ["keuzelijst_waarde.id"],
            name=op.f("fk_loadbalancer_type_lb_id_keuzelijst_waarde"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_loadbalancer")),
        sa.UniqueConstraint(
            "product_id",
            "afleidingssleutel",
            name=op.f("uq_loadbalancer_product_id_afleidingssleutel"),
        ),
    )
    with op.batch_alter_table("loadbalancer", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_loadbalancer_product_id"), ["product_id"], unique=False
        )

    op.create_table(
        "portaal_api",
        sa.Column("naam", sa.String(length=200), nullable=False),
        sa.Column("context_id", sa.Integer(), nullable=False),
        sa.Column("portaal_type_id", sa.Integer(), nullable=False),
        sa.Column("endpoint_extern_koppelvlak", sa.String(length=255), nullable=True),
        sa.Column("poort_extern_koppelvlak", sa.Integer(), nullable=True),
        sa.Column("jwt_authenticatie_id", sa.Integer(), nullable=True),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "poort_extern_koppelvlak BETWEEN 1 AND 65535",
            name=op.f("ck_portaal_api_poort_extern_koppelvlak"),
        ),
        sa.ForeignKeyConstraint(
            ["context_id"], ["context.id"], name=op.f("fk_portaal_api_context_id_context")
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_portaal_api_gewijzigd_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["jwt_authenticatie_id"],
            ["keuzelijst_waarde.id"],
            name=op.f("fk_portaal_api_jwt_authenticatie_id_keuzelijst_waarde"),
        ),
        sa.ForeignKeyConstraint(
            ["portaal_type_id"],
            ["keuzelijst_waarde.id"],
            name=op.f("fk_portaal_api_portaal_type_id_keuzelijst_waarde"),
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_portaal_api_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_portaal_api")),
        sa.UniqueConstraint("product_id", "naam", name=op.f("uq_portaal_api_product_id_naam")),
    )
    with op.batch_alter_table("portaal_api", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_portaal_api_product_id"), ["product_id"], unique=False)

    op.create_table(
        "product_regelversie",
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("naamgevingsregel_id", sa.Integer(), nullable=False),
        sa.Column("naamgevingsregel_versie_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["naamgevingsregel_id"],
            ["naamgevingsregel.id"],
            name=op.f("fk_product_regelversie_naamgevingsregel_id_naamgevingsregel"),
        ),
        sa.ForeignKeyConstraint(
            ["naamgevingsregel_versie_id"],
            ["naamgevingsregel_versie.id"],
            name=op.f("fk_product_regelversie_naamgevingsregel_versie_id_naamgevingsregel_versie"),
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_product_regelversie_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "product_id", "naamgevingsregel_id", name=op.f("pk_product_regelversie")
        ),
    )
    op.create_table(
        "vm",
        sa.Column("server_naam", sa.String(length=30), nullable=False),
        sa.Column("tier_id", sa.Integer(), nullable=True),
        sa.Column("omgeving", sa.String(length=1), nullable=False),
        sa.Column("tenant_id", sa.Integer(), nullable=True),
        sa.Column("beheer_id", sa.Integer(), nullable=True),
        sa.Column("vlan", sa.String(length=100), nullable=True),
        sa.Column("ip", sa.String(length=45), nullable=True),
        sa.Column("os_id", sa.Integer(), nullable=True),
        sa.Column("os_versie_id", sa.Integer(), nullable=True),
        sa.Column("ad_domain", sa.String(length=10), nullable=True),
        sa.Column("tier_block_storage_id", sa.Integer(), nullable=False),
        sa.Column("dfw_tag", sa.String(length=100), nullable=True),
        sa.Column("eigenaar_product_id", sa.Integer(), nullable=False),
        sa.Column("platform_id", sa.Integer(), nullable=True),
        sa.Column("alias", sa.String(length=3), nullable=True),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint("omgeving IN ('O', 'T', 'A', 'P')", name=op.f("ck_vm_omgeving")),
        sa.ForeignKeyConstraint(
            ["beheer_id"], ["keuzelijst_waarde.id"], name=op.f("fk_vm_beheer_id_keuzelijst_waarde")
        ),
        sa.ForeignKeyConstraint(
            ["eigenaar_product_id"], ["product.id"], name=op.f("fk_vm_eigenaar_product_id_product")
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_vm_gewijzigd_door_gebruiker")
        ),
        sa.ForeignKeyConstraint(["os_id"], ["os.id"], name=op.f("fk_vm_os_id_os")),
        sa.ForeignKeyConstraint(
            ["os_versie_id"], ["os_versie.id"], name=op.f("fk_vm_os_versie_id_os_versie")
        ),
        sa.ForeignKeyConstraint(
            ["platform_id"], ["platform.id"], name=op.f("fk_vm_platform_id_platform")
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenant.id"], name=op.f("fk_vm_tenant_id_tenant")),
        sa.ForeignKeyConstraint(
            ["tier_block_storage_id"],
            ["keuzelijst_waarde.id"],
            name=op.f("fk_vm_tier_block_storage_id_keuzelijst_waarde"),
        ),
        sa.ForeignKeyConstraint(["tier_id"], ["tier.id"], name=op.f("fk_vm_tier_id_tier")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vm")),
        sa.UniqueConstraint("server_naam", name=op.f("uq_vm_server_naam")),
    )
    with op.batch_alter_table("vm", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_vm_eigenaar_product_id"), ["eigenaar_product_id"], unique=False
        )

    op.create_table(
        "database",
        sa.Column("database_suffix", sa.String(length=20), nullable=True),
        sa.Column("database_naam", sa.String(length=128), nullable=True),
        sa.Column("database_rol_id", sa.Integer(), nullable=False),
        sa.Column("omgeving", sa.String(length=1), nullable=False),
        sa.Column("beheer_id", sa.Integer(), nullable=False),
        sa.Column("rdbms_id", sa.Integer(), nullable=False),
        sa.Column("rdbms_versie_id", sa.Integer(), nullable=True),
        sa.Column("rdbms_licentie_id", sa.Integer(), nullable=False),
        sa.Column("database_server_id", sa.Integer(), nullable=True),
        sa.Column("innodb_cluster_id", sa.Integer(), nullable=True),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint("omgeving IN ('O', 'T', 'A', 'P')", name=op.f("ck_database_omgeving")),
        sa.ForeignKeyConstraint(
            ["beheer_id"],
            ["keuzelijst_waarde.id"],
            name=op.f("fk_database_beheer_id_keuzelijst_waarde"),
        ),
        sa.ForeignKeyConstraint(
            ["database_rol_id"],
            ["keuzelijst_waarde.id"],
            name=op.f("fk_database_database_rol_id_keuzelijst_waarde"),
        ),
        sa.ForeignKeyConstraint(
            ["database_server_id"], ["vm.id"], name=op.f("fk_database_database_server_id_vm")
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"], ["gebruiker.id"], name=op.f("fk_database_gewijzigd_door_gebruiker")
        ),
        sa.ForeignKeyConstraint(
            ["innodb_cluster_id"],
            ["innodb_cluster.id"],
            name=op.f("fk_database_innodb_cluster_id_innodb_cluster"),
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_database_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["rdbms_id"], ["rdbms.id"], name=op.f("fk_database_rdbms_id_rdbms")
        ),
        sa.ForeignKeyConstraint(
            ["rdbms_licentie_id"],
            ["rdbms_licentie.id"],
            name=op.f("fk_database_rdbms_licentie_id_rdbms_licentie"),
        ),
        sa.ForeignKeyConstraint(
            ["rdbms_versie_id"],
            ["rdbms_versie.id"],
            name=op.f("fk_database_rdbms_versie_id_rdbms_versie"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_database")),
        sa.UniqueConstraint(
            "product_id",
            "omgeving",
            "database_naam",
            name=op.f("uq_database_product_id_omgeving_database_naam"),
        ),
    )
    with op.batch_alter_table("database", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_database_product_id"), ["product_id"], unique=False)

    op.create_table(
        "file_share_omgeving",
        sa.Column("file_share_id", sa.Integer(), nullable=False),
        sa.Column("omgeving", sa.String(length=1), nullable=False),
        sa.CheckConstraint(
            "omgeving IN ('O', 'T', 'A', 'P')", name=op.f("ck_file_share_omgeving_omgeving")
        ),
        sa.ForeignKeyConstraint(
            ["file_share_id"],
            ["file_share.id"],
            name=op.f("fk_file_share_omgeving_file_share_id_file_share"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("file_share_id", "omgeving", name=op.f("pk_file_share_omgeving")),
    )
    op.create_table(
        "innodb_cluster_member",
        sa.Column("innodb_cluster_id", sa.Integer(), nullable=False),
        sa.Column("vm_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["innodb_cluster_id"],
            ["innodb_cluster.id"],
            name=op.f("fk_innodb_cluster_member_innodb_cluster_id_innodb_cluster"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["vm_id"], ["vm.id"], name=op.f("fk_innodb_cluster_member_vm_id_vm")
        ),
        sa.PrimaryKeyConstraint(
            "innodb_cluster_id", "vm_id", name=op.f("pk_innodb_cluster_member")
        ),
    )
    op.create_table(
        "isk_versie",
        sa.Column("isk_id", sa.Integer(), nullable=False),
        sa.Column("versienummer", sa.String(length=10), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("gepubliceerd_op", sa.DateTime(), nullable=False),
        sa.Column("auteur", sa.Integer(), nullable=False),
        sa.Column("omschrijving", sa.String(length=500), nullable=False),
        sa.Column("snapshot_json", sa.Text(), nullable=False),
        sa.Column("snapshot_schema_versie", sa.Integer(), nullable=False),
        sa.Column("regelset_json", sa.Text(), nullable=False),
        sa.Column("bevindingen_json", sa.Text(), nullable=False),
        sa.Column("bevestigde_waarschuwingen", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "status IN ('Concept', 'Definitief')", name=op.f("ck_isk_versie_status")
        ),
        sa.ForeignKeyConstraint(
            ["auteur"], ["gebruiker.id"], name=op.f("fk_isk_versie_auteur_gebruiker")
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_isk_versie_gewijzigd_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["isk_id"], ["isk.id"], name=op.f("fk_isk_versie_isk_id_isk"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_isk_versie")),
        sa.UniqueConstraint(
            "isk_id", "versienummer", name=op.f("uq_isk_versie_isk_id_versienummer")
        ),
    )
    op.create_table(
        "loadbalancer_server",
        sa.Column("loadbalancer_id", sa.Integer(), nullable=False),
        sa.Column("vm_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["loadbalancer_id"],
            ["loadbalancer.id"],
            name=op.f("fk_loadbalancer_server_loadbalancer_id_loadbalancer"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["vm_id"], ["vm.id"], name=op.f("fk_loadbalancer_server_vm_id_vm")),
        sa.PrimaryKeyConstraint("loadbalancer_id", "vm_id", name=op.f("pk_loadbalancer_server")),
    )
    op.create_table(
        "portaal_api_authenticatiemiddel",
        sa.Column("portaal_api_id", sa.Integer(), nullable=False),
        sa.Column("authenticatiemiddel_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["authenticatiemiddel_id"],
            ["authenticatiemiddel.id"],
            name=op.f(
                "fk_portaal_api_authenticatiemiddel_authenticatiemiddel_id_authenticatiemiddel"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["portaal_api_id"],
            ["portaal_api.id"],
            name=op.f("fk_portaal_api_authenticatiemiddel_portaal_api_id_portaal_api"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "portaal_api_id",
            "authenticatiemiddel_id",
            name=op.f("pk_portaal_api_authenticatiemiddel"),
        ),
    )
    op.create_table(
        "portaal_api_omgeving",
        sa.Column("portaal_api_id", sa.Integer(), nullable=False),
        sa.Column("omgeving", sa.String(length=1), nullable=False),
        sa.Column("endpoint_fe", sa.String(length=255), nullable=True),
        sa.Column("endpoint_be", sa.String(length=255), nullable=True),
        sa.Column("endpoint_extern_koppelvlak", sa.String(length=255), nullable=True),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "omgeving IN ('O', 'T', 'A', 'P')", name=op.f("ck_portaal_api_omgeving_omgeving")
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_portaal_api_omgeving_gewijzigd_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["portaal_api_id"],
            ["portaal_api.id"],
            name=op.f("fk_portaal_api_omgeving_portaal_api_id_portaal_api"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_portaal_api_omgeving")),
        sa.UniqueConstraint(
            "portaal_api_id",
            "omgeving",
            name=op.f("uq_portaal_api_omgeving_portaal_api_id_omgeving"),
        ),
    )
    op.create_table(
        "product_file_share",
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("file_share_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["file_share_id"],
            ["file_share.id"],
            name=op.f("fk_product_file_share_file_share_id_file_share"),
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_product_file_share_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("product_id", "file_share_id", name=op.f("pk_product_file_share")),
    )
    op.create_table(
        "product_vm",
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("vm_id", sa.Integer(), nullable=False),
        sa.Column("gekoppeld_op", sa.DateTime(), nullable=False),
        sa.Column("gekoppeld_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gekoppeld_door"],
            ["gebruiker.id"],
            name=op.f("fk_product_vm_gekoppeld_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_product_vm_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["vm_id"], ["vm.id"], name=op.f("fk_product_vm_vm_id_vm")),
        sa.PrimaryKeyConstraint("product_id", "vm_id", name=op.f("pk_product_vm")),
    )
    op.create_table(
        "availability_group",
        sa.Column("ag_naam", sa.String(length=128), nullable=False),
        sa.Column("omgeving", sa.String(length=1), nullable=False),
        sa.Column("database_id", sa.Integer(), nullable=False),
        sa.Column("afleidingssleutel", sa.String(length=50), nullable=False),
        sa.Column("ag_listener_naam", sa.String(length=128), nullable=False),
        sa.Column("ag_listener_vip", sa.String(length=45), nullable=True),
        sa.Column("ag_listener_poort", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "omgeving IN ('O', 'T', 'A', 'P')", name=op.f("ck_availability_group_omgeving")
        ),
        sa.CheckConstraint(
            "ag_listener_poort BETWEEN 1 AND 65535",
            name=op.f("ck_availability_group_ag_listener_poort"),
        ),
        sa.ForeignKeyConstraint(
            ["database_id"],
            ["database.id"],
            name=op.f("fk_availability_group_database_id_database"),
        ),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_availability_group_gewijzigd_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["product.id"],
            name=op.f("fk_availability_group_product_id_product"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_availability_group")),
        sa.UniqueConstraint("database_id", name=op.f("uq_availability_group_database_id")),
        sa.UniqueConstraint(
            "product_id",
            "afleidingssleutel",
            name=op.f("uq_availability_group_product_id_afleidingssleutel"),
        ),
    )
    with op.batch_alter_table("availability_group", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_availability_group_product_id"), ["product_id"], unique=False
        )

    op.create_table(
        "isk_versie_pdf",
        sa.Column("isk_versie_id", sa.Integer(), nullable=False),
        sa.Column("inhoud", sa.LargeBinary(), nullable=False),
        sa.Column("bestandsnaam", sa.String(length=100), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("grootte_bytes", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("aangemaakt_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_op", sa.DateTime(), nullable=False),
        sa.Column("gewijzigd_door", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["gewijzigd_door"],
            ["gebruiker.id"],
            name=op.f("fk_isk_versie_pdf_gewijzigd_door_gebruiker"),
        ),
        sa.ForeignKeyConstraint(
            ["isk_versie_id"],
            ["isk_versie.id"],
            name=op.f("fk_isk_versie_pdf_isk_versie_id_isk_versie"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_isk_versie_pdf")),
        sa.UniqueConstraint("isk_versie_id", name=op.f("uq_isk_versie_pdf_isk_versie_id")),
    )
    op.create_table(
        "ag_cluster_member",
        sa.Column("availability_group_id", sa.Integer(), nullable=False),
        sa.Column("vm_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["availability_group_id"],
            ["availability_group.id"],
            name=op.f("fk_ag_cluster_member_availability_group_id_availability_group"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["vm_id"], ["vm.id"], name=op.f("fk_ag_cluster_member_vm_id_vm")),
        sa.PrimaryKeyConstraint(
            "availability_group_id", "vm_id", name=op.f("pk_ag_cluster_member")
        ),
    )

    for ddl in TRIGGERS.values():
        op.execute(ddl)


def downgrade() -> None:
    """Draai de migratie terug."""
    for name in TRIGGERS:
        op.execute(f"DROP TRIGGER {name}")
    op.drop_table("ag_cluster_member")
    op.drop_table("isk_versie_pdf")
    with op.batch_alter_table("availability_group", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_availability_group_product_id"))

    op.drop_table("availability_group")
    op.drop_table("product_vm")
    op.drop_table("product_file_share")
    op.drop_table("portaal_api_omgeving")
    op.drop_table("portaal_api_authenticatiemiddel")
    op.drop_table("loadbalancer_server")
    op.drop_table("isk_versie")
    op.drop_table("innodb_cluster_member")
    op.drop_table("file_share_omgeving")
    with op.batch_alter_table("database", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_database_product_id"))

    op.drop_table("database")
    with op.batch_alter_table("vm", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_vm_eigenaar_product_id"))

    op.drop_table("vm")
    op.drop_table("product_regelversie")
    with op.batch_alter_table("portaal_api", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_portaal_api_product_id"))

    op.drop_table("portaal_api")
    with op.batch_alter_table("loadbalancer", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_loadbalancer_product_id"))

    op.drop_table("loadbalancer")
    with op.batch_alter_table("kubernetes_deployment", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_kubernetes_deployment_product_id"))

    op.drop_table("kubernetes_deployment")
    op.drop_table("isk")
    with op.batch_alter_table("innodb_cluster", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_innodb_cluster_product_id"))

    op.drop_table("innodb_cluster")
    with op.batch_alter_table("file_share", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_file_share_eigenaar_product_id"))

    op.drop_table("file_share")
    op.drop_table("rdbms_versie")
    op.drop_table("rdbms_licentie")
    op.drop_table("product")
    op.drop_table("kavel_tenant")
    op.drop_table("tenant")
    op.drop_table("serverrol")
    op.drop_table("rdbms")
    op.drop_table("platform")
    op.drop_table("os_versie")
    op.drop_table("naamgevingsregel_versie")
    op.drop_table("kubernetes_cluster_omgeving")
    op.drop_table("veldstatus")
    op.drop_table("tier")
    op.drop_table("os")
    op.drop_table("naamgevingsregel")
    op.drop_table("kubernetes_cluster")
    op.drop_table("keuzelijst_waarde")
    op.drop_table("kavel")
    op.drop_table("context")
    op.drop_table("authenticatiemiddel")
    with op.batch_alter_table("audit_log", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_audit_log_product_id"))
        batch_op.drop_index(batch_op.f("ix_audit_log_correlatie_id"))

    op.drop_table("audit_log")
    op.drop_table("gebruiker")
