"""Schermen voor databases, clusters en loadbalancers (S-03; FR-024, FR-027, FR-048, FR-056)."""

import re
from pathlib import Path

import pytest
from flask.testing import FlaskClient
from sqlalchemy import Engine
from tests.integration.conftest import make_actor
from tests.integration.infra_helpers import MSSQL, database, dbs_vms, lb, pagina
from tests.integration.vm_helpers import ADA, Fabriek, maak, teller, vm
from tests.integration.web_helpers import csrf, login, make_app
from werkzeug.test import TestResponse

from isk.domain.codes import Rol
from isk.services.context import Actor

BASIS = "/producten/tstada"
DB = f"{BASIS}/databases"
CODES = re.compile(r"\b(?:DR|VR|FR|NC|AR|RD|KT|NFR)-\d{2,3}\b")


@pytest.fixture
def ada(seeded: Fabriek, invoerder: Actor) -> Fabriek:
    for rol in Rol:
        make_actor(seeded, rol)
    maak(seeded, invoerder, ADA)
    return seeded


@pytest.fixture
def client(engine: Engine, ada: Fabriek, tmp_path: Path) -> FlaskClient:
    client = make_app(engine, tmp_path).test_client()
    login(client, "DOMEIN\\invoerder")
    return client


def _tekst(antwoord: TestResponse) -> str:
    return antwoord.get_data(as_text=True)


def _tab(omgeving: str) -> str:
    return f"{DB}?omgeving_tab={omgeving}"


def _haal(client: FlaskClient, pad: str) -> str:
    """Haal een pagina op en controleer dat er geen PRD-codes op staan (NFR-041)."""
    antwoord = client.get(pad)
    assert antwoord.status_code == 200, pad
    tekst = _tekst(antwoord)
    zichtbaar = re.sub(r"<[^>]+>", " ", tekst)
    assert not CODES.search(zichtbaar)
    return tekst


def _post(client: FlaskClient, ada: Fabriek, pad: str, **data: object) -> TestResponse:
    stand = teller(ada, "tstada")
    return client.post(pad, data={"csrf_token": csrf(client), "versie_teller": stand, **data})


