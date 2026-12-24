"""Schermen voor VM's en File Shares (S-03, S-12; FR-023, FR-027, FR-042, FR-045, FR-056)."""

import re
from pathlib import Path

import pytest
from flask.testing import FlaskClient
from sqlalchemy import Engine
from tests.integration.conftest import make_actor
from tests.integration.vm_helpers import (
    ADA,
    DEL,
    SHARE,
    Fabriek,
    deel_share,
    deel_vm,
    maak,
    share,
    teller,
    vm,
)
from tests.integration.web_helpers import csrf, login, make_app
from werkzeug.test import TestResponse

from isk.domain.codes import Rol

VMS = "/producten/tstada/vms"
SHARES = "/producten/tstada/file-shares"


@pytest.fixture
def client(engine: Engine, seeded: Fabriek, tmp_path: Path) -> FlaskClient:
    for rol in Rol:
        make_actor(seeded, rol)
    maak(seeded, make_actor(seeded, Rol.INVOERDER), ADA, DEL)
    client = make_app(engine, tmp_path).test_client()
    login(client, "DOMEIN\\beheerder")
    return client


def _post(client: FlaskClient, pad: str, **data: object) -> TestResponse:
    return client.post(pad, data={"csrf_token": csrf(client), **data})


def _tekst(antwoord: TestResponse) -> str:
    return antwoord.get_data(as_text=True)


def test_us0202_naam_samenstellen_en_opslaan(client: FlaskClient) -> None:
    leeg = _tekst(client.get(f"{VMS}/nieuw?omgeving_tab=P"))
    for weg in (
        "IP:",
        "on hold",
        'id="alias"',
        "Tenant, domein en opslag",
        "Typ zelf",
        "Kies eerst",
    ):
        assert weg not in leeg
    for veld in ("volgnummer", "server_naam", "ad_domain", "os_versie"):
        assert f'id="{veld}-uitleg"' not in leeg
    assert "aria-invalid" not in leeg
    assert "DFW" not in leeg
    assert 'id="platform"' not in leeg
    assert leeg.count(">Omgeving") == 1
    assert "OS, Tier, Omgeving en Volgnummer zijn na het opslaan niet meer te wijzigen<" in leeg
    assert '<option value="" selected>Productie</option>' in leeg
    assert 'placeholder="msp.mhscibg.nl"' in leeg
    keuze = {"os": "WINDOWS", "tier": "BE", "omgeving_tab": "P", "versie_teller": 1}
    pagina = _tekst(_post(client, f"{VMS}/nieuw", actie="verversen", **keuze))
    assert "Eerstvolgende vrije nummer" not in pagina
    assert "Overnemen" not in pagina
    keuze["volgnummer"] = "1"
    pagina = _tekst(_post(client, f"{VMS}/nieuw", actie="verversen", **keuze))
    assert 'placeholder="MS-APPP-A01"' in pagina
    assert "voldoet aan de naamgevingsconventie" in pagina
    keuze |= {"beheer": "MANAGED", "os_versie": "2022"}
    antwoord = _post(client, f"{VMS}/nieuw", actie="opslaan", server_naam="", **keuze)
    assert antwoord.headers["Location"] == f"{VMS}?omgeving_tab=P"
    tabel = _tekst(client.get(f"{VMS}?omgeving_tab=P"))
    assert "VM MS-APPP-A01 is opgeslagen in omgeving P." in tabel
    assert "10000083 VGA" in tabel
    assert "<td>—</td>" in tabel
    for tekst in ("(leeg)", "on hold", "Automatisch ingevuld", "overschreven"):
        assert tekst not in tabel
    keuze["versie_teller"] = 2
    bezet = _tekst(_post(client, f"{VMS}/nieuw", actie="opslaan", server_naam="", **keuze))
    assert "MS-APPP-A01 hoort al bij tstada" in bezet
    assert "wordt ook gebruikt door" not in bezet
    assert "02 is vrij" in bezet
    assert "Opslaan is niet gelukt" not in bezet


