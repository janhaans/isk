"""Type_LB, AG_listener_naam en de database van een AG mogen leeg zijn (DR-017, DR-028, FR-030).

Type_LB is leeg zolang het product geen Tenant_AP heeft, AG_listener_naam bij een overschreven
omgeving zonder conventie, en een AG met handmatige gegevens blijft staan als haar database
verdwijnt. Terugdraaien lukt alleen als geen van deze velden leeg is.

Revisie: 0005
Vorige: 0004
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OMGEVING = "omgeving IN ('O', 'T', 'A', 'P')"
POORT = "ag_listener_poort BETWEEN 1 AND 65535"


def _check(naam: str, voorwaarde: str) -> sa.CheckConstraint:
    # De reflectie van SQLite geeft een CHECK niet terug; zonder opgave gaat hij verloren.
    return sa.CheckConstraint(voorwaarde, name=op.f(naam))


def _leeg_toegestaan(toegestaan: bool) -> None:
    lb = (_check("ck_loadbalancer_omgeving", OMGEVING),)
    with op.batch_alter_table("loadbalancer", table_args=lb) as batch_op:
        batch_op.alter_column("type_lb_id", existing_type=sa.Integer(), nullable=toegestaan)
    ag = (
        _check("ck_availability_group_omgeving", OMGEVING),
        _check("ck_availability_group_ag_listener_poort", POORT),
    )
    with op.batch_alter_table("availability_group", table_args=ag) as batch_op:
        batch_op.alter_column("database_id", existing_type=sa.Integer(), nullable=toegestaan)
        batch_op.alter_column(
            "ag_listener_naam", existing_type=sa.String(length=128), nullable=toegestaan
        )


def upgrade() -> None:
    """Voer de migratie uit."""
    _leeg_toegestaan(True)


def downgrade() -> None:
    """Draai de migratie terug."""
    _leeg_toegestaan(False)
