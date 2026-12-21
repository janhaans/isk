"""Niet-naamgevende referentiedata als onveranderlijke dataclasses (PRD §8.1).

De service-laag laadt de actuele referentiedata en geeft haar als parameter mee aan de
afleidings- en validatieregels; de domeinlaag kent geen beginwaarden (NFR-055).
"""

from collections.abc import Mapping
from dataclasses import dataclass

from isk.domain.codes import ClusterType, Keuzelijst, Omgeving, TenantSoort


@dataclass(frozen=True)
class Kavel:
    """RD-01."""

    code: str
    label: str
    productkavel: bool
    actief: bool = True


@dataclass(frozen=True)
class Tenant:
    """RD-02, met de kavels uit de koppeltabel `kavel_tenant`."""

    tenant_id: str
    naam: str
    soort: TenantSoort
    kavels: frozenset[str]
    actief: bool = True

    @property
    def label(self) -> str:
        """Weergave zoals in het PRD, bijv. `10000083 VGA`."""
        return f"{self.tenant_id} {self.naam}"


@dataclass(frozen=True)
class KubernetesCluster:
    """RD-03."""

    code: str
    naam: str
    omgevingen: frozenset[Omgeving]
    url_api_server: str
    is_placeholder: bool


@dataclass(frozen=True)
class Context:
    """RD-05."""

    code: str
    label: str
    alleen_backend: bool


@dataclass(frozen=True)
class Serverrol:
    """RD-06: alias → Tier (None als de alias geen Tier-koppeling heeft)."""

    alias: str
    rol: str
    tier: str | None


@dataclass(frozen=True)
class Platform:
    """RD-10: platform → OS (None als het platform geen OS-koppeling heeft, A-05)."""

    code: str
    omschrijving: str
    os: str | None


@dataclass(frozen=True)
class Rdbms:
    """RD-08, met de systeemwaarden OS van de databaseserver en clustertype (B-9).

    Attributes:
        code: RDBMS-code.
        label: Weergavenaam.
        os: OS-code van de databaseserver.
        cluster_type: Clustertype voor OLTP in A/P.
        licenties: Label per licentiecode.
        standaard_licentie: Code van de standaardlicentie (DR-023).
    """

    code: str
    label: str
    os: str
    cluster_type: ClusterType
    licenties: Mapping[str, str]
    standaard_licentie: str | None


@dataclass(frozen=True)
class TypeLb:
    """RD-12 lijst `type_lb`; Edge-waarden zijn aan een tenant gekoppeld (B-8)."""

    code: str
    label: str
    tenant_id: str | None = None


@dataclass(frozen=True)
class ReferenceData:
    """De actuele referentiedata die de regels nodig hebben.

    Attributes:
        kavels: Per kavelcode.
        tenants: Per tenant-ID.
        kubernetes_clusters: Per clustercode.
        contexten: Per contextcode.
        serverrollen: Per alias.
        platforms: Per platformcode.
        os_labels: Label per OS-code.
        rdbms: Per RDBMS-code.
        type_lb: Per `type_lb`-code.
        keuzelijst_labels: Label per code per eenvoudige keuzelijst (RD-12), bijv.
            `{"omgeving": {"T": "Test"}}`.
        standaardwaarden: Standaardcode per keuzelijst (RD-12, kolom standaard).
    """

    kavels: Mapping[str, Kavel]
    tenants: Mapping[str, Tenant]
    kubernetes_clusters: Mapping[str, KubernetesCluster]
    contexten: Mapping[str, Context]
    serverrollen: Mapping[str, Serverrol]
    platforms: Mapping[str, Platform]
    os_labels: Mapping[str, str]
    rdbms: Mapping[str, Rdbms]
    type_lb: Mapping[str, TypeLb]
    keuzelijst_labels: Mapping[str, Mapping[str, str]]
    standaardwaarden: Mapping[Keuzelijst, str]

    def tenants_for_kavel(self, kavel_code: str) -> tuple[Tenant, ...]:
        """FR-005: actieve tenants van een kavel, zonder O&T-tenant, gesorteerd op ID.

        Args:
            kavel_code: Code van de kavel.

        Returns:
            De tenants die als Tenant_AP gekozen kunnen worden.
        """
        return tuple(
            t
            for _, t in sorted(self.tenants.items())
            if t.actief and t.soort is not TenantSoort.OT and kavel_code in t.kavels
        )

    def ot_tenant(self) -> Tenant | None:
        """RD-02: de enige actieve tenant met soort O&T.

        Returns:
            De O&T-tenant, of None als er niet precies één is.
        """
        ot = [t for t in self.tenants.values() if t.actief and t.soort is TenantSoort.OT]
        return ot[0] if len(ot) == 1 else None

    def rdbms_for_cluster_type(self, cluster_type: ClusterType) -> tuple[Rdbms, ...]:
        """Geef de RDBMS'en met een clustertype (DR-029).

        Args:
            cluster_type: AG of InnoDB.

        Returns:
            De RDBMS'en met dat clustertype.
        """
        return tuple(r for r in self.rdbms.values() if r.cluster_type is cluster_type)

    def label(self, lijst: str, code: str) -> str:
        """Geef het label van een code uit een eenvoudige keuzelijst (RD-12).

        Args:
            lijst: Naam van de keuzelijst, bijv. `database_rol`.
            code: De code.

        Returns:
            Het label, of de code als er geen label is.
        """
        return self.keuzelijst_labels.get(lijst, {}).get(code, code)

    def omgeving_label(self, omgeving: Omgeving) -> str:
        """Geef het label van een omgeving, bijv. `Test`.

        Args:
            omgeving: De omgeving.

        Returns:
            Het label, of de code als er geen label is.
        """
        return self.label("omgeving", omgeving.value)