def test_dr005_getypte_naam_vult_het_volgnummer_in(client: FlaskClient) -> None:
    def nummer(naam: str, oud: str) -> str:
        pagina = _tekst(_post(client, f"{VMS}/nieuw", server_naam=naam, volgnummer=oud, **keuze))
        return pagina.split('<input id="volgnummer"')[1].split(">")[0]

    keuze = {"actie": "verversen", "omgeving_tab": "P", "versie_teller": 1}
    getypt = nummer("ms-dbsp-a03", "")
    assert 'value="03" readonly' in getypt
    assert 'value="04" readonly' in nummer("MS-DBSP-A04", "03")
    assert 'value="" readonly' in nummer("AFWIJKEND", "03")
    los = nummer("", "03")  # naam weer leeg: het nummer blijft staan en is te wijzigen
    assert 'value="03"' in los
    assert "readonly" not in los


def test_fr040_geweigerde_vm_toont_melding_en_bewaart_invoer(client: FlaskClient) -> None:
    pagina = _tekst(_post(client, f"{VMS}/nieuw", server_naam="", vlan="v12", versie_teller=1))
    assert "Opslaan is niet gelukt" in pagina
    assert "Volgnummer is verplicht." in pagina
    assert 'value="v12"' in pagina


def _rood(pagina: str) -> set[str]:
    velden = re.findall(r"<(?:input|select)([^>]*)>", pagina)
    return {re.findall(r'id="(\w+)"', v)[0] for v in velden if 'aria-invalid="true"' in v}


def test_fr063_leeg_verplicht_veld_houdt_rode_rand_tot_het_is_ingevuld(
    client: FlaskClient,
) -> None:
    keuze = {"os": "WINDOWS", "volgnummer": "1", "omgeving_tab": "P", "versie_teller": 1}
    pagina = _tekst(_post(client, f"{VMS}/nieuw", actie="opslaan", **keuze))
    assert _rood(pagina) == {"tier", "beheer", "os_versie"}
    assert "Beheer is verplicht." in pagina
    assert 'name="geweigerd" value="ja"' in pagina
    keuze |= {"geweigerd": "ja", "actie": "verversen", "beheer": "MANAGED", "tier": "FE"}
    pagina = _tekst(
        client.post(
            f"{VMS}/nieuw",
            data={"csrf_token": csrf(client), **keuze},
            headers={"HX-Request": "true", "HX-Trigger-Name": "tier"},
        )
    )
    assert _rood(pagina) == {"os_versie"}
    assert '<option value="FE" selected>' in pagina
    keuze |= {"os_versie": "2022"}
    assert _rood(_tekst(_post(client, f"{VMS}/nieuw", **keuze))) == set()
    keuze["actie"] = "opslaan"
    assert _post(client, f"{VMS}/nieuw", **keuze).status_code == 302


def test_fr063_rode_rand_bij_product_en_file_share(client: FlaskClient) -> None:
    pad = "/producten/nieuw"
    assert _rood(_tekst(client.get(pad))) == set()
    leeg = _tekst(_post(client, pad, actie="opslaan"))
    assert _rood(leeg) == {"productnaam", "product_code", "kavel", "tenant_ap"}
    deels = {"actie": "verversen", "geweigerd": "ja", "productnaam": "X", "kavel": "ALGEMEEN"}
    assert _rood(_tekst(_post(client, pad, **deels))) == {"product_code"}
    share_leeg = _tekst(_post(client, f"{SHARES}/nieuw", versie_teller=1))
    assert _rood(share_leeg) == {"file_share"}
    assert 'class="keuzes fout"' in share_leeg


