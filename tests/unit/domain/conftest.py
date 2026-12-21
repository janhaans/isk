"""Fixtures voor de domeintests: referentiedata en regelset versie 1 volgens PRD §8.

Dit zijn testgegevens in de vorm van `definitie_json` (§6.3.3); de applicatie krijgt dezelfde
beginwaarden in stap 1.2 via de seed.
"""

import copy
from typing import Any

import pytest

from isk.domain.codes import (
    ClusterType,
    Keuzelijst,
    Omgeving,
    RegelCode,
    TenantSoort,
)
from isk.domain.conventions.regelset import Regelset
from isk.domain.conventions.registry import parse_regelset
from isk.domain.refdata import (
    Context,
    Kavel,
    KubernetesCluster,
    Platform,
    Rdbms,
    ReferenceData,
    Serverrol,
    Tenant,
    TypeLb,
)

NC_01: dict[str, Any] = {
    "hoofdletters": "upper",
    "varianten": [{"sjabloon": "{platform}-{alias}{omgeving}-{kavel_letter}{volgnummer}"}],
    "omgevingswaarden": {"O": "O", "T": "T", "A": "A", "P": "P"},
    "validatie": {
        "platforms": ["MS", "LX", "LB", "VA", "NS", "PD"],
        "geweigerde_omgevingen": [
            {
                "waarde": "B",
                "melding": "Servers in het beheerdomein (omgevingsletter B) vallen buiten de ISK.",
            },
            {
                "waarde": "OTA",
                "melding": "Servers met omgevingsdeel OTA zijn voor producten niet toegestaan.",
            },
        ],
        "geweigerde_patronen": [
            {
                "naam": "DEVO",
                "patroon": r"^MS-DEVO-(\d{3}|U\d{2})$",
                "melding": "DEVO-machines (ontwikkelwerkplekken) horen niet in een ISK.",
            }
        ],
        "volgnummer_cijfers": 2,
        "uitzonderingen": [],
    },
}

CONVENTIES_V1: dict[RegelCode, dict[str, Any]] = {
    RegelCode.NC_01: NC_01,
    RegelCode.NC_02: {
        "hoofdletters": "lower",
        "varianten": [
            {"omgevingen": ["O", "T"], "sjabloon": "{product_code}-web-{context}-dev.{domein}"},
            {"omgevingen": ["A", "P"], "sjabloon": "{product_code}-web-{context}.{domein}"},
        ],
    },
    RegelCode.NC_03: {
        "hoofdletters": "lower",
        "varianten": [{"sjabloon": "{product_code}-app-{context}.{domein}"}],
    },
    RegelCode.NC_04: {
        "hoofdletters": "lower",
        "varianten": [{"sjabloon": "{product_code}-{omgeving}-{tier}"}],
        "omgevingswaarden": {"A": "acceptatie", "P": "productie"},
        "tierwaarden": {"FE": "fe", "BE": "be"},
    },
    RegelCode.NC_05: {
        "hoofdletters": "upper",
        "varianten": [
            {"suffix": False, "sjabloon": "{product_code}_{omgeving}"},
            {"suffix": True, "sjabloon": "{product_code}_{suffix}_{omgeving}"},
        ],
        "omgevingswaarden": {"O": "DEV", "T": "TST", "A": "ACC", "P": "PRD"},
    },
    RegelCode.NC_06: {
        "hoofdletters": "upper",
        "varianten": [
            {"suffix": False, "sjabloon": "{product_code}_AG"},
            {"suffix": True, "sjabloon": "{product_code}_{suffix}_AG"},
        ],
    },
    RegelCode.NC_07: {
        "hoofdletters": "upper",
        "varianten": [
            {"suffix": False, "sjabloon": "{product_code}_AGL{omgeving}"},
            {"suffix": True, "sjabloon": "{product_code}_{suffix}_AGL{omgeving}"},
        ],
        "omgevingswaarden": {"A": "A", "P": "P"},
    },
    RegelCode.NC_08: {
        "hoofdletters": "lower",
        "varianten": [
            {"omgevingen": ["O"], "sjabloon": "ontwikkel.{context}.{product_code}.cibg.nl"},
            {"omgevingen": ["T"], "sjabloon": "test.{context}.{product_code}.cibg.nl"},
            {"omgevingen": ["A"], "sjabloon": "acceptatie.{context}.{product_code}.cibg.nl"},
            {"omgevingen": ["P"], "sjabloon": "{context}.{product_code}.cibg.nl"},
            {"context": "SYSTEEMZOEK", "sjabloon": "api.{product_code}.nl/zoeken"},
            # B-6: Levering → /data en Verwerking → /leveren zijn bewust zo vastgesteld.
            {"context": "LEVERING", "sjabloon": "api.{product_code}.nl/data"},
            {"context": "VERWERKING", "sjabloon": "api.{product_code}.nl/leveren"},
        ],
    },
    RegelCode.NC_09: {
        "hoofdletters": "upper",
        "varianten": [{"sjabloon": "NS-{product_code}-{omgeving}"}],
        "omgevingswaarden": {"O": "O", "T": "T", "A": "A", "P": "P"},
    },
}

