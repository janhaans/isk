"""Koppeling product ↔ File Share krijgt `gekoppeld_op` en `gekoppeld_door` (stap 1.4).

FR-103 draagt het eigenaarschap van een VM of File Share over aan het product dat hem het langst
gebruikt (vroegste `gekoppeld_op`). `product_vm` had die kolom al, `product_file_share` niet.
Bestaande koppelingen krijgen het aanmaakmoment van de File Share.

Revisie: 0002
Vorige: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

FK_NAAM = "fk_product_file_share_gekoppeld_door_gebruiker"


def upgrade() -> None:
    """Voer de migratie uit."""
    op.add_column("product_file_share", sa.Column("gekoppeld_op", sa.DateTime(), nullable=True))
    op.execute(
        "UPDATE product_file_share SET gekoppeld_op = "
        "(SELECT aangemaakt_op FROM file_share WHERE id = file_share_id)"
    )
    with op.batch_alter_table("product_file_share") as batch_op:
        batch_op.alter_column("gekoppeld_op", existing_type=sa.DateTime(), nullable=False)
        batch_op.add_column(sa.Column("gekoppeld_door", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(FK_NAAM, "gebruiker", ["gekoppeld_door"], ["id"])


def downgrade() -> None:
    """Draai de migratie terug."""
    with op.batch_alter_table("product_file_share") as batch_op:
        batch_op.drop_constraint(FK_NAAM, type_="foreignkey")
        batch_op.drop_column("gekoppeld_door")
        batch_op.drop_column("gekoppeld_op")