def test_vr020_beheerserver_volgt_de_omgeving_uit_het_formulier(client: FlaskClient) -> None:
    antwoord = _post(
        client,
        f"{VMS}/nieuw?omgeving_tab=P",
        server_naam="MS-APPB-A01",
        omgeving_tab="P",
        omgeving="A",
        beheer="MANAGED",
        os_versie="2022",
        versie_teller=1,
    )
    assert antwoord.headers["Location"] == f"{VMS}?omgeving_tab=A"
    pagina = _tekst(client.get(f"{VMS}?omgeving_tab=A"))
    assert ">Waarschuwing</strong>" in pagina
    assert "vallen buiten de ISK" in pagina


def test_fr056_formulier_heeft_htmx_en_os_versies_volgen_het_os(client: FlaskClient) -> None:
    pagina = _tekst(_post(client, f"{VMS}/nieuw", actie="verversen", server_naam="LX-APPP-A01"))
    versies = re.split(r'<select id="os_versie"', pagina)[1].split("</select>")[0]
    assert "24.04 LTS" in versies
    assert "2022" not in versies
    assert "Alleen versies van" not in pagina
    assert f'hx-post="{VMS}/nieuw"' in pagina
    script = re.search(r'<script src="([^"]+)"', pagina)
    assert script
    assert script.group(1).startswith("/static/vendor/htmx-")
    assert client.get(script.group(1)).status_code == 200


def test_us0204_overschrijven_en_terugzetten_via_schermen(
    client: FlaskClient, seeded: Fabriek
) -> None:
    vm_id = vm(seeded, make_actor(seeded, Rol.INVOERDER), "tstada", "MS-APPP-A01")
    formulier = _tekst(client.get(f"{VMS}/{vm_id}/wijzigen"))
    assert '<option value="" selected>Tier1</option>' in formulier
    assert "terugzetten" not in formulier
    assert "Deze gegevens liggen vast." in formulier
    for vast in ("server_naam", "volgnummer", "alias", "os", "omgeving", "tier"):
        assert f'id="{vast}"' not in formulier
    for vrij in ("tenant", "ad_domain", "tier_block_storage", "os_versie", "beheer", "vlan"):
        assert f'id="{vrij}"' in formulier
    _post(
        client,
        f"{VMS}/{vm_id}/wijzigen",
        tier="FE",
        tier_block_storage="TIER2",
        beheer="MANAGED",
        os_versie="2022",
        versie_teller=teller(seeded, "tstada"),
    )
    tabel = _tekst(client.get(f"{VMS}?omgeving_tab=P"))
    assert "<td>Tier2</td>" in tabel
    assert "<h2>Tier BE</h2>" in tabel  # Tier ligt vast
    pad = f"{VMS}/{vm_id}/terugzetten"
    assert "terugzetten" not in tabel
    formulier = _tekst(client.get(f"{VMS}/{vm_id}/wijzigen"))
    assert f'{pad}?veld=tier_block_storage"' in formulier
    assert '<option value="">Tier1</option>' in formulier
    assert "Wordt (automatisch)" in _tekst(client.get(f"{pad}?veld=tier_block_storage"))
    _post(client, pad, veld="tier_block_storage", versie_teller=teller(seeded, "tstada"))
    tabel = _tekst(client.get(f"{VMS}?omgeving_tab=P"))
    assert "Tier_block_storage van MS-APPP-A01 is teruggezet." in tabel
    assert "<td>Tier1</td>" in tabel
    assert client.get(f"{pad}?veld=tier").status_code == 400


