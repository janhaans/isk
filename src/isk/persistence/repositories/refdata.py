"""Referentiedata laden als domeinobjecten (PRD §8.1)."""

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from isk.domain import refdata as domain
from isk.domain.codes import ClusterType, Keuzelijst, Omgeving, TenantSoort
from isk.persistence import models as orm

TYPE_LB = "type_lb"


def load_reference_data(session: Session) -> domain.ReferenceData:
    """Laad alle referentiedata, ook gedeactiveerde waarden (die blijven zichtbaar, FR-090).

    Args:
        session: Open sessie.

    Returns:
        De referentiedata zoals de domeinregels die gebruiken.
    """
    labels, standaard = _keuzelijsten(session)
    return domain.ReferenceData(
        kavels=_kavels(session),
        tenants=_tenants(session),
        kubernetes_clusters=_kubernetes_clusters(session),
        contexten={
            c.code: domain.Context(c.code, c.label, c.alleen_backend)
            for c in _all(session, orm.Context)
        },
        serverrollen={
            r.alias: domain.Serverrol(r.alias, r.rol, r.tier.code if r.tier else None)
            for r in _all(session, orm.Serverrol)
        },
        platforms={
            p.code: domain.Platform(p.code, p.omschrijving, p.os.code if p.os else None)
            for p in _all(session, orm.Platform)
        },
        os_labels={o.code: o.label for o in _all(session, orm.Os)},
        rdbms=_rdbms(session),
        type_lb=_type_lb(session),
        keuzelijst_labels=labels,
        standaardwaarden=standaard,
    )


def _all[M: orm.Base](session: Session, model: type[M]) -> list[M]:
    order = getattr(model, "volgorde", None)
    statement = select(model) if order is None else select(model).order_by(order)
    return list(session.scalars(statement))


def _kavels(session: Session) -> dict[str, domain.Kavel]:
    return {
        k.code: domain.Kavel(k.code, k.label, k.productkavel, k.actief)
        for k in _all(session, orm.Kavel)
    }


def _tenants(session: Session) -> dict[str, domain.Tenant]:
    tenants = session.scalars(select(orm.Tenant).options(selectinload(orm.Tenant.kavels)))
    return {
        t.tenant_id: domain.Tenant(
            t.tenant_id,
            t.naam,
            TenantSoort(t.soort),
            frozenset(k.code for k in t.kavels),
            t.actief,
        )
        for t in tenants
    }


def _kubernetes_clusters(session: Session) -> dict[str, domain.KubernetesCluster]:
    return {
        c.code: domain.KubernetesCluster(
            c.code,
            c.naam,
            frozenset(Omgeving(o.omgeving) for o in c.omgevingen),
            c.url_api_server,
            c.is_placeholder,
        )
        for c in _all(session, orm.KubernetesCluster)
    }


def _rdbms(session: Session) -> dict[str, domain.Rdbms]:
    licenties: dict[int, list[orm.RdbmsLicentie]] = defaultdict(list)
    for licentie in _all(session, orm.RdbmsLicentie):
        licenties[licentie.rdbms_id].append(licentie)
    result: dict[str, domain.Rdbms] = {}
    for r in _all(session, orm.Rdbms):
        eigen = licenties[r.id]
        standaard = next((lic.code for lic in eigen if lic.standaard), None)
        result[r.code] = domain.Rdbms(
            r.code,
            r.label,
            r.os.code,
            ClusterType(r.cluster_type),
            {lic.code: lic.label for lic in eigen},
            standaard,
        )
    return result


def _type_lb(session: Session) -> dict[str, domain.TypeLb]:
    # B-8: de koppeling Edge ↔ tenant staat aan de tenantkant (zie docs/datamodel.md).
    edge_tenant = {
        t.edge_type_lb_id: t.tenant_id
        for t in _all(session, orm.Tenant)
        if t.edge_type_lb_id is not None
    }
    waarden = session.scalars(
        select(orm.KeuzelijstWaarde)
        .where(orm.KeuzelijstWaarde.lijst == TYPE_LB)
        .order_by(orm.KeuzelijstWaarde.volgorde)
    )
    return {w.code: domain.TypeLb(w.code, w.label, edge_tenant.get(w.id)) for w in waarden}


def _keuzelijsten(
    session: Session,
) -> tuple[dict[str, dict[str, str]], dict[Keuzelijst, str]]:
    labels: dict[str, dict[str, str]] = defaultdict(dict)
    standaard: dict[Keuzelijst, str] = {}
    lijsten = {k.value for k in Keuzelijst}
    for waarde in _all(session, orm.KeuzelijstWaarde):
        labels[waarde.lijst][waarde.code] = waarde.label
        if waarde.standaard and waarde.lijst in lijsten:
            standaard[Keuzelijst(waarde.lijst)] = waarde.code
    return dict(labels), standaard


@dataclass(frozen=True)
class CodeIds:
    """Koppeling tussen stabiele code en databasesleutel van een referentielijst."""

    ids: Mapping[str, int]

    @property
    def codes(self) -> dict[int, str]:
        """Code per databasesleutel."""
        return {v: k for k, v in self.ids.items()}

    def code(self, sleutel: int | None) -> str | None:
        """Geef de code bij een databasesleutel.

        Args:
            sleutel: De sleutel, of None.

        Returns:
            De code, of None.
        """
        return None if sleutel is None else self.codes.get(sleutel)

    def id(self, code: str | None) -> int | None:
        """Geef de databasesleutel bij een code.

        Args:
            code: De code, of None.

        Returns:
            De sleutel, of None als de code leeg of onbekend is.
        """
        return None if code is None else self.ids.get(code)


@dataclass(frozen=True)
class ProductRefIds:
    """Sleutels van de referentiewaarden waarnaar een product verwijst (§6.3.1)."""

    kavels: CodeIds
    tenants: CodeIds
    kubernetes_clusters: CodeIds


def load_product_ref_ids(session: Session) -> ProductRefIds:
    """Laad de sleutels van kavels, tenants en Kubernetes-clusters.

    Args:
        session: Open sessie.

    Returns:
        De koppelingen code ↔ sleutel.
    """
    return ProductRefIds(
        kavels=CodeIds({k.code: k.id for k in _all(session, orm.Kavel)}),
        tenants=CodeIds({t.tenant_id: t.id for t in _all(session, orm.Tenant)}),
        kubernetes_clusters=CodeIds({c.code: c.id for c in _all(session, orm.KubernetesCluster)}),
    )
