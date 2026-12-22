"""Seed met de beginwaarden uit PRD §8 (FR-093)."""

import copy
from collections import Counter

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker
from tests.fixtures.beginwaarden import build_refdata, regelset_definities

from isk.domain.errors import ConventionError
from isk.persistence.db import transaction
from isk.persistence.models import (
    Base,
    Kavel,
    KeuzelijstWaarde,
    NaamgevingsregelVersie,
    Tenant,
)
from isk.persistence.repositories.refdata import load_reference_data
from isk.persistence.repositories.regelset import actuele_definities
from isk.persistence.seed.seeder import load_seed_data, seed

VERWACHTE_AANTALLEN = {
    "kavel": 10,
    "tenant": 9,
    "kavel_tenant": 11,
    "kubernetes_cluster": 2,
    "kubernetes_cluster_omgeving": 4,
    "context": 10,
    "tier": 5,
    "serverrol": 5,
    "os": 2,
    "os_versie": 5,
    "platform": 2,
    "rdbms": 2,
    "rdbms_versie": 5,
    "rdbms_licentie": 2,
    "authenticatiemiddel": 14,
    "keuzelijst_waarde": 22,
    "naamgevingsregel": 13,
    "naamgevingsregel_versie": 13,
}
"""Aantallen rijen volgens de tabellen in PRD §8.1 t/m §8.3."""


def _aantallen(session: Session) -> dict[str, int]:
    return {
        naam: session.scalar(select(func.count()).select_from(Base.metadata.tables[naam])) or 0
        for naam in VERWACHTE_AANTALLEN
    }


def test_fr093_seed_vult_alle_beginwaarden_uit_paragraaf_8(session: Session) -> None:
    assert _aantallen(session) == VERWACHTE_AANTALLEN


def test_fr093_seed_levert_dezelfde_referentiedata_als_de_domeinfixture(session: Session) -> None:
    geladen, verwacht = load_reference_data(session), build_refdata()
    for veld in (
        "kavels",
        "tenants",
        "kubernetes_clusters",
        "contexten",
        "serverrollen",
        "platforms",
        "os_labels",
        "rdbms",
        "type_lb",
        "standaardwaarden",
    ):
        assert getattr(geladen, veld) == getattr(verwacht, veld), veld
    for lijst, labels in verwacht.keuzelijst_labels.items():
        assert geladen.keuzelijst_labels[lijst] == labels


def test_fr093_seed_levert_regelset_versie_1_uit_paragraaf_8(session: Session) -> None:
    assert actuele_definities(session) == regelset_definities()


def test_fr093_seed_markeert_standaard_en_systeemwaarden(session: Session) -> None:
    def waarde(lijst: str, code: str) -> KeuzelijstWaarde:
        return session.scalars(select(KeuzelijstWaarde).filter_by(lijst=lijst, code=code)).one()

    assert waarde("tier_block_storage", "TIER1").standaard
    assert not waarde("tier_block_storage", "TIER1").systeemwaarde
    assert waarde("type_lb", "F5").systeemwaarde
    assert not waarde("type_lb", "EDGE_DEZI").systeemwaarde
    assert waarde("omgeving", "P").systeemwaarde


def test_fr093_seed_is_idempotent(seeded: sessionmaker[Session]) -> None:
    with transaction(seeded) as session:
        resultaat = seed(session)
        assert resultaat.totaal == 0
        assert _aantallen(session) == VERWACHTE_AANTALLEN


def test_fr093_seed_laat_gewijzigde_en_gedeactiveerde_waarden_ongemoeid(
    seeded: sessionmaker[Session],
) -> None:
    with transaction(seeded) as session:
        kavel = session.scalars(select(Kavel).filter_by(code="ZORRO")).one()
        kavel.label = "Zorro (nieuw)"
        tenant = session.scalars(select(Tenant).filter_by(tenant_id="10000087")).one()
        tenant.actief = False
    with transaction(seeded) as session:
        seed(session)
    with seeded() as session:
        assert session.scalars(select(Kavel.label).filter_by(code="ZORRO")).one() == (
            "Zorro (nieuw)"
        )
        assert not session.scalars(select(Tenant.actief).filter_by(tenant_id="10000087")).one()


def test_fr093_seed_voegt_een_nieuwe_beginwaarde_toe_aan_een_bestaande_database(
    seeded: sessionmaker[Session],
) -> None:
    data = copy.deepcopy(dict(load_seed_data()))
    data["contexten"].append({"code": "NIEUW", "label": "Nieuw", "alleen_backend": False})
    with transaction(seeded) as session:
        resultaat = seed(session, data)
    assert resultaat.toegevoegd == Counter({"context": 1})


def test_fr093_seed_weigert_een_ongeldige_conventie_en_voegt_niets_toe(
    factory: sessionmaker[Session],
) -> None:
    data = copy.deepcopy(dict(load_seed_data()))
    nc_02 = next(r for r in data["naamgevingsregels"] if r["code"] == "NC-02")
    nc_02["definitie"]["varianten"][0]["sjabloon"] = "{onbekend}"
    with pytest.raises(ConventionError), transaction(factory) as session:
        seed(session, data)
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(NaamgevingsregelVersie)) == 0
        assert session.scalar(select(func.count()).select_from(Kavel)) == 0
