"""Databases: DR-020 t/m DR-024 (NC-05, B-9, v2 §3.6)."""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from isk.domain.codes import (
    OMGEVINGEN_OT,
    Beheer,
    ClusterType,
    DatabaseRol,
    Omgeving,
    RegelCode,
    ServerAlias,
)
from isk.domain.conventions.regelset import Regelset
from isk.domain.conventions.template import to_regex
from isk.domain.model import Database, Vm
from isk.domain.refdata import ReferenceData
from isk.domain.validation.findings import Bevinding, onvolledig, waarschuwing


def derive_database_naam(
    product_code: str | None,
    database_rol: DatabaseRol,
    database_suffix: str | None,
    omgeving: Omgeving,
    regelset: Regelset,
) -> str | None:
    """DR-020: Database_naam volgens NC-05, in hoofdletters (B-9, besluit 1.24).

    Args:
        product_code: Product_code.
        database_rol: Database_rol; een Rapportage-database heeft een eigen naam.
        database_suffix: Database_suffix, of None.
        omgeving: Effectieve omgeving van de database.
        regelset: Regelset van het product.

    Returns:
        Bijv. `ADA_PRD` of `ADA_REPORTING_TST`, of None als Product_code ontbreekt.
    """
    if not product_code:
        return None
    values = {"product_code": product_code, "suffix": database_suffix or ""}
    return regelset.convention(RegelCode.NC_05).render(
        values, omgeving=omgeving, met_suffix=bool(database_suffix), database_rol=database_rol
    )


def derive_database_omgeving(aanmaak_omgeving: Omgeving) -> Omgeving:
    """DR-021: de omgeving van een database is de omgeving waarin het record is aangemaakt.

    Een overschreven Database_naam verandert de omgeving niet; past het einde van de naam
    niet bij deze omgeving, dan volgt waarschuwing VR-021 (A-11).

    Args:
        aanmaak_omgeving: Gekozen omgeving bij aanmaken (tabblad of "alle vier").

    Returns:
        De omgeving.
    """
    return aanmaak_omgeving


def parse_database_omgeving(database_naam: str, regelset: Regelset) -> Omgeving | None:
    """DR-021: omgeving uit het laatste deel van Database_naam via de NC-05-sjablonen.

    Args:
        database_naam: De (overschreven) Database_naam.
        regelset: Regelset van het product.

    Returns:
        De omgeving (bijv. `ACC` → A), of None als de naam niet op een omgevingsdeel eindigt.
    """
    convention = regelset.convention(RegelCode.NC_05)
    waarden = sorted(convention.omgevingswaarden.values(), key=len, reverse=True)
    patterns = {
        "product_code": ".+?",
        "suffix": ".+?",
        "omgeving": "(?:" + "|".join(re.escape(w) for w in waarden) + ")",
    }
    naam = database_naam.strip().upper()
    for variant in convention.varianten:
        match = to_regex(variant.sjabloon, patterns, convention.hoofdletters).match(naam)
        if match is not None:
            return convention.omgeving_for_value(match["omgeving"])
    return None


def derive_database_beheer() -> Beheer:
    """DR-022: Beheer van een database is standaard Unmanaged (v2 §3.6).

    Returns:
        De code UNMANAGED.
    """
    return Beheer.UNMANAGED


def derive_rdbms_licentie(rdbms: str | None, refdata: ReferenceData) -> str | None:
    """DR-023: RDBMS_licentie = de standaardlicentie bij het RDBMS (RD-08, B-9).

    Args:
        rdbms: RDBMS-code.
        refdata: Actuele referentiedata.

    Returns:
        De licentiecode, of None als het RDBMS leeg of onbekend is.
    """
    gevonden = refdata.rdbms.get(rdbms) if rdbms else None
    return gevonden.standaard_licentie if gevonden else None