def test_fr042_koppelen_en_ontkoppelen_via_schermen(client: FlaskClient, seeded: Fabriek) -> None:
    vm_id = vm(seeded, make_actor(seeded, Rol.INVOERDER), "tstada", "MS-DBSP-A01")
    ander = "/producten/tstdel/vms"
    zoek = _tekst(client.get(f"{ander}/koppelen?q=dbsp&omgeving_tab=P"))
    assert "MS-DBSP-A01" in zoek
    antwoord = _post(
        client, f"{ander}/koppelen", object_id=vm_id, versie_teller=1, omgeving_tab="P"
    )
    assert antwoord.status_code == 302
    assert "tstada, tstdel" in _tekst(client.get(f"{ander}?omgeving_tab=P"))
    assert "gedeeld door tstada, tstdel" in _tekst(client.get(f"{ander}/{vm_id}/wijzigen"))
    verwijderen = _tekst(client.get("/producten/tstada/verwijderen"))
    assert "MS-DBSP-A01 (tstdel)" in verwijderen
    assert "igenaar" not in verwijderen + _tekst(client.get(f"{ander}?omgeving_tab=P"))
    los = f"{VMS}/{vm_id}/ontkoppelen"
    assert "blijft bestaan voor tstdel" in _tekst(client.get(los))
    _post(client, los, versie_teller=teller(seeded, "tstada"))
    los = f"{ander}/{vm_id}/ontkoppelen"
    onbevestigd = _tekst(_post(client, los, versie_teller=teller(seeded, "tstdel")))
    assert "bevestig dat de VM wordt verwijderd" in onbevestigd
    _post(client, los, versie_teller=teller(seeded, "tstdel"), bevestigd="ja")
    assert "VM MS-DBSP-A01 is verwijderd." in _tekst(client.get(ander))


def test_fr042_koppelen_vanuit_vm_toevoegen(client: FlaskClient, seeded: Fabriek) -> None:
    vm_id = vm(seeded, make_actor(seeded, Rol.INVOERDER), "tstdel", "MS-WEBO-A01")
    knop = f'form="koppelformulier" name="object_id" value="{vm_id}"'
    keuze = {"os": "WINDOWS", "tier": "FE", "omgeving_tab": "O", "versie_teller": 1}
    vrij = _tekst(_post(client, f"{VMS}/nieuw", actie="verversen", volgnummer="02", **keuze))
    assert 'id="koppelvoorstel"' not in vrij
    bezet = _tekst(_post(client, f"{VMS}/nieuw", actie="verversen", volgnummer="01", **keuze))
    assert knop in bezet
    assert "in omgeving O en wordt gebruikt door tstdel" in bezet
    assert "02 is vrij" in bezet
    assert ">Fout<" not in bezet
    assert "voldoet aan de naamgevingsconventie" not in bezet
    geweigerd = _tekst(_post(client, f"{VMS}/nieuw", actie="opslaan", volgnummer="01", **keuze))
    assert "Opslaan is niet gelukt" not in geweigerd
    assert ">Fout<" not in geweigerd
    assert "aria-invalid" not in geweigerd
    assert knop in geweigerd
    # Ook vanaf een ander tabblad opent daarna de omgeving waarin de VM staat.
    antwoord = _post(client, f"{VMS}/koppelen", object_id=vm_id, versie_teller=1, omgeving_tab="P")
    assert antwoord.location.endswith("omgeving_tab=O")
    tabel = _tekst(client.get(antwoord.location))
    assert "VM MS-WEBO-A01 is gekoppeld en staat in omgeving O." in tabel
    assert "tstada, tstdel" in tabel
    # Nu hoort de VM ook bij dit product: dat staat er, zonder knop en zonder fout.
    stand = {**keuze, "versie_teller": teller(seeded, "tstada")}
    for actie in ("verversen", "opslaan"):
        al = _tekst(_post(client, f"{VMS}/nieuw", actie=actie, volgnummer="01", **stand))
        assert "MS-WEBO-A01 hoort al bij tstada" in al
        assert "en wordt ook gebruikt door tstdel." in al
        assert "02 is vrij" in al
        assert f'href="{VMS}?omgeving_tab=O">Naar het overzicht' in al
        assert knop not in al
        assert ">Fout<" not in al


