"""Seed met de beginwaarden uit PRD §8 (FR-093).

De seed is idempotent: een waarde wordt herkend aan haar stabiele code en alleen toegevoegd als
ze nog niet bestaat. Bestaande waarden, ook gewijzigde of gedeactiveerde, blijven onaangeroerd;
van een bestaande naamgevingsregel wordt nooit een versie toegevoegd of gewijzigd (ADR-007).
"""

import json
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from isk.domain.codes import RegelCode
from isk.domain.conventions.registry import parse_regelset
from isk.persistence.models import (
    Authenticatiemiddel,
    Base,
    Context,
    Kavel,
    KeuzelijstWaarde,
    KubernetesCluster,
    KubernetesClusterOmgeving,
    Naamgevingsregel,
    NaamgevingsregelVersie,
    Os,
    OsVersie,
    Platform,
    Rdbms,
    RdbmsLicentie,
    RdbmsVersie,
    Serverrol,
    Tenant,
    Tier,
)

SEED_FILE = Path(__file__).with_name("beginwaarden.json")
"""De beginwaarden uit PRD §8, meegeleverd met de applicatie."""

type SeedData = Mapping[str, Any]
type Row = Mapping[str, Any]


@dataclass
class SeedResultaat:
    """Aantal toegevoegde rijen per tabel."""

    toegevoegd: Counter[str] = field(default_factory=Counter)

    @property
    def totaal(self) -> int:
        """Het totale aantal toegevoegde rijen."""
        return self.toegevoegd.total()


def load_seed_data(path: Path = SEED_FILE) -> SeedData:
    """Lees de beginwaarden.

    Args:
        path: Het JSON-bestand; standaard de meegeleverde beginwaarden.

    Returns:
        De beginwaarden.
    """
    data: SeedData = json.loads(path.read_text(encoding="utf-8"))
    return data


def seed(session: Session, data: SeedData | None = None) -> SeedResultaat:
    """FR-093: voeg ontbrekende beginwaarden toe, zonder bestaande waarden te wijzigen.

    De aanroeper beheert de transactie.

    Args:
        session: Open sessie binnen een transactie.
        data: De beginwaarden; standaard het meegeleverde bestand.

    Returns:
        Wat er is toegevoegd.

    Raises:
        ConventionError: als een meegeleverde conventie of koppeltabel ongeldig is.
    """
    seeder = _Seeder(session, load_seed_data() if data is None else data)
    seeder.run()
    return seeder.resultaat


