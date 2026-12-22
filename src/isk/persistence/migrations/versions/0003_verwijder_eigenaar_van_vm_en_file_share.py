"""VM en File Share hebben geen eigenaar-product meer (stap 1.4, PRD 1.12).

Producten worden op een VM gehost; geen enkel product is eigenaar. De koppelingen in
`product_vm` en `product_file_share` leggen het gebruik al volledig vast.

SQLite bouwt beide tabellen opnieuw op. Daarbij gaan een CHECK en de collatie van
`file_share.file_share` verloren als ze hier niet opnieuw worden opgegeven.

Revisie: 0003
Vorige: 0002
"""

from collections.abc import Sequence
from typing import Any

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

KOLOM = "eigenaar_product_id"
KOPPELINGEN = {"vm": ("product_vm", "vm_id"), "file_share": ("product_file_share", "file_share_id")}


def _opbouw(tabel: str) -> dict[str, Any]:
    """Wat de reflectie van SQLite niet teruggeeft en dus expliciet mee moet."""
    if tabel == "vm":
        check = sa.CheckConstraint("omgeving IN ('O', 'T', 'A', 'P')", name=op.f("ck_vm_omgeving"))
        return {"table_args": (check,)}
    naam = sa.Column("file_share", sa.String(length=260, collation="NOCASE"), nullable=False)
    return {"reflect_args": (naam,)}


def upgrade() -> None:
    """Voer de migratie uit."""
    for tabel in KOPPELINGEN:
        with op.batch_alter_table(tabel, **_opbouw(tabel)) as batch_op:
            batch_op.drop_index(op.f(f"ix_{tabel}_{KOLOM}"))
            batch_op.drop_constraint(op.f(f"fk_{tabel}_{KOLOM}_product"), type_="foreignkey")
            batch_op.drop_column(KOLOM)


def downgrade() -> None:
    """Draai de migratie terug; het langst gekoppelde product wordt weer eigenaar."""
    for tabel, (koppeling, sleutel) in KOPPELINGEN.items():
        op.add_column(tabel, sa.Column(KOLOM, sa.Integer(), nullable=True))
        op.execute(
            f"UPDATE {tabel} SET {KOLOM} = (SELECT k.product_id FROM {koppeling} k "
            f"WHERE k.{sleutel} = {tabel}.id ORDER BY k.gekoppeld_op, k.product_id LIMIT 1)"
        )
        with op.batch_alter_table(tabel, **_opbouw(tabel)) as batch_op:
            batch_op.alter_column(KOLOM, existing_type=sa.Integer(), nullable=False)
            batch_op.create_foreign_key(
                op.f(f"fk_{tabel}_{KOLOM}_product"), "product", [KOLOM], ["id"]
            )
            batch_op.create_index(op.f(f"ix_{tabel}_{KOLOM}"), [KOLOM], unique=False)
