"""NC-05: een eigen naam voor Rapportage-databases, `ADA_REPORTING_PRD` (PRD 1.24, DR-020).

Een bestaande database krijgt een nieuwe versie van NC-05; versies zijn onveranderlijk (ADR-007).
Producten zonder Rapportage-database gaan mee naar die versie: hun namen veranderen niet, want de
varianten voor OLTP zijn gelijk gebleven. Een product mét Rapportage-database houdt zijn regelset
(FR-085). Een lege database krijgt de conventie via de seed.

Revisie: 0006
Vorige: 0005
"""

import json
from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NIEUWE_VARIANTEN = [
    {
        "database_rol": "RAPPORTAGE",
        "suffix": False,
        "sjabloon": "{product_code}_REPORTING_{omgeving}",
    },
    {
        "database_rol": "RAPPORTAGE",
        "suffix": True,
        "sjabloon": "{product_code}_REPORTING_{suffix}_{omgeving}",
    },
]
TOELICHTING = "Rapportage-databases krijgen REPORTING in de naam (PRD 1.24)."
NIEUWSTE_VERSIE = """
    SELECT v.naamgevingsregel_id, v.versie, v.definitie_json
    FROM naamgevingsregel_versie v
    JOIN naamgevingsregel r ON r.id = v.naamgevingsregel_id
    WHERE r.code = 'NC-05'
    ORDER BY v.versie DESC
    LIMIT 1
"""
PRODUCTEN_BIJWERKEN = """
    UPDATE product_regelversie SET naamgevingsregel_versie_id = :versie_id
    WHERE naamgevingsregel_id = :regel_id AND product_id NOT IN (
        SELECT d.product_id FROM database d
        JOIN keuzelijst_waarde k ON k.id = d.database_rol_id
        WHERE k.code = 'RAPPORTAGE'
    )
"""
VERSIE = sa.table(
    "naamgevingsregel_versie",
    sa.column("id", sa.Integer),
    sa.column("naamgevingsregel_id", sa.Integer),
    sa.column("versie", sa.Integer),
    sa.column("definitie_json", sa.Text),
    sa.column("toelichting", sa.Text),
    sa.column("aangemaakt_op", sa.DateTime),
)


def upgrade() -> None:
    """Voer de migratie uit."""
    verbinding = op.get_bind()
    nieuwste = verbinding.execute(sa.text(NIEUWSTE_VERSIE)).one_or_none()
    if nieuwste is None:
        return
    regel_id, versie, tekst = nieuwste
    definitie = json.loads(tekst)
    if any("database_rol" in variant for variant in definitie["varianten"]):
        return
    definitie["varianten"] += NIEUWE_VARIANTEN
    verbinding.execute(
        VERSIE.insert().values(
            naamgevingsregel_id=regel_id,
            versie=versie + 1,
            definitie_json=json.dumps(definitie, ensure_ascii=False),
            toelichting=TOELICHTING,
            aangemaakt_op=datetime.now(UTC).replace(tzinfo=None),
        )
    )
    versie_id = verbinding.scalar(
        sa.select(VERSIE.c.id).where(
            VERSIE.c.naamgevingsregel_id == regel_id, VERSIE.c.versie == versie + 1
        )
    )
    verbinding.execute(sa.text(PRODUCTEN_BIJWERKEN), {"versie_id": versie_id, "regel_id": regel_id})


def downgrade() -> None:
    """Draai de migratie terug.

    De nieuwe versie blijft staan: versies worden nooit verwijderd (ADR-007). Een oudere
    applicatie negeert `database_rol` en kiest de eerste passende variant, dus de oude naam.
    """
