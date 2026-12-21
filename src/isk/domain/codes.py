"""Stabiele codes van systeemwaarden waarop de logica steunt (NFR-055, FR-091, A-31).

Alleen codes staan hier; labels, volgorde en overige referentiedata komen uit de database.
"""

from enum import StrEnum


class Omgeving(StrEnum):
    """Omgeving (OTAP), RD-12 lijst `omgeving`."""

    O = "O"  # noqa: E741 - de vaste systeemcode van Ontwikkel (A-31).
    T = "T"
    A = "A"
    P = "P"


OMGEVINGEN_OT = frozenset({Omgeving.O, Omgeving.T})
"""Ontwikkel en Test: altijd enkelvoudig, zonder loadbalancer of cluster (v2 §1.5)."""

OMGEVINGEN_AP = frozenset({Omgeving.A, Omgeving.P})
"""Acceptatie en Productie: hier staan loadbalancers en databaseclusters (B-8, B-9)."""


class TierCode(StrEnum):
    """Tier van een server of loadbalancer, RD-11."""

    FE = "FE"
    BE = "BE"
    DB = "DB"
    REPORTING = "REPORTING"
    BATCH = "BATCH"


LOADBALANCER_TIERS = (TierCode.FE, TierCode.BE)
"""Tiers waarvoor een loadbalancer bestaat (DR-015, B-8)."""


class ServerAlias(StrEnum):
    """Aliassen waarop DR-024 steunt (B-9): DBS voor OLTP, DBE voor Rapportage."""

    DBS = "DBS"
    DBE = "DBE"


class TenantSoort(StrEnum):
    """Soort tenant, RD-02."""

    LANDINGZONE = "LANDINGZONE"
    GREENFIELD = "GREENFIELD"
    OT = "OT"


class Beheer(StrEnum):
    """RD-12 lijst `beheer`."""

    MANAGED = "MANAGED"
    UNMANAGED = "UNMANAGED"


class DatabaseRol(StrEnum):
    """RD-12 lijst `database_rol`."""

    OLTP = "OLTP"
    RAPPORTAGE = "RAPPORTAGE"


class PortaalType(StrEnum):
    """RD-12 lijst `portaal_type`."""

    PORTAAL = "PORTAAL"
    RESTAPI = "RESTAPI"
    SOAPSERVICE = "SOAPSERVICE"


class ClusterType(StrEnum):
    """Clustertype van een RDBMS in A/P bij OLTP (RD-08, B-9)."""

    AG = "AG"
    INNODB = "INNODB"


class TypeLbCode(StrEnum):
    """Systeemwaarde in RD-12 lijst `type_lb` (B-8)."""

    F5 = "F5"


class AuthenticatiemiddelCode(StrEnum):
    """Systeemwaarde in RD-09 (VR-022)."""

    GEEN = "GEEN"


class Keuzelijst(StrEnum):
    """Namen van eenvoudige keuzelijsten met een standaardwaarde (RD-12)."""

    TIER_BLOCK_STORAGE = "tier_block_storage"
    SERVER_POORT = "server_poort"
    AG_LISTENER_POORT = "ag_listener_poort"


class Hoofdletters(StrEnum):
    """Hoofdletterinstelling van een conventie (FR-081, AR-7)."""

    LOWER = "lower"
    UPPER = "upper"
    ONGEWIJZIGD = "ongewijzigd"


class RegelCode(StrEnum):
    """Naamgevingsconventies en naamgevende koppeltabellen van de regelset (§8.2, §8.3)."""

    NC_01 = "NC-01"
    NC_02 = "NC-02"
    NC_03 = "NC-03"
    NC_04 = "NC-04"
    NC_05 = "NC-05"
    NC_06 = "NC-06"
    NC_07 = "NC-07"
    NC_08 = "NC-08"
    NC_09 = "NC-09"
    KT_01 = "KT-01"
    KT_02 = "KT-02"
    KT_03 = "KT-03"
    KT_04 = "KT-04"


class VeldStatusCode(StrEnum):
    """Status van een afleidbaar veld (FR-025, §6.4)."""

    AUTOMATISCH = "automatisch"
    OVERSCHREVEN = "overschreven"
    VOORSTEL_OVERGENOMEN = "voorstel_overgenomen"


class VersieStatus(StrEnum):
    """Status van een gepubliceerde ISK-versie (§6.3.2)."""

    CONCEPT = "Concept"
    DEFINITIEF = "Definitief"


class Niveau(StrEnum):
    """Niveau van een bevinding (FR-060)."""

    FOUT = "F"
    ONVOLLEDIG = "O"
    WAARSCHUWING = "W"


class Rol(StrEnum):
    """Rol van een gebruiker (§2.2); rollen zijn cumulatief."""

    LEZER = "Lezer"
    INVOERDER = "Invoerder"
    BEHEERDER = "Beheerder"


class AuditActie(StrEnum):
    """Actie in de audit trail (FR-134, besluit 1.4)."""

    AANMAKEN = "aanmaken"
    WIJZIGEN = "wijzigen"
    VERWIJDEREN = "verwijderen"