def test_us0303_toevoegen_in_vier_omgevingen(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    leeg = _haal(client, f"{DB}/nieuw")
    assert "alle_omgevingen" not in leeg
    assert "Servers per omgeving" not in leeg
    assert 'id="database_naam"' not in leeg
    assert "aria-invalid" not in leeg
    volgorde = ("database_rol", "database_suffix", "beheer", "</fieldset>", "rdbms", "rdbms_versie")
    plekken = [leeg.index(v if v.startswith("<") else f'id="{v}"') for v in volgorde]
    assert plekken == sorted(plekken)
    voorbeeld = _tekst(_post(client, ada, f"{DB}/nieuw", actie="verversen", **MSSQL))
    assert "<table" not in voorbeeld
    assert re.search(
        r'type="radio" id="database_server_O-1" name="\w+" value="" checked', voorbeeld
    )
    assert 'name="cluster_members_P" value="MS-DBSP-A92" checked' in voorbeeld
    leden = {"servers_voor": "OLTP:MSSQL", "cluster_members_A": ["MS-DBSA-A91", "MS-DBSA-A92"]}
    velden = {**MSSQL, **leden, "cluster_members_P": "MS-DBSP-A91"}
    antwoord = _post(client, ada, f"{DB}/nieuw", actie="opslaan", omgeving_tab="A", **velden)
    assert antwoord.headers["Location"] == _tab("A")
    assert "TSTADA_DEV, TSTADA_TST, TSTADA_ACC, TSTADA_PRD zijn opgeslagen." in _haal(
        client, _tab("A")
    )
    acceptatie, productie = _haal(client, _tab("A")), _haal(client, _tab("P"))
    assert "TSTADA_AGLA" in acceptatie
    assert "MS-DBSA-A91, MS-DBSA-A92" in acceptatie
    assert "TSTADA_AGLP" in productie
    assert "MS-DBSP-A92" not in productie


def test_s03_databases_en_clusters_per_omgeving(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada", database_suffix="LOG")
    namen = {"O": "DEV", "T": "TST", "A": "ACC", "P": "PRD"}
    for code, deel in namen.items():
        tekst = _haal(client, _tab(code))
        tabbladen = re.findall(r'<a( aria-current="page")? href="[^"]+">([OTAP] \(\d\))</a>', tekst)
        assert [naam for _, naam in tabbladen] == ["O (2)", "T (2)", "A (2)", "P (2)"]
        assert [naam[0] for actief, naam in tabbladen if actief] == [code]
        rijen = re.findall(r'<th scope="row">(\w+)', tekst)
        ags = ["TSTADA_AG", "TSTADA_LOG_AG"] if code in "AP" else []
        assert rijen == [f"TSTADA_{deel}", f"TSTADA_LOG_{deel}", *ags]
        assert ("Availability Groups" in tekst) is (code in "AP")
        # FR-048: ook binnen één omgeving gelden toevoegen en verwijderen voor alle vier.
        assert "+ Database toevoegen (O, T, A en P)</a>" in tekst
        assert tekst.count(">Verwijderen (O, T, A en P)<") == 2
        # Elke link onthoudt de omgeving, zodat de gebruiker daar weer terugkomt.
        links = re.findall(r'href="([^"]+/(?:nieuw|wijzigen|verwijderen)[^"]*)"', tekst)
        assert links
        assert all(link.endswith(f"?omgeving_tab={code}") for link in links)
    assert 'aria-current="page" href="/producten/tstada/databases?omgeving_tab=O"' in _haal(
        client, DB
    )


def test_s03_oltp_en_rapportage_staan_in_eigen_tabellen(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    assert "Er zijn nog geen databases in deze omgeving." in _tekst(client.get(DB))
    dbs_vms(ada, invoerder, "tstada")
    for letter in "OTAP":
        vm(ada, invoerder, "tstada", f"MS-DBE{letter}-A91")
    database(ada, invoerder, "tstada")
    alleen_oltp = _tekst(client.get(DB))
    assert "OLTP-databases" in alleen_oltp
    assert "Rapportage-databases" not in alleen_oltp
    database(ada, invoerder, "tstada", database_rol="RAPPORTAGE")
    tekst = _tekst(client.get(DB))
    _, oltp, rapportage = re.split(r"<h2>(?:OLTP|Rapportage)-databases</h2>", tekst)
    rapportage = rapportage.split("</table>")[0]
    assert re.findall(r'<th scope="row">(\w+)', oltp) == ["TSTADA_DEV"]
    assert re.findall(r'<th scope="row">(\w+)', rapportage) == ["TSTADA_REPORTING_DEV"]
    assert '<th scope="col">Cluster</th>' in oltp
    assert '<th scope="col">Cluster</th>' not in rapportage


def test_dr024_een_server_kiezen_met_een_keuzerondje(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    vm(ada, invoerder, "tstada", "MS-DBSO-A92")
    pad, basis = f"{DB}/nieuw", {**MSSQL, "servers_voor": "OLTP:MSSQL"}
    leden = {"cluster_members_A": "MS-DBSA-A91", "cluster_members_P": "MS-DBSP-A91"}
    geweigerd = _tekst(_post(client, ada, pad, actie="opslaan", **basis, **leden))
    assert "Kies een server in Ontwikkel." in geweigerd
    assert '<fieldset class="veld fout">' in geweigerd
    keuze = {"database_server_O": "MS-DBSO-A92", "database_server_T": ""}
    tekst = _tekst(_post(client, ada, pad, actie="verversen", **basis, **leden, **keuze))
    assert 'value="MS-DBSO-A92" checked' in tekst
    assert "MS-DBSP-A91" not in re.findall(r'name="database_server_O" value="([^"]*)"', tekst)
    _post(client, ada, pad, actie="opslaan", **basis, **leden, **keuze)
    servers = [pagina(ada, "tstada", o).databases[0].labels["database_server"] for o in "OT"]
    assert servers == ["MS-DBSO-A92", "MS-DBST-A91"]


def test_fr056_servers_van_een_ander_rdbms_vervallen(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    oud = {"servers_voor": "OLTP:MYSQL", "cluster_members_P": "LX-DBSP-A91"}
    tekst = _tekst(_post(client, ada, f"{DB}/nieuw", actie="verversen", **MSSQL, **oud))
    assert 'name="cluster_members_P" value="MS-DBSP-A91" checked' in tekst
    assert "LX-DBSP-A91" not in tekst


def test_fr063_geen_melding_over_een_versie_tijdens_het_invullen(
    client: FlaskClient, ada: Fabriek
) -> None:
    velden = {k: v for k, v in MSSQL.items() if k != "rdbms_versie"}
    tekst = _tekst(_post(client, ada, f"{DB}/nieuw", actie="verversen", **velden))
    assert "RDBMS_versie ontbreekt" not in tekst
    assert "nog geen OLTP-databaseserver (een Windows-VM met DBS in de Server_naam) in" in tekst
    rapportage = {**MSSQL, "database_rol": "RAPPORTAGE"}
    tekst_rapportage = _tekst(_post(client, ada, f"{DB}/nieuw", actie="verversen", **rapportage))
    assert "nog geen rapportage-databaseserver (een Windows-VM met DBE" in tekst_rapportage
    assert f"{BASIS}/vms/nieuw?omgeving_tab=P" in tekst


def test_fr063_leeg_verplicht_veld_krijgt_een_rode_rand(client: FlaskClient, ada: Fabriek) -> None:
    tekst = _tekst(_post(client, ada, f"{DB}/nieuw", actie="opslaan"))
    assert "Opslaan is niet gelukt" in tekst
    assert "RDBMS_versie is verplicht." in tekst
    assert tekst.count('aria-invalid="true"') == 3
    assert pagina(ada, "tstada").databases == ()


def test_fr024_fr027_database_wijzigen_en_terugzetten(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    db_id = pagina(ada, "tstada", "O").databases[0].id
    pad = f"{DB}/{db_id}/wijzigen"
    formulier = _haal(client, f"{pad}?omgeving_tab=O")
    assert '<input type="hidden" name="omgeving_tab" value="O">' in formulier
    assert f'<a href="{_tab("O")}">Annuleren</a>' in formulier
    assert "Deze gegevens liggen vast." in formulier
    for vast in ("database_naam", "omgeving", "database_rol", "database_suffix", "rdbms"):
        assert f'id="{vast}"' not in formulier
    assert '<option value="MS-DBSO-A91" selected>' in formulier
    velden = {"rdbms_versie": "2025", "database_server": "MS-DBSO-A91", "beheer": "MANAGED"}
    antwoord = _post(client, ada, pad, actie="opslaan", database_naam="eigen_db", **velden)
    assert antwoord.status_code == 302
    tabel = _haal(client, DB)
    assert "EIGEN_DB" not in tabel
    assert "<td>2025</td>" in tabel
    terug = f"{BASIS}/database/{db_id}/terugzetten"
    assert f"{terug}?veld=beheer" in _haal(client, pad)
    assert "Unmanaged" in _haal(client, f"{terug}?veld=beheer")
    _post(client, ada, terug, veld="beheer")
    assert "<td>Managed</td>" not in _haal(client, DB)


def test_dr020_afwijkende_naam_invullen(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    pad = f"{DB}/nieuw"
    assert "na het opslaan niet meer te wijzigen" in _haal(client, pad)
    tekst = _tekst(_post(client, ada, pad, actie="verversen", **MSSQL))
    assert 'id="database_naam_P"' in tekst
    assert 'placeholder="TSTADA_PRD"' in tekst
    _post(client, ada, pad, actie="opslaan", database_naam_P="oude_db", **MSSQL)
    assert "OUDE_DB" in _haal(client, _tab("P"))


def test_fr048_database_verwijderen_na_bevestiging(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    pad = f"{DB}/{pagina(ada, 'tstada').databases[0].id}/verwijderen"
    bevestiging = _haal(client, pad)
    assert "<li>TSTADA_DEV</li>" in bevestiging
    assert ">Verwijderen (O, T, A en P)</button>" in bevestiging
    assert "Ook AG TSTADA_AG in Acceptatie en AG TSTADA_AG in Productie verdwijnen" in bevestiging
    weg = _post(client, ada, f"{pad}?omgeving_tab=P")
    assert weg.headers["Location"] == _tab("P")
    leeg = _haal(client, _tab("P"))
    assert "Verwijderd: TSTADA_DEV, TSTADA_TST, TSTADA_ACC, TSTADA_PRD." in leeg
    assert "Er zijn nog geen databases in deze omgeving." in leeg


def test_fr042_vm_met_database_toont_uitleg_in_plaats_van_een_knop(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    tabel = _haal(client, f"{BASIS}/vms?omgeving_tab=O")
    gevonden = re.search(r"/vms/(\d+)/ontkoppelen", tabel)
    assert gevonden
    pad = f"{BASIS}/vms/{gevonden[1]}/ontkoppelen"
    tekst = _haal(client, pad)
    assert "Op deze VM staat TSTADA_DEV." in tekst
    assert "Ja, verwijder" not in tekst
    _post(client, ada, pad, bevestigd="ja")
    assert "MS-DBSO-A91" in _haal(client, f"{BASIS}/vms?omgeving_tab=O")


def test_us0304_loadbalancer_aanvullen_en_opruimen(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    lbs = f"{BASIS}/loadbalancers?omgeving_tab=P"
    assert "geen loadbalancers" in _haal(client, lbs)
    vm(ada, invoerder, "tstada", "MS-WEBP-A01")
    assert "tstada-productie-fe" in _haal(client, lbs)
    lb_id = lb(ada, "tstada", "tstada-productie-fe").id
    pad = f"{BASIS}/loadbalancer/{lb_id}/wijzigen"
    formulier = _haal(client, pad)
    assert re.search(r'name="server_pool" value="MS-WEBP-A01" checked', formulier)
    geweigerd = _tekst(_post(client, ada, pad, type_lb="ONBEKEND", server_pool="MS-WEBP-A01"))
    assert "bestaat niet of is gedeactiveerd" in geweigerd
    antwoord = _post(client, ada, f"{pad}?omgeving_tab=P", lb_vip="192.0.2.10")
    assert antwoord.headers["Location"] == lbs
    tabel = _haal(client, lbs)
    assert "192.0.2.10" in tabel
    assert "heeft geen servers in de pool" in tabel
    assert f"loadbalancer/{lb_id}/verwijderen" not in tabel
    terug = f"{BASIS}/loadbalancer/{lb_id}/terugzetten"
    assert "MS-WEBP-A01" in _haal(client, f"{terug}?veld=server_pool")
    vm_id = pagina(ada, "tstada").loadbalancers and _vm_id(client)
    _post(client, ada, f"{BASIS}/vms/{vm_id}/ontkoppelen", bevestigd="ja", verwijderen="ja")
    assert f"loadbalancer/{lb_id}/verwijderen" in _haal(client, lbs)
    weg = f"{BASIS}/loadbalancer/{lb_id}/verwijderen"
    assert "verdwijnen definitief" in _haal(client, weg)
    _post(client, ada, weg)
    assert "geen loadbalancers" in _haal(client, lbs)


def _vm_id(client: FlaskClient) -> str:
    gevonden = re.search(
        r"/vms/(\d+)/ontkoppelen", _tekst(client.get(f"{BASIS}/vms?omgeving_tab=P"))
    )
    assert gevonden
    return gevonden.group(1)


def test_dr028_ag_formulier_toont_database_en_leden(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    database(ada, invoerder, "tstada")
    ag = pagina(ada, "tstada").availability_groups[0]
    formulier = _haal(client, f"{BASIS}/availability_group/{ag.id}/wijzigen")
    assert "TSTADA_PRD (P)" in formulier
    assert re.search(r'name="cluster_members" value="MS-DBSP-A92" checked', formulier)
    assert "MS-DBSO-A91" not in formulier
    pad = f"{BASIS}/availability_group/{ag.id}/wijzigen?omgeving_tab=P"
    assert f'<a href="{_tab("P")}">Annuleren</a>' in _haal(client, pad)
    velden = {
        "databases": str(pagina(ada, "tstada").databases[0].id),
        "ag_listener_vip": "192.0.2.9",
    }
    antwoord = _post(client, ada, pad, cluster_members="MS-DBSP-A91", **velden)
    assert antwoord.headers["Location"] == _tab("P")
    terug = re.search(r'href="([^"]+/terugzetten[^"]+)"', _haal(client, pad))
    assert terug
    assert terug[1].endswith("omgeving_tab=P")


def test_fr130_lezer_ziet_wel_maar_wijzigt_niet(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    vm(ada, invoerder, "tstada", "MS-WEBP-A01")
    database(ada, invoerder, "tstada")
    db_id = pagina(ada, "tstada").databases[0].id
    lb_id = pagina(ada, "tstada").loadbalancers[0].id
    login(client, "DOMEIN\\lezer")
    tabel = _haal(client, DB)
    assert "Wijzigen" not in tabel
    assert "Database toevoegen" not in tabel
    assert "Wijzigen" not in _haal(client, f"{BASIS}/loadbalancers")
    for pad in (
        f"{DB}/nieuw",
        f"{DB}/{db_id}/wijzigen",
        f"{DB}/{db_id}/verwijderen",
        f"{BASIS}/loadbalancer/{lb_id}/wijzigen",
        f"{BASIS}/loadbalancer/{lb_id}/verwijderen",
        f"{BASIS}/loadbalancer/{lb_id}/terugzetten",
    ):
        assert client.get(pad).status_code == 403, pad


def test_nfr041_onbekend_onderdeel_geeft_404(client: FlaskClient) -> None:
    for pad in ("databases/99/wijzigen", "loadbalancer/99/wijzigen", "vm/1/terugzetten"):
        assert client.get(f"{BASIS}/{pad}").status_code == 404, pad


def _optioneel(tekst: str) -> set[str]:
    """De velden met "(optioneel)" in hun label."""
    labels = re.findall(r'<label for="([^"]+)">(.*?)</label>', tekst, re.DOTALL)
    assert labels
    return {naam for naam, label in labels if "(optioneel)" in label}


def test_fr063_optionele_velden_zijn_herkenbaar_op_elk_formulier(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    kubernetes = {"kubernetes_cluster_ota", "kubernetes_cluster_p"}
    assert _optioneel(_haal(client, "/producten/nieuw")) == {"tenant_ot", *kubernetes}
    vm_velden = {"vlan"}
    assert _optioneel(_haal(client, f"{BASIS}/vms/nieuw")) == vm_velden
    assert _optioneel(_haal(client, f"{BASIS}/file-shares/nieuw")) == set()
    assert _optioneel(_haal(client, f"{DB}/nieuw")) == {"database_suffix"}
    vm_id = vm(ada, invoerder, "tstada", "MS-WEBP-A01")
    database(ada, invoerder, "tstada")
    stand = pagina(ada, "tstada")
    assert _optioneel(_haal(client, f"{BASIS}/vms/{vm_id}/wijzigen")) == vm_velden
    lb_pad = f"{BASIS}/loadbalancer/{stand.loadbalancers[0].id}/wijzigen"
    assert _optioneel(_haal(client, lb_pad)) == {"lb_vip"}
    ag_pad = f"{BASIS}/availability_group/{stand.availability_groups[0].id}/wijzigen"
    assert _optioneel(_haal(client, ag_pad)) == {"ag_listener_vip"}


def test_vr009_suffix_is_niet_optioneel_bij_een_tweede_oltp_database(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    dbs_vms(ada, invoerder, "tstada")
    pad = f"{DB}/nieuw"
    eerste = _tekst(_post(client, ada, pad, actie="verversen", **MSSQL))
    assert _optioneel(eerste) == {"database_suffix"}
    database(ada, invoerder, "tstada")
    tweede = _tekst(_post(client, ada, pad, actie="verversen", **MSSQL))
    assert _optioneel(tweede) == set()
    assert "bestaat al" not in tweede
    rapportage = {**MSSQL, "database_rol": "RAPPORTAGE"}
    assert _optioneel(_tekst(_post(client, ada, pad, actie="verversen", **rapportage)))
    geweigerd = _tekst(_post(client, ada, pad, actie="opslaan", **MSSQL))
    assert "Er is al een OLTP-database zonder Database_suffix." in geweigerd
    suffix = re.search(r'<input id="database_suffix".*?>', geweigerd, re.DOTALL)
    assert suffix
    assert 'aria-invalid="true"' in suffix[0]


def test_s03_loadbalancers_per_omgeving_en_tier(
    client: FlaskClient, ada: Fabriek, invoerder: Actor
) -> None:
    basis = f"{BASIS}/loadbalancers"

    def tabbladen(tekst: str) -> list[tuple[bool, str]]:
        gevonden = re.findall(r'<a( aria-current="page")? href="[^"]+">([OTAP] \(\d\))</a>', tekst)
        return [(bool(actief), naam) for actief, naam in gevonden]

    leeg = _haal(client, basis)  # zonder keuze opent Acceptatie: O en T hebben er geen
    assert tabbladen(leeg) == [(True, "A (0)"), (False, "P (0)")]
    assert "geen loadbalancers in deze omgeving" in leeg
    for naam in ("MS-APPP-A01", "MS-WEBP-A01", "MS-WEBA-A01"):
        vm(ada, invoerder, "tstada", naam)
    productie = _haal(client, f"{basis}?omgeving_tab=P")
    assert tabbladen(productie) == [(False, "A (1)"), (True, "P (2)")]
    assert re.findall(r"<h2>(.*?)</h2>", productie) == ["Tier FE", "Tier BE"]
    assert re.findall(r'<th scope="row">([\w-]+)', productie) == [
        "tstada-productie-fe",
        "tstada-productie-be",
    ]
    assert '<th scope="col">Tier</th>' not in productie
    links = re.findall(r'href="([^"]+/wijzigen[^"]*)"', productie)
    assert len(links) == 2
    assert all(link.endswith("?omgeving_tab=P") for link in links)
    # AR-10: een naar Test overschreven loadbalancer blijft te vinden.
    lb_id = lb(ada, "tstada", "tstada-acceptatie-fe").id
    pad = f"{BASIS}/loadbalancer/{lb_id}/wijzigen?omgeving_tab=A"
    assert _post(client, ada, pad, omgeving="T", server_pool="MS-WEBA-A01").status_code == 302
    test = _haal(client, f"{basis}?omgeving_tab=T")
    assert tabbladen(test) == [(True, "T (1)"), (False, "A (0)"), (False, "P (2)")]
    assert "tstada-acceptatie-fe" in test
