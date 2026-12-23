"""AD_domain bevat de volledige domeinnaam in plaats van de korte code (PRD 1.18, DR-009).

Afgeleide waarden worden omgezet met KT-03 uit de regelset van de producten op de VM, bijv.
`MSO` → `mso.mhsrijk.nl`. Een handmatige waarde blijft staan (AR-3); alleen de afgeleide waarde
die erbij is bewaard, verandert mee. Na het terugdraaien staan de korte codes er weer.

Revisie: 0004
Vorige: 0003
"""

import json
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

DOMEINTABELLEN = """
    SELECT k.vm_id, v.definitie_json
    FROM product_vm k
    JOIN product_regelversie p ON p.product_id = k.product_id
    JOIN naamgevingsregel_versie v ON v.id = p.naamgevingsregel_versie_id
    JOIN naamgevingsregel r ON r.id = v.naamgevingsregel_id AND r.code = 'KT-03'
    ORDER BY k.gekoppeld_op DESC, k.product_id DESC
"""
STATUSKOLOMMEN = ("afgeleide_waarde", "afgeleide_waarde_bij_overschrijving")


def _korte_code(domein: str) -> str:
    return domein.split(".", 1)[0].upper()


def _domeinen_per_vm() -> dict[int, set[str]]:
    """De domeinnamen per VM; bij gelijke korte codes telt het langst gekoppelde product."""
    per_vm: dict[int, dict[str, str]] = {}
    for vm_id, definitie in op.get_bind().execute(sa.text(DOMEINTABELLEN)):
        for rij in json.loads(definitie)["rijen"]:
            per_vm.setdefault(vm_id, {})[_korte_code(rij["domein"])] = rij["domein"]
    return {vm_id: set(codes.values()) for vm_id, codes in per_vm.items()}


def _vervang(vm_id: int, oud: str, nieuw: str) -> None:
    waarden = {"vm_id": vm_id, "oud": oud, "nieuw": nieuw}
    status = "entiteit_type = 'vm' AND entiteit_id = :vm_id AND veldnaam = 'ad_domain'"
    op.get_bind().execute(
        sa.text(
            "UPDATE vm SET ad_domain = :nieuw WHERE id = :vm_id AND ad_domain = :oud AND EXISTS "
            f"(SELECT 1 FROM veldstatus WHERE {status} AND status = 'automatisch')"
        ),
        waarden,
    )
    for kolom in STATUSKOLOMMEN:
        op.get_bind().execute(
            sa.text(f"UPDATE veldstatus SET {kolom} = :nieuw WHERE {status} AND {kolom} = :oud"),
            waarden,
        )


def _wijzig_lengte(oud: int, nieuw: int) -> None:
    # De reflectie van SQLite geeft de CHECK niet terug; zonder opgave gaat hij verloren.
    check = sa.CheckConstraint("omgeving IN ('O', 'T', 'A', 'P')", name=op.f("ck_vm_omgeving"))
    with op.batch_alter_table("vm", table_args=(check,)) as batch_op:
        batch_op.alter_column(
            "ad_domain",
            existing_type=sa.String(length=oud),
            type_=sa.String(length=nieuw),
            existing_nullable=True,
        )


def upgrade() -> None:
    """Voer de migratie uit."""
    _wijzig_lengte(10, 255)
    for vm_id, domeinen in _domeinen_per_vm().items():
        for domein in domeinen:
            _vervang(vm_id, _korte_code(domein), domein)


def downgrade() -> None:
    """Draai de migratie terug."""
    for vm_id, domeinen in _domeinen_per_vm().items():
        for domein in domeinen:
            _vervang(vm_id, domein, _korte_code(domein))
    _wijzig_lengte(255, 10)
