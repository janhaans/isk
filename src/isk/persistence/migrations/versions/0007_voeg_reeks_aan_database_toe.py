"""Een database hoort bij een reeks: dezelfde database in O, T, A en P (FR-048, PRD 1.26).

De reeks is een nummer binnen het product en is nodig om een database in alle omgevingen tegelijk
te verwijderen; de naam kan per omgeving afwijken en is daar niet geschikt voor. Bestaande
databases horen bij elkaar als rol, suffix en RDBMS gelijk zijn. Staan er in één omgeving meer van
zulke databases, dan telt de volgorde van toevoegen.

Revisie: 0007
Vorige: 0006
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

REEKS_VULLEN = """
    WITH genummerd AS (
        SELECT id, product_id, database_rol_id, rdbms_id,
               COALESCE(database_suffix, '') AS suffix,
               ROW_NUMBER() OVER (
                   PARTITION BY product_id, database_rol_id, rdbms_id,
                                COALESCE(database_suffix, ''), omgeving
                   ORDER BY id
               ) AS volgorde
        FROM database
    ), gegroepeerd AS (
        SELECT id, MIN(id) OVER (
            PARTITION BY product_id, database_rol_id, rdbms_id, suffix, volgorde
        ) AS reeks
        FROM genummerd
    )
    UPDATE database SET reeks = (SELECT g.reeks FROM gegroepeerd g WHERE g.id = database.id)
"""


def upgrade() -> None:
    """Voer de migratie uit."""
    op.add_column(
        "database", sa.Column("reeks", sa.Integer(), server_default=sa.text("0"), nullable=False)
    )
    op.execute(REEKS_VULLEN)


def downgrade() -> None:
    """Draai de migratie terug."""
    op.drop_column("database", "reeks")