KAVEL_LETTERS = {
    "ALGEMEEN": "A",
    "ADR": "A",
    "ZORRO": "A",
    "KOPPELVLAK": "K",
    "SBVZ": "C",
    "VIR": "V",
    "NCPEH": "N",
    "UZI": "U",
    "OLAV": "O",
}
DOMEINGROEPEN = dict.fromkeys(KAVEL_LETTERS, "STANDAARD") | {"UZI": "UZI", "OT": "STANDAARD"}
DOMEINEN = {
    "STANDAARD": {
        "O": "mso.mhsrijk.nl",
        "T": "mst.mhsrijk.nl",
        "A": "msa.mhscibg.nl",
        "P": "msp.mhscibg.nl",
    },
    "UZI": {
        "O": "uzio.mhscibg.nl",
        "T": "uzit.mhscibg.nl",
        "A": "uzia.mhscibg.nl",
        "P": "uzip.mhscibg.nl",
    },
}
CONTEXTEN = {
    "BEHEER": ("Beheer", False),
    "BEHANDEL": ("Behandel", False),
    "KETENPARTNER": ("Ketenpartner", False),
    "KLANT": ("Klant", False),
    "ZOEK": ("Zoek", False),
    "SYSTEEM": ("Systeem", False),
    "KCC": ("KCC", False),
    "SYSTEEMZOEK": ("Systeem Zoek", True),
    "LEVERING": ("Levering", True),
    "VERWERKING": ("Verwerking", True),
}


def regelset_definities() -> dict[RegelCode, tuple[int, dict[str, Any]]]:
    """Alle NC- en KT-definities van versie 1 (PRD §8.2, §8.3.3)."""
    definities: dict[RegelCode, tuple[int, dict[str, Any]]] = {
        code: (1, definitie) for code, definitie in CONVENTIES_V1.items()
    }
    definities[RegelCode.KT_01] = (
        1,
        {"rijen": [{"kavel": k, "letter": v} for k, v in KAVEL_LETTERS.items()]},
    )
    definities[RegelCode.KT_02] = (
        1,
        {"rijen": [{"kavel": k, "domeingroep": v} for k, v in DOMEINGROEPEN.items()]},
    )
    definities[RegelCode.KT_03] = (
        1,
        {
            "rijen": [
                {"domeingroep": groep, "omgeving": omg, "domein": domein}
                for groep, per_omgeving in DOMEINEN.items()
                for omg, domein in per_omgeving.items()
            ]
        },
    )
    definities[RegelCode.KT_04] = (
        1,
        {
            "rijen": [
                {"context": c, "segment": label.replace(" ", "").lower()}
                for c, (label, _) in CONTEXTEN.items()
            ]
        },
    )
    return definities


def _tenant(tid: str, naam: str, soort: TenantSoort, *kavels: str) -> Tenant:
    return Tenant(tid, naam, soort, frozenset(kavels))