def test_fr046_koppelen_vanuit_file_share_toevoegen(client: FlaskClient, seeded: Fabriek) -> None:
    share_id = share(seeded, make_actor(seeded, Rol.INVOERDER), "tstdel")
    invoer = {"file_share": SHARE, "omgevingen": "O"}
    pagina = _tekst(_post(client, f"{SHARES}/nieuw", versie_teller=1, **invoer))
    assert f'name="object_id" value="{share_id}"' in pagina
    assert "in omgeving O, P en wordt gebruikt door tstdel" in pagina
    _post(client, f"{SHARES}/koppelen", object_id=share_id, versie_teller=1)
    pagina = _tekst(_post(client, f"{SHARES}/nieuw", versie_teller=2, **invoer))
    assert "hoort al bij tstada" in pagina
    assert "Opslaan is niet gelukt" not in pagina
    assert f'name="object_id" value="{share_id}"' not in pagina


def test_fr042_knop_heet_verwijderen_of_ontkoppelen_naar_wat_er_gebeurt(
    client: FlaskClient, seeded: Fabriek
) -> None:
    actor = make_actor(seeded, Rol.INVOERDER)
    vm_id = vm(seeded, actor, "tstada", "MS-DBSP-A01")
    share_id = share(seeded, actor, "tstada")
    paden = (f"{VMS}?omgeving_tab=P", SHARES)
    schermen = (f"{VMS}/{vm_id}/ontkoppelen", f"{SHARES}/{share_id}/ontkoppelen")
    for pad in paden:
        pagina = _tekst(client.get(pad))
        assert ">Verwijderen<" in pagina
        assert ">Ontkoppelen<" not in pagina
    for scherm in schermen:
        pagina = _tekst(client.get(scherm))
        assert ">Verwijderen</button>" in pagina
        assert "verdwijnen definitief" in pagina
    deel_vm(seeded, actor, "tstdel", vm_id)
    deel_share(seeded, actor, "tstdel", share_id)
    for pad in paden:
        pagina = _tekst(client.get(pad))
        assert ">Ontkoppelen<" in pagina
        assert ">Verwijderen<" not in pagina
    for scherm in schermen:
        pagina = _tekst(client.get(scherm))
        assert ">Ontkoppelen</button>" in pagina
        assert "blijft bestaan voor tstdel" in pagina


@pytest.mark.parametrize(
    ("pad", "knop"),
    [
        (f"{VMS}/nieuw", "Formulier bijwerken"),
        ("/producten/nieuw", "Tenants van deze kavel tonen"),
    ],
)
def test_fr056_bijwerkknop_alleen_zonder_javascript(
    client: FlaskClient, pad: str, knop: str
) -> None:
    blokken = re.findall(r"<noscript>(.*?)</noscript>", _tekst(client.get(pad)), re.DOTALL)
    assert [knop in blok for blok in blokken] == [True]
    data = {"csrf_token": csrf(client), "actie": "verversen"}
    htmx = _tekst(client.post(pad, data=data, headers={"HX-Request": "true"}))
    assert 'id="formulier"' in htmx
    assert knop not in htmx


def test_fr046_file_share_via_schermen(client: FlaskClient, seeded: Fabriek) -> None:
    assert "File Share toevoegen" in _tekst(client.get(f"{SHARES}/nieuw"))
    fout = _tekst(_post(client, f"{SHARES}/nieuw", file_share="x", versie_teller=1))
    assert "Kies minstens één omgeving." in fout
    _post(client, f"{SHARES}/nieuw", file_share="\\\\fs\\a", omgevingen=["O", "T"], versie_teller=1)
    assert "<td>O, T</td>" in _tekst(client.get(SHARES))
    share_id = share(seeded, make_actor(seeded, Rol.INVOERDER), "tstdel")
    assert "gedeeld" in _tekst(client.get(f"{SHARES}/koppelen?q=gedeeld"))
    _post(
        client,
        f"{SHARES}/koppelen",
        object_id=share_id,
        versie_teller=teller(seeded, "tstada"),
    )
    assert "tstada, tstdel" in _tekst(client.get(SHARES))
    pad = f"{SHARES}/{share_id}"
    assert "Een wijziging geldt voor al deze producten" in _tekst(client.get(f"{pad}/wijzigen"))
    _post(
        client,
        f"{pad}/wijzigen",
        file_share="\\\\fs\\b",
        omgevingen="A",
        versie_teller=teller(seeded, "tstada"),
    )
    assert "\\\\fs\\b" in _tekst(client.get("/producten/tstdel/file-shares"))
    assert "blijft bestaan voor tstdel" in _tekst(client.get(f"{pad}/ontkoppelen"))
    _post(client, f"{pad}/ontkoppelen", versie_teller=teller(seeded, "tstada"))
    assert "\\\\fs\\b" not in _tekst(client.get(SHARES)).split("<table>")[1]


