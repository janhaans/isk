"""Weblaag: authenticatie, rollen, CSRF, headers, foutpagina's en productschermen.

FR-001 t/m FR-009, FR-100, FR-101, FR-130 t/m FR-133, NFR-011, NFR-012, NFR-015, NFR-016,
NFR-033, NFR-036.
"""

import re
from pathlib import Path

import pytest
from flask import Flask
from flask.testing import FlaskClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker
from tests.integration.conftest import make_actor
from tests.integration.web_helpers import csrf, login, make_app

from isk.domain.codes import Rol
from isk.persistence.db import create_db_engine
from isk.persistence.migrate import MigrationStateError
from isk.services.products import ProductInvoer, create_product

BEHEERDER, INVOERDER, LEZER = "DOMEIN\\beheerder", "DOMEIN\\invoerder", "DOMEIN\\lezer"


@pytest.fixture
def app(engine: Engine, seeded: sessionmaker[Session], tmp_path: Path) -> Flask:
    for rol in Rol:
        make_actor(seeded, rol)
    return make_app(engine, tmp_path)


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


@pytest.fixture
def ada(seeded: sessionmaker[Session]) -> str:
    actor = make_actor(seeded, Rol.INVOERDER)
    return create_product(seeded, actor, ProductInvoer("Test ADA", "tstada", "ALGEMEEN"))


def _post(client: FlaskClient, pad: str, data: dict[str, str]) -> object:
    return client.post(pad, data={"csrf_token": csrf(client), **data})


# --- authenticatie en rollen ------------------------------------------------------------


def test_fr131_dev_modus_zonder_aanmelding_gaat_naar_aanmeldpagina(client: FlaskClient) -> None:
    antwoord = client.get("/producten")
    assert antwoord.status_code == 302
    assert "/dev/aanmelden" in antwoord.headers["Location"]


def test_fr131_aanmelden_in_dev_modus_maakt_lezer(client: FlaskClient) -> None:
    pagina = client.get("/dev/aanmelden").get_data(as_text=True)
    assert "ontwikkelmodus" in pagina
    token = csrf(client, "/dev/aanmelden")
    antwoord = client.post(
        "/dev/aanmelden",
        data={"csrf_token": token, "gebruikersnaam": "DOMEIN\\nieuw", "volgende": "/producten"},
    )
    assert antwoord.status_code == 302
    assert antwoord.headers["Location"] == "/producten"
    assert "DOMEIN\\nieuw (Lezer)" in client.get("/producten").get_data(as_text=True)


def test_fr131_aanmelden_weigert_externe_doorverwijzing_en_lege_naam(client: FlaskClient) -> None:
    token = csrf(client, "/dev/aanmelden")
    leeg = client.post("/dev/aanmelden", data={"csrf_token": token, "gebruikersnaam": " "})
    assert "Gebruikersnaam moet" in leeg.get_data(as_text=True)
    extern = client.post(
        "/dev/aanmelden",
        data={"csrf_token": token, "gebruikersnaam": "x", "volgende": "//evil.example"},
    )
    assert extern.headers["Location"] == "/producten"


def test_fr131_afmelden(client: FlaskClient) -> None:
    login(client, LEZER)
    antwoord = _post(client, "/dev/afmelden", {})
    assert antwoord.status_code == 302  # type: ignore[attr-defined]
    assert client.get("/producten").status_code == 302


@pytest.fixture
def header_client(engine: Engine, seeded: sessionmaker[Session], tmp_path: Path) -> FlaskClient:
    make_actor(seeded, Rol.INVOERDER)
    return make_app(engine, tmp_path, mode="header").test_client()


def test_fr130_header_van_vertrouwde_proxy_meldt_gebruiker_aan(
    header_client: FlaskClient,
) -> None:
    antwoord = header_client.get(
        "/producten",
        headers={"X-ISK-Remote-User": INVOERDER},
        environ_base={"REMOTE_ADDR": "127.0.0.1"},
    )
    assert antwoord.status_code == 200
    assert "(Invoerder)" in antwoord.get_data(as_text=True)


def test_nfr015_header_van_ander_adres_geeft_403(header_client: FlaskClient) -> None:
    antwoord = header_client.get(
        "/producten",
        headers={"X-ISK-Remote-User": INVOERDER},
        environ_base={"REMOTE_ADDR": "10.0.0.5"},
    )
    assert antwoord.status_code == 403
    assert "reverse proxy" in antwoord.get_data(as_text=True)