def check_rdbms_licentie(
    rdbms: str | None, licentie: str | None, refdata: ReferenceData
) -> Bevinding | None:
    """DR-023: waarschuwing bij een AG-RDBMS (MSSQL) met een andere dan de standaardlicentie.

    Args:
        rdbms: RDBMS-code.
        licentie: Effectieve RDBMS_licentie.
        refdata: Actuele referentiedata.

    Returns:
        De waarschuwing, of None.
    """
    gevonden = refdata.rdbms.get(rdbms) if rdbms else None
    if gevonden is None or gevonden.cluster_type is not ClusterType.AG or licentie is None:
        return None
    if licentie == gevonden.standaard_licentie:
        return None
    standaard = gevonden.standaard_licentie or ""
    return waarschuwing(
        "DR-023",
        f"{gevonden.label} gebruikt altijd {gevonden.licenties.get(standaard, standaard)}; "
        "de regel één database per AG blijft gelden",
        "rdbms_licentie",
    )


def uses_database_server(omgeving: Omgeving, database_rol: DatabaseRol) -> bool:
    """FR-049: staat de database op een Database_server (en niet in een cluster)?

    Args:
        omgeving: Effectieve omgeving van de database.
        database_rol: Database_rol.

    Returns:
        True in O en T en voor Rapportage in alle omgevingen.
    """
    return omgeving in OMGEVINGEN_OT or database_rol is DatabaseRol.RAPPORTAGE


def expected_server_alias(database_rol: DatabaseRol) -> ServerAlias:
    """B-9: OLTP-databases staan op een DBS-server, Rapportage op een DBE-server.

    Args:
        database_rol: Database_rol.

    Returns:
        De verwachte alias.
    """
    return ServerAlias.DBS if database_rol is DatabaseRol.OLTP else ServerAlias.DBE


@dataclass(frozen=True)
class DatabaseServerProposal:
    """Resultaat van DR-024.

    Attributes:
        van_toepassing: Of de database een Database_server hoort te hebben (FR-049).
        kandidaten: Passende VM's, gesorteerd op Server_naam.
    """

    van_toepassing: bool
    kandidaten: tuple[Vm, ...] = ()

    @property
    def voorstel(self) -> Vm | None:
        """Het voorstel: alleen bij precies één kandidaat (anders keuze zonder voorselectie)."""
        return self.kandidaten[0] if len(self.kandidaten) == 1 else None


def propose_database_server(
    database: Database, vms: Iterable[Vm], refdata: ReferenceData
) -> DatabaseServerProposal:
    """DR-024: stel een Database_server voor (B-9).

    Args:
        database: De database (effectieve omgeving, rol en RDBMS).
        vms: De VM's die aan het product gekoppeld zijn.
        refdata: Actuele referentiedata (OS van de databaseserver per RDBMS).

    Returns:
        Of een Database_server van toepassing is, en de kandidaten.
    """
    if not uses_database_server(database.omgeving, database.database_rol):
        return DatabaseServerProposal(van_toepassing=False)
    rdbms = refdata.rdbms.get(database.rdbms)
    alias = expected_server_alias(database.database_rol)
    kandidaten = sorted(
        (
            vm
            for vm in vms
            if rdbms is not None
            and vm.omgeving == database.omgeving
            and vm.os == rdbms.os
            and vm.alias == alias
        ),
        key=lambda vm: vm.server_naam,
    )
    return DatabaseServerProposal(van_toepassing=True, kandidaten=tuple(kandidaten))


def check_database_server_proposal(
    database: Database, proposal: DatabaseServerProposal, refdata: ReferenceData
) -> Bevinding | None:
    """DR-024: bevinding Onvolledig als een Database_server nodig is maar er geen kandidaat is.

    Args:
        database: De database.
        proposal: Het resultaat van `propose_database_server`.
        refdata: Actuele referentiedata (labels).

    Returns:
        De bevinding, of None.
    """
    if not proposal.van_toepassing or proposal.kandidaten:
        return None
    rdbms = refdata.rdbms.get(database.rdbms)
    os_label = refdata.os_labels.get(rdbms.os, rdbms.os) if rdbms else "?"
    alias = expected_server_alias(database.database_rol)
    return onvolledig(
        "DR-024",
        f"Geen passende databaseserver (alias {alias}, OS {os_label}) in "
        f"{refdata.omgeving_label(database.omgeving)}",
        "database_server",
    )
