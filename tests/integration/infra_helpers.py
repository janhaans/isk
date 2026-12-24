"""Hulpfuncties voor de tests van databases, clusters en loadbalancers."""

from tests.integration.vm_helpers import Fabriek, teller, vm

from isk.domain.codes import Omgeving
from isk.services.context import Actor
from isk.services.databases import add_databases, update_database
from isk.services.derived_objects import InfraPage, InfraRow, infra_page, update_object
from isk.services.infra_forms import InfraInvoer

MSSQL = {"database_rol": "OLTP", "rdbms": "MSSQL", "rdbms_versie": "2022"}
MYSQL = {"database_rol": "OLTP", "rdbms": "MYSQL", "rdbms_versie": "8.4"}


def database(
    factory: Fabriek, actor: Actor, code: str, **velden: str | tuple[str, ...] | None
) -> tuple[str, ...]:
    """Voeg een MSSQL OLTP-database toe in alle vier de omgevingen; een tuple is een lijstveld."""
    lijsten = {k: v for k, v in velden.items() if isinstance(v, tuple)}
    waarden = {k: v for k, v in velden.items() if not isinstance(v, tuple)}
    invoer = InfraInvoer({**MSSQL, **waarden}, lijsten)
    return add_databases(factory, actor, code, invoer, versie_teller=teller(factory, code))


def wijzig_database(
    factory: Fabriek, actor: Actor, code: str, database_id: int, **velden: str | None
) -> None:
    invoer = InfraInvoer({**MSSQL, **velden})
    update_database(factory, actor, code, database_id, invoer, versie_teller=teller(factory, code))


def pagina(factory: Fabriek, code: str, omgeving: str = "P") -> InfraPage:
    """Het tabblad, met alleen de databases en clusters van één omgeving."""
    return infra_page(factory, code, Omgeving(omgeving))


def lb(factory: Fabriek, code: str, naam: str) -> InfraRow:
    return next(r for r in pagina(factory, code).loadbalancers if r.obj.naam == naam)


def lb_namen(factory: Fabriek, code: str) -> list[str]:
    return [r.obj.naam for r in pagina(factory, code).loadbalancers]


def wijzig_object(
    factory: Fabriek, actor: Actor, code: str, rij: InfraRow, **velden: str | tuple[str, ...] | None
) -> None:
    """Wijzig een afgeleid object; niet genoemde lijsten en databases blijven zoals ze zijn."""
    ids = _databases(factory, code, rij)
    lijsten: dict[str, tuple[str, ...]] = {"databases": ids}
    for veld in ("server_pool", "cluster_members"):
        if veld in rij.obj.velden:
            lijsten[veld] = getattr(rij.obj, veld).waarde or ()
    waarden: dict[str, str | None] = {"databases": ids[0] if ids else None}
    for veld, waarde in velden.items():
        if isinstance(waarde, tuple):
            lijsten[veld] = waarde
        else:
            waarden[veld] = waarde
    update_object(
        factory,
        actor,
        code,
        (rij.obj.soort, rij.id),
        InfraInvoer(waarden, lijsten),
        versie_teller=teller(factory, code),
    )


def _databases(factory: Fabriek, code: str, rij: InfraRow) -> tuple[str, ...]:
    alle = infra_page(factory, code).databases
    return tuple(str(r.id) for r in alle if r.obj.cluster.waarde == rij.obj.sleutel)  # type: ignore[union-attr]


def dbs_vms(factory: Fabriek, actor: Actor, code: str) -> None:
    """De databaseservers van scenario D1: één in O en T, twee in A en P."""
    for naam in ("O-A91", "T-A91", "A-A91", "A-A92", "P-A91", "P-A92"):
        vm(factory, actor, code, f"MS-DBS{naam}")