def test_fr130_zonder_header_geen_toegang(header_client: FlaskClient) -> None:
    antwoord = header_client.get("/producten", environ_base={"REMOTE_ADDR": "127.0.0.1"})
    assert antwoord.status_code == 403


def test_fr131_dev_aanmeldpagina_bestaat_niet_in_header_modus(
    header_client: FlaskClient,
) -> None:
    antwoord = header_client.get("/dev/aanmelden", environ_base={"REMOTE_ADDR": "127.0.0.1"})
    assert antwoord.status_code == 404


def test_nfr012_lezer_krijgt_403_op_elke_wijzigende_route(
    app: Flask, client: FlaskClient, ada: str
) -> None:
    login(client, LEZER)
    token = csrf(client)
    routes = [
        r
        for r in app.url_map.iter_rules()
        if "POST" in (r.methods or set()) and not r.endpoint.startswith("auth.")
    ]
    assert routes, "er zijn wijzigende routes"
    for regel in routes:
        pad = regel.rule.replace("<product_code>", ada).replace("<int:object_id>", "1")
        pad = re.sub(r"<any\((\w+)[^)]*\):\w+>", r"\1", pad)
        antwoord = client.post(pad, data={"csrf_token": token})
        assert antwoord.status_code == 403, regel.rule


@pytest.mark.parametrize(
    ("gebruiker", "wijzigen", "verwijderen"),
    [(LEZER, False, False), (INVOERDER, True, False), (BEHEERDER, True, True)],
)
def test_fr133_knoppen_alleen_zichtbaar_met_de_juiste_rol(
    client: FlaskClient, ada: str, gebruiker: str, wijzigen: bool, verwijderen: bool
) -> None:
    login(client, gebruiker)
    pagina = client.get(f"/producten/{ada}").get_data(as_text=True)
    assert ("Wijzigen</a>" in pagina) is wijzigen
    assert ("Product verwijderen</a>" in pagina) is verwijderen
    assert ("Nieuw product" in client.get("/producten").get_data(as_text=True)) is wijzigen


# --- beveiliging en fouten -----------------------------------------------------------


def test_nfr011_post_zonder_csrf_token_wordt_geweigerd(client: FlaskClient) -> None:
    login(client, INVOERDER)
    antwoord = client.post("/producten/nieuw", data={"productnaam": "X"})
    assert antwoord.status_code == 400
    assert "Formulier verlopen" in antwoord.get_data(as_text=True)


def test_nfr016_beveiligingsheaders_en_request_id(client: FlaskClient) -> None:
    antwoord = client.get("/dev/aanmelden")
    assert antwoord.headers["Content-Security-Policy"].startswith("default-src 'self'")
    assert antwoord.headers["X-Content-Type-Options"] == "nosniff"
    assert antwoord.headers["X-Frame-Options"] == "DENY"
    assert antwoord.headers["Referrer-Policy"] == "same-origin"
    assert len(antwoord.headers["X-Request-ID"]) == 12


def test_nfr036_onbekende_pagina_geeft_nederlandse_foutpagina(client: FlaskClient) -> None:
    login(client, LEZER)
    antwoord = client.get("/producten/bestaatniet")
    assert antwoord.status_code == 404
    tekst = antwoord.get_data(as_text=True)
    assert "Product bestaatniet bestaat niet." in tekst
    assert antwoord.headers["X-Request-ID"] in tekst
    assert "De gevraagde pagina bestaat niet." in client.get("/nergens").get_data(as_text=True)


def test_nfr036_onverwachte_fout_wordt_gelogd_met_stacktrace(
    app: Flask, client: FlaskClient, tmp_path: Path
) -> None:
    def kapot() -> str:
        raise RuntimeError("boem")

    app.add_url_rule("/kapot", "kapot", kapot)
    login(client, LEZER)
    antwoord = client.get("/kapot")
    assert antwoord.status_code == 500
    assert "onverwachte fout" in antwoord.get_data(as_text=True)
    log = (tmp_path / "logs" / "isk.log").read_text(encoding="utf-8")
    assert "RuntimeError: boem" in log
    assert antwoord.headers["X-Request-ID"] in log


def test_nfr033_app_start_niet_op_verouderde_database(tmp_path: Path) -> None:
    leeg = create_db_engine(tmp_path / "leeg" / "isk.sqlite")
    with pytest.raises(MigrationStateError):
        make_app(leeg, tmp_path)
    leeg.dispose()