def test_fr133_lezer_ziet_vms_zonder_knoppen(client: FlaskClient, seeded: Fabriek) -> None:
    vm(seeded, make_actor(seeded, Rol.INVOERDER), "tstada", "MS-APPP-A01")
    login(client, "DOMEIN\\lezer")
    pagina = _tekst(client.get(f"{VMS}?omgeving_tab=P"))
    assert "MS-APPP-A01" in pagina
    for knop in ("VM toevoegen", "Wijzigen", "Ontkoppelen", "Verwijderen", "koppelen</a>"):
        assert knop not in pagina
    assert "toevoegen" not in _tekst(client.get(SHARES))
    assert client.get(f"{VMS}/nieuw").status_code == 403


def test_nfr021_verouderd_vm_formulier_geeft_409(client: FlaskClient) -> None:
    antwoord = _post(client, f"{VMS}/nieuw", server_naam="MS-APPP-A01", versie_teller=99)
    assert antwoord.status_code == 409


def test_fr027_tenant_ot_terugzetten_via_scherm(client: FlaskClient) -> None:
    gegevens = {
        "productnaam": "Test ADA",
        "product_code": " TSTADA ",
        "kavel": "ALGEMEEN",
        "tenant_ap": "10000083",
        "tenant_ot": "10000141",
        "versie_teller": 1,
    }
    pad = "/producten/tstada"
    ververst = _tekst(_post(client, f"{pad}/wijzigen", **gegevens, actie="verversen"))
    assert 'value="tstada"' in ververst  # S-02: genormaliseerd getoond
    _post(client, f"{pad}/wijzigen", **gegevens)
    assert "terugzetten" not in _tekst(client.get(pad))
    assert "terugzetten?veld=tenant_ot" in _tekst(client.get(f"{pad}/wijzigen"))
    assert "10000067 O/T" in _tekst(client.get(f"{pad}/terugzetten?veld=tenant_ot"))
    _post(client, f"{pad}/terugzetten", veld="tenant_ot", versie_teller=2)
    assert "Tenant_OT is teruggezet." in _tekst(client.get(pad))


def test_s03_vms_in_een_tabel_per_tier(client: FlaskClient, seeded: Fabriek) -> None:
    actor = make_actor(seeded, Rol.INVOERDER)
    for naam in ("MS-DBSP-A01", "MS-APPP-A02", "MS-APPP-A01", "MS-WEBP-A01", "MS-WEBO-A01"):
        vm(seeded, actor, "tstada", naam)
    pagina = _tekst(client.get(f"{VMS}?omgeving_tab=P"))
    delen = re.split(r"<h2>(Tier \w+)</h2>", pagina)[1:]
    tabellen = {
        titel: re.findall(r'<th scope="row">([\w-]+)', tekst)
        for titel, tekst in zip(delen[::2], delen[1::2], strict=True)
    }
    assert list(tabellen.items()) == [
        ("Tier FE", ["MS-WEBP-A01"]),
        ("Tier BE", ["MS-APPP-A01", "MS-APPP-A02"]),
        ("Tier DB", ["MS-DBSP-A01"]),
    ]
    assert '<th scope="col">Tier</th>' not in pagina