def build_refdata() -> ReferenceData:
    """Referentiedata RD-01 t/m RD-12 met de beginwaarden uit PRD §8.1."""
    lz, gf = TenantSoort.LANDINGZONE, TenantSoort.GREENFIELD
    tenants = [
        _tenant("10000083", "VGA", lz, "ALGEMEEN", "ZORRO", "ADR"),
        _tenant("10000087", "VWS", lz, "ADR"),
        _tenant("10000081", "Koppelvlak", lz, "KOPPELVLAK"),
        _tenant("10000082", "SBVZ", lz, "SBVZ"),
        _tenant("10000088", "VIR", lz, "VIR"),
        _tenant("10000086", "NCPeH", lz, "NCPEH"),
        _tenant("10000111", "RAAC DAF 2022/DEZI", gf, "UZI"),
        _tenant("10000141", "OLAV", gf, "OLAV"),
        _tenant("10000067", "O/T", TenantSoort.OT, "OT"),
    ]
    kavel_labels = {
        "ALGEMEEN": "Algemeen",
        "ADR": "Actieve Donorregister",
        "ZORRO": "Zorro",
        "KOPPELVLAK": "Koppelvlak",
        "SBVZ": "SBVZ",
        "VIR": "VIR",
        "NCPEH": "NCPeH",
        "UZI": "ZorgTSP (UZI)",
        "OLAV": "OLAV",
    }
    kavels = {c: Kavel(c, label, productkavel=True) for c, label in kavel_labels.items()}
    kavels["OT"] = Kavel("OT", "O&T", productkavel=False)
    return ReferenceData(
        kavels=kavels,
        tenants={t.tenant_id: t for t in tenants},
        kubernetes_clusters={
            "MCP_OTA": KubernetesCluster(
                "MCP_OTA",
                "MCP OTA",
                frozenset({Omgeving.O, Omgeving.T, Omgeving.A}),
                "https://mcp-ota.placeholder.invalid:6443",
                is_placeholder=True,
            ),
            "MCP_PROD": KubernetesCluster(
                "MCP_PROD",
                "MCP Prod",
                frozenset({Omgeving.P}),
                "https://mcp-prod.placeholder.invalid:6443",
                is_placeholder=True,
            ),
        },
        contexten={c: Context(c, label, backend) for c, (label, backend) in CONTEXTEN.items()},
        serverrollen={
            "WEB": Serverrol("WEB", "Webserver", "FE"),
            "APP": Serverrol("APP", "Applicatieserver", "BE"),
            "DBS": Serverrol("DBS", "Databaseserver", "DB"),
            "DBE": Serverrol("DBE", "Database Extended (DWH/SSIS/Reporting)", "REPORTING"),
            "BAT": Serverrol("BAT", "Batch", "BATCH"),
        },
        platforms={
            "MS": Platform("MS", "Microsoft", "WINDOWS"),
            "LX": Platform("LX", "Linux", "UBUNTU"),
            "LB": Platform("LB", "Loadbalancer", None),
            "VA": Platform("VA", "Virtual appliance", None),
            "NS": Platform("NS", "Kubernetes namespace", None),
            "PD": Platform("PD", "Kubernetes pod", None),
        },
        os_labels={"WINDOWS": "Windows", "UBUNTU": "Ubuntu"},
        rdbms={
            "MSSQL": Rdbms(
                "MSSQL", "MSSQL", "WINDOWS", ClusterType.AG, {"STANDARD": "Standard"}, "STANDARD"
            ),
            "MYSQL": Rdbms(
                "MYSQL",
                "MySQL",
                "UBUNTU",
                ClusterType.INNODB,
                {"STANDAARD": "Standaard"},
                "STANDAARD",
            ),
        },
        type_lb={
            "F5": TypeLb("F5", "F5"),
            "EDGE_DEZI": TypeLb("EDGE_DEZI", "Edge tenant DEZI(10000111)", "10000111"),
            "EDGE_OLAV": TypeLb("EDGE_OLAV", "Edge tenant OLAV(10000141)", "10000141"),
        },
        keuzelijst_labels={
            "omgeving": {"O": "Ontwikkel", "T": "Test", "A": "Acceptatie", "P": "Productie"},
            "database_rol": {"OLTP": "OLTP", "RAPPORTAGE": "Rapportage"},
            "portaal_type": {
                "PORTAAL": "Portaal",
                "RESTAPI": "RestAPI",
                "SOAPSERVICE": "SoapService",
            },
        },
        standaardwaarden={
            Keuzelijst.TIER_BLOCK_STORAGE: "TIER1",
            Keuzelijst.SERVER_POORT: "443",
            Keuzelijst.AG_LISTENER_POORT: "1433",
        },
    )


@pytest.fixture(scope="session")
def refdata() -> ReferenceData:
    return build_refdata()


@pytest.fixture(scope="session")
def regelset() -> Regelset:
    return parse_regelset(regelset_definities())


@pytest.fixture
def definities() -> dict[RegelCode, tuple[int, dict[str, Any]]]:
    """Een verse, wijzigbare kopie van de definities van versie 1."""
    return copy.deepcopy(regelset_definities())