def test_root_verwijst_naar_productoverzicht(client: FlaskClient) -> None:
    login(client, LEZER)
    assert client.get("/").headers["Location"] == "/producten"


# --- productschermen ----------------------------------------------------------------


def test_s02_product_aanmaken_via_formulier(client: FlaskClient) -> None:
    login(client, INVOERDER)
    assert "Nieuw product" in client.get("/producten/nieuw").get_data(as_text=True)
    antwoord = _post(
        client,
        "/producten/nieuw",
        {"productnaam": "Olav test", "product_code": " TSTOLAV ", "kavel": "OLAV"},
    )
    assert antwoord.headers["Location"] == "/producten/tstolav"  # type: ignore[attr-defined]
    pagina = client.get("/producten/tstolav").get_data(as_text=True)
    assert "Product tstolav is aangemaakt." in pagina
    assert "10000141 OLAV" in pagina
    assert "Automatisch ingevuld" not in pagina
    assert "(geen)" not in pagina  # een leeg veld blijft leeg


def test_fr005_verversen_toont_tenants_van_de_gekozen_kavel(client: FlaskClient) -> None:
    login(client, INVOERDER)
    antwoord = _post(
        client,
        "/producten/nieuw",
        {"productnaam": "X", "product_code": "x1", "kavel": "ADR", "actie": "verversen"},
    )
    pagina = antwoord.get_data(as_text=True)  # type: ignore[attr-defined]
    keuzelijst = pagina.split('<select id="tenant_ap"')[1].split("</select>")[0]
    assert "10000087 VWS" in keuzelijst
    assert "10000141 OLAV (hoort niet bij deze kavel)" in keuzelijst
    assert 'value="x1"' in pagina


def test_fr005_tenants_zijn_ingevuld_zodra_de_kavel_bekend_is(client: FlaskClient) -> None:
    login(client, INVOERDER)
    basis = {"productnaam": "X", "product_code": "x1", "kavel": "ALGEMEEN"}
    antwoord = _post(client, "/producten/nieuw", {**basis, "actie": "verversen"})
    pagina = antwoord.get_data(as_text=True)  # type: ignore[attr-defined]
    # De automatische waarde staat gewoon in de lijst; de lege code houdt haar automatisch.
    assert '<option value="" selected>10000083 VGA</option>' in pagina
    assert '<option value="" selected>10000067 O/T</option>' in pagina
    _post(client, "/producten/nieuw", {**basis, "tenant_ap": "GEEN"})
    detail = client.get("/producten/x1").get_data(as_text=True)
    assert "Tenant_AP ontbreekt" not in detail
    formulier = client.get("/producten/x1/wijzigen").get_data(as_text=True)
    assert '<option value="GEEN" selected>geen</option>' in formulier
    assert '<option value="" selected>geen</option>' in formulier


def test_nfr041_schermen_tonen_geen_regelcodes(client: FlaskClient, ada: str) -> None:
    login(client, INVOERDER)
    vms = f"/producten/{ada}/vms"
    vm = {"server_naam": "MS-APPB-A01", "omgeving": "A", "versie_teller": "1"}
    vm |= {"beheer": "MANAGED", "os_versie": "2022"}
    _post(client, f"{vms}/nieuw", vm)
    formulier = _post(client, f"{vms}/nieuw", {**vm, "actie": "verversen"})
    paginas = [
        client.get(pad).get_data(as_text=True)
        for pad in (
            "/dev/aanmelden",
            "/producten",
            "/producten/nieuw",
            f"/producten/{ada}",
            f"/producten/{ada}/wijzigen",
            f"{vms}?omgeving_tab=A",
            f"/producten/{ada}/file-shares/nieuw",
        )
    ] + [formulier.get_data(as_text=True)]  # type: ignore[attr-defined]
    assert "vallen buiten de ISK" in paginas[5]
    for pagina in paginas:
        tekst = re.sub(r"<[^>]+>", " ", pagina)
        assert re.findall(r"\b(?:DR|FR|NFR|VR|AR|NC|KT|RD)-\d+", tekst) == []


def test_ar10_afwijkende_product_code_werkt_in_alle_webadressen(client: FlaskClient) -> None:
    login(client, INVOERDER)
    gegevens = {"productnaam": "X", "product_code": "1 a?#&", "kavel": "ALGEMEEN"}
    antwoord = _post(client, "/producten/nieuw", gegevens)
    pad = antwoord.headers["Location"]  # type: ignore[attr-defined]
    assert "Product_code wijkt af van het formaat" in client.get(pad).get_data(as_text=True)
    formulier = client.get(f"{pad}/wijzigen").get_data(as_text=True)
    assert f'hx-post="{pad}/wijzigen"' in formulier.replace("&amp;", "&").replace("%26", "&")
    assert client.get(f"{pad}/vms").status_code == 200