class _Seeder:
    """Voert de seed uit in de volgorde van de afhankelijkheden."""

    def __init__(self, session: Session, data: SeedData) -> None:
        self.session = session
        self.data = data
        self.resultaat = SeedResultaat()

    def run(self) -> None:
        """Seed alle lijsten."""
        self.keuzelijsten()
        self.simple(Kavel, "kavels", "code")
        self.tenants()
        self.kubernetes_clusters()
        self.simple(Context, "contexten", "code")
        self.simple(Tier, "tiers", "code")
        self.serverrollen()
        self.os()
        self.platforms()
        self.rdbms()
        self.simple(Authenticatiemiddel, "authenticatiemiddelen", "code")
        self.naamgevingsregels()

    def _find[M: Base](self, model: type[M], **criteria: object) -> M | None:
        return self.session.scalars(select(model).filter_by(**criteria)).one_or_none()

    def _one[M: Base](self, model: type[M], **criteria: object) -> M:
        return self.session.scalars(select(model).filter_by(**criteria)).one()

    def _add[M: Base](self, obj: M) -> M:
        self.session.add(obj)
        self.session.flush()
        self.resultaat.toegevoegd[obj.__tablename__] += 1
        return obj

    def simple(self, model: type[Base], lijst: str, key: str) -> None:
        """Seed een lijst waarvan elke rij alleen eigen kolommen heeft.

        Args:
            model: Het model.
            lijst: Naam van de lijst in de beginwaarden.
            key: Kolom met de stabiele code.
        """
        for volgorde, row in enumerate(self.data[lijst], start=1):
            if self._find(model, **{key: row[key]}) is None:
                self._add(model(**row, volgorde=volgorde))

    def keuzelijsten(self) -> None:
        """RD-12: eenvoudige keuzelijsten, met standaard- en systeemwaarden."""
        for lijst, spec in self.data["keuzelijsten"].items():
            systeemcodes = set(spec.get("systeemcodes", []))
            for volgorde, row in enumerate(spec["waarden"], start=1):
                if self._find(KeuzelijstWaarde, lijst=lijst, code=row["code"]) is not None:
                    continue
                systeem = spec.get("systeemwaarde", False) or row["code"] in systeemcodes
                standaard = row["code"] == spec.get("standaard")
                self._add(
                    KeuzelijstWaarde(
                        lijst=lijst,
                        **row,
                        volgorde=volgorde,
                        systeemwaarde=systeem,
                        standaard=standaard,
                    )
                )

    def _keuze(self, lijst: str, code: str) -> KeuzelijstWaarde:
        return self._one(KeuzelijstWaarde, lijst=lijst, code=code)

    def tenants(self) -> None:
        """RD-02: tenants met beheer, kavels en de Edge-loadbalancer (B-8)."""
        for volgorde, row in enumerate(self.data["tenants"], start=1):
            if self._find(Tenant, tenant_id=row["tenant_id"]) is not None:
                continue
            edge = row.get("edge_type_lb")
            self._add(
                Tenant(
                    tenant_id=row["tenant_id"],
                    naam=row["naam"],
                    soort=row["soort"],
                    beheer=self._keuze("beheer", row["beheer"]),
                    edge_type_lb=self._keuze("type_lb", edge) if edge else None,
                    kavels=[self._one(Kavel, code=k) for k in row["kavels"]],
                    systeemwaarde=row.get("systeemwaarde", False),
                    volgorde=volgorde,
                )
            )

    def kubernetes_clusters(self) -> None:
        """RD-03: clusters met de omgevingen die ze bedienen."""
        for volgorde, row in enumerate(self.data["kubernetes_clusters"], start=1):
            if self._find(KubernetesCluster, code=row["code"]) is not None:
                continue
            values = {k: v for k, v in row.items() if k != "omgevingen"}
            omgevingen = [KubernetesClusterOmgeving(omgeving=o) for o in row["omgevingen"]]
            self._add(KubernetesCluster(**values, omgevingen=omgevingen, volgorde=volgorde))

    def serverrollen(self) -> None:
        """RD-06: alias → Tier."""
        for volgorde, row in enumerate(self.data["serverrollen"], start=1):
            if self._find(Serverrol, alias=row["alias"]) is not None:
                continue
            values = {k: v for k, v in row.items() if k != "tier"}
            tier = self._one(Tier, code=row["tier"])
            self._add(Serverrol(**values, tier=tier, volgorde=volgorde))

    def os(self) -> None:
        """RD-07: besturingssystemen met hun versies."""
        for volgorde, row in enumerate(self.data["os"], start=1):
            os_ = self._find(Os, code=row["code"])
            if os_ is None:
                os_ = self._add(Os(code=row["code"], label=row["label"], volgorde=volgorde))
            self._children(OsVersie, row["versies"], os_id=os_.id)

    def _children(self, model: type[Base], rows: Sequence[Row], **parent: int) -> None:
        for volgorde, row in enumerate(rows, start=1):
            if self._find(model, **parent, code=row["code"]) is None:
                self._add(model(**parent, **row, volgorde=volgorde))

    def platforms(self) -> None:
        """RD-10: platform → OS."""
        for volgorde, row in enumerate(self.data["platforms"], start=1):
            if self._find(Platform, code=row["code"]) is not None:
                continue
            os_ = self._one(Os, code=row["os"]) if row["os"] else None
            self._add(
                Platform(
                    code=row["code"], omschrijving=row["omschrijving"], os=os_, volgorde=volgorde
                )
            )

    def rdbms(self) -> None:
        """RD-08: RDBMS'en met versies en licenties."""
        for volgorde, row in enumerate(self.data["rdbms"], start=1):
            rdbms = self._find(Rdbms, code=row["code"])
            if rdbms is None:
                rdbms = self._add(
                    Rdbms(
                        code=row["code"],
                        label=row["label"],
                        os=self._one(Os, code=row["os"]),
                        cluster_type=row["cluster_type"],
                        systeemwaarde=True,
                        volgorde=volgorde,
                    )
                )
            self._children(RdbmsVersie, row["versies"], rdbms_id=rdbms.id)
            self._children(RdbmsLicentie, row["licenties"], rdbms_id=rdbms.id)

    def naamgevingsregels(self) -> None:
        """NC-01 t/m NC-09 en KT-01 t/m KT-04, versie 1 (§8.2, §8.3)."""
        rows = self.data["naamgevingsregels"]
        # Een ongeldige meegeleverde definitie mag nooit in de database terechtkomen.
        parse_regelset({RegelCode(r["code"]): (1, r["definitie"]) for r in rows})
        for row in rows:
            if self._find(Naamgevingsregel, code=row["code"]) is not None:
                continue
            regel = self._add(
                Naamgevingsregel(
                    code=row["code"], soort=row["soort"], omschrijving=row["omschrijving"]
                )
            )
            definitie = json.dumps(row["definitie"], ensure_ascii=False)
            self._add(
                NaamgevingsregelVersie(
                    naamgevingsregel_id=regel.id, versie=1, definitie_json=definitie
                )
            )