def test_s02_fouten_worden_bij_het_formulier_getoond(client: FlaskClient) -> None:
    login(client, INVOERDER)
    antwoord = _post(client, "/producten/nieuw", {"productnaam": "", "product_code": "1"})
    pagina = antwoord.get_data(as_text=True)  # type: ignore[attr-defined]
    assert "Opslaan is niet gelukt" in pagina
    assert "Productnaam is verplicht." in pagina
    assert "Kavel is verplicht." in pagina


def test_s01_overzicht_toont_het_product(client: FlaskClient, ada: str) -> None:
    login(client, LEZER)
    pagina = client.get("/producten?pagina=x").get_data(as_text=True)
    assert f">{ada}</a>" in pagina
    assert "Test ADA" in pagina


def test_fr008_kavelwissel_via_formulier_vraagt_bevestiging(client: FlaskClient, ada: str) -> None:
    login(client, INVOERDER)
    formulier = client.get(f"/producten/{ada}/wijzigen").get_data(as_text=True)
    assert 'name="versie_teller" value="1"' in formulier
    gegevens = {
        "productnaam": "Test ADA",
        "product_code": ada,
        "kavel": "OLAV",
        "tenant_ap": "10000083",
        "versie_teller": "1",
    }
    impact = _post(client, f"/producten/{ada}/wijzigen", gegevens)
    tekst = impact.get_data(as_text=True)  # type: ignore[attr-defined]
    assert "Bevindingen die ontstaan" in tekst
    assert "hoort niet bij kavel OLAV" in tekst
    bevestigd = _post(client, f"/producten/{ada}/wijzigen", {**gegevens, "bevestigd": "ja"})
    assert bevestigd.headers["Location"] == f"/producten/{ada}"  # type: ignore[attr-defined]
    detail = client.get(f"/producten/{ada}").get_data(as_text=True)
    assert "hoort niet bij kavel OLAV" in detail


def test_fr008_verversen_en_fouten_bij_wijzigen(client: FlaskClient, ada: str) -> None:
    login(client, INVOERDER)
    basis = {"productnaam": "Test ADA", "product_code": ada, "versie_teller": "1"}
    ververst = _post(
        client, f"/producten/{ada}/wijzigen", {**basis, "kavel": "ADR", "actie": "verversen"}
    )
    assert "10000087 VWS" in ververst.get_data(as_text=True)  # type: ignore[attr-defined]
    fout = _post(client, f"/producten/{ada}/wijzigen", {**basis, "kavel": "OT"})
    assert "Tenant_AP is verplicht." in fout.get_data(as_text=True)  # type: ignore[attr-defined]


def test_nfr021_gelijktijdige_wijziging_via_formulier_geeft_409(
    client: FlaskClient, ada: str
) -> None:
    login(client, INVOERDER)
    antwoord = _post(
        client,
        f"/producten/{ada}/wijzigen",
        {"productnaam": "X", "product_code": ada, "kavel": "ALGEMEEN", "versie_teller": "7"},
    )
    assert antwoord.status_code == 409  # type: ignore[attr-defined]
    assert "intussen door iemand anders" in antwoord.get_data(as_text=True)  # type: ignore[attr-defined]


def test_fr100_fr101_product_verwijderen_via_formulier(client: FlaskClient, ada: str) -> None:
    login(client, BEHEERDER)
    overzicht = client.get(f"/producten/{ada}/verwijderen").get_data(as_text=True)
    assert "Typ de Product_code om te bevestigen" in overzicht
    assert "Regels in de regelset: 13" in overzicht
    fout = _post(
        client, f"/producten/{ada}/verwijderen", {"bevestiging": "x", "versie_teller": "1"}
    )
    assert "komt niet overeen" in fout.get_data(as_text=True)  # type: ignore[attr-defined]
    goed = _post(
        client, f"/producten/{ada}/verwijderen", {"bevestiging": ada, "versie_teller": "1"}
    )
    assert goed.headers["Location"] == "/producten"  # type: ignore[attr-defined]
    pagina = client.get("/producten").get_data(as_text=True)
    assert f"Product {ada} en al zijn gegevens zijn verwijderd." in pagina
    assert client.get(f"/producten/{ada}").status_code == 404
