# Prompt: Product Requirements Document voor de Infrastamkaart-applicatie

## Jouw rol

Je bent een ervaren product owner en software-architect. Je schrijft een **Product Requirements Document (PRD)** voor een webapplicatie die een **Infrastamkaart (ISK)** genereert. Het PRD wordt daarna door Claude Code gebruikt om de applicatie te bouwen. Het moet dus volledig, eenduidig en toetsbaar zijn: een ontwikkelaar (of een AI-agent) zonder voorkennis moet er de applicatie mee kunnen bouwen zonder te hoeven raden.

Schrijf het PRD in het **Nederlands**. Behoud de vaktermen, kolomnamen en ID's zoals ze in `ISK_data_v2.md` staan (bijv. `Product_code`, `Tenant_AP`, `LB_VIP_naam`, `RD-01`, `NC-05`).

## Bronnen

| Bestand | Rol |
|-|-|
| `ISK_data_v2.md` | **Leidend** voor het datamodel: tabellen, kolommen, State, Bron, invoerwijze, afleidingsregels, referentiedata (§4, `RD-xx`) en naamgevingsconventies (§5, `NC-xx`). Hierin zijn alle beslissingen van de opdrachtgever al verwerkt. |
| Deze prompt, hoofdstuk "Vastgestelde beslissingen" | Achtergrond en toelichting bij `ISK_data_v2.md`, plus gedragsregels die niet in het datamodel passen (bijv. versiebeheer, beheer van conventies). Bij een tegenstrijdigheid tussen beide: leg die vast als open vraag en volg tot die tijd `ISK_data_v2.md`. |
| `Template_Infrastamkaart_v0.51.xlsx` | Het huidige Excel-sjabloon van de ISK. Alleen ter referentie: de relevante regels staan hieronder al uitgeschreven. Bij verschil gaat deze prompt voor. |

`ISK_data_v2.md` vervangt het oorspronkelijke `ISK_data.md`; dat bestand is niet meer nodig. Waar deze prompt naar "het oorspronkelijke `ISK_data.md`" verwijst, gaat het om de herkomst van een correctie. Oude veldnamen zijn vervangen: `Tenant<Omgeving>` door `Tenant_AP` en `Tenant_OT`, en `Kubernetes_cluster<Omgeving>` door `Kubernetes_cluster_OTA` en `Kubernetes_cluster_P`.

## Werkwijze

1. Lees deze prompt en `ISK_data_v2.md` volledig. Raadpleeg de Excel-template alleen als je extra context nodig hebt.
2. Verzin geen antwoorden. Leg elke aanname expliciet vast in het PRD, met een ID (`A-01`), en zet elke onbeantwoorde vraag in het hoofdstuk "Open vragen" (`Q-01`). De opdrachtgever heeft alle vragen uit deze prompt al beantwoord.
3. Heb je vóór het schrijven vragen die de opzet van het PRD fundamenteel veranderen? Stel ze dan eerst, maximaal 5 tegelijk. Kleinere punten verwerk je als aanname.
4. Schrijf het PRD naar `docs/PRD.md`.

## Context

De Infrastamkaart bundelt alle technische informatie over een product, zodat alle partijen die aan dat product werken die informatie snel kunnen raadplegen. De ISK draait om het bundelen van informatie, niet om processen: de applicatie is dus geen workflow- of ticketingtool.

Uitgangspunten:

- **Elk product heeft precies één infrastamkaart** (1-op-1). Maakt de gebruiker een product aan, dan ontstaat daarmee ook de ISK van dat product. Een product zonder ISK of een ISK zonder product kan niet bestaan. Wijzigingen in de tijd worden vastgelegd als versies van die ene ISK, niet als aparte infrastamkaarten.
- **Automatisch invullen gaat voor handmatig invullen.** Elk veld dat volgens een naamgevingsconventie of afleidingsregel uit eerdere invoer kan worden bepaald, vult de applicatie **zelf in**, zodra de benodigde invoer bekend is. De gebruiker hoeft dat niet aan te vragen. Velden waarvoor alleen een gedeeltelijke conventie bestaat (zoals `Server_naam`, waarvan de applicatie wel platform, rol, omgeving en kavel kent maar niet het volgnummer), krijgen een **voorstel** dat de gebruiker met één handeling kan overnemen. Het PRD moet per veld aangeven of het automatisch wordt ingevuld, als voorstel wordt aangeboden, of handmatig moet worden ingevoerd.
- De ISK beschrijft vooral de **gewenste toestand (Desired)**. Een klein deel beschrijft de **operationele toestand (Live)**. De kolom `State` geeft aan welke van de twee het is. Dit onderscheid moet in de UI en in de PDF zichtbaar zijn.
- De infrastructuur van Ontwikkel, Test en Acceptatie is een afspiegeling van die van Productie, met één verschil: **Ontwikkel en Test zijn altijd enkelvoudig uitgevoerd** (geen loadbalancer, geen databasecluster).
- **Handmatige invoer moet automatisch ingevulde gegevens altijd kunnen overschrijven**, zonder uitzondering. Dat geldt voor elk automatisch ingevuld veld en elk voorstel. Een overschreven waarde wordt niet meer automatisch aangepast als de bronwaarden later veranderen; de applicatie meldt dan wel dat de afgeleide waarde nu anders zou zijn. De applicatie houdt bij welke waarden automatisch zijn afgeleid en welke handmatig zijn overschreven. Een overschrijving kan worden teruggedraaid naar de afgeleide waarde.
- Veel gegevens komen uit het **PSA**-document (Project Start Architecture). Voorlopig worden ze **handmatig ingevoerd**. In een latere fase moeten ze automatisch ingelezen kunnen worden uit een gestructureerde export (CSV of JSON) van het PSA en/of **Sparx EA**. Ontwerp daar nu al een importlaag of interface voor, zonder die import in de eerste versie volledig te bouwen.
- Live-gegevens (`LB_VIP` via KPN, `AG_listener_VIP`) worden voorlopig handmatig ingevoerd. `IP` wordt later automatisch uit **Zabbix** gehaald; dat staat **on hold** en is nu niet van toepassing. Neem het veld op in het datamodel, maar bouw nog geen koppeling. Ontwerp een uitbreidingspunt voor latere koppelingen (bijv. Zabbix of KPN).

## Handmatig testen met dummydata

Het PRD beschrijft en Claude Code bouwt de **volledige applicatie**. Daarnaast wil de opdrachtgever de applicatie **handmatig kunnen testen** met dummydata en dummy-ISK's: gegevens invoeren, een ISK genereren en als PDF exporteren. Die dummydata moet daarna **makkelijk handmatig te verwijderen** zijn, zonder echte gegevens te raken. Werk dit in het PRD uit als een apart epic met user stories en acceptatiecriteria:

- **Markering:** elk product heeft een kenmerk **dummy (ja/nee)**. Dummyproducten zijn overal in de UI duidelijk herkenbaar, bijvoorbeeld met een label "DUMMY". Er is een filter om ze te tonen of te verbergen. Hun ISK-weergave en PDF's krijgen een watermerk "DUMMY – niet voor gebruik".
- **Aanmaken:** de gebruiker kan zelf een product als dummy aanmaken. Daarnaast is er één handeling om **voorbeeld-dummydata te laden**: minstens de vier voorbeeldproducten uit de teststrategie.
- **Verwijderen per product:** een dummyproduct kan met één handeling en een bevestiging worden verwijderd, inclusief al zijn gegevens: VM's, databases, clusters, loadbalancers, portalen/API's, namespaces, ISK-versies en gegenereerde PDF-bestanden.
- **Alles in één keer verwijderen:** er is een handeling **"Alle dummydata verwijderen"**. De bevestiging toont eerst hoeveel producten en ISK-versies worden verwijderd.
- **Wat blijft staan:**
  - Gedeelde VM's en File Shares worden alleen verwijderd als geen enkel niet-dummyproduct ze nog gebruikt.
  - Referentiedata en naamgevingsconventies blijven ongemoeid.
  - Echte (niet-dummy) producten en hun ISK-versies worden door deze functies **nooit** geraakt.
- **Omzetten:** een dummyproduct kan niet ongemerkt een echt product worden. Leg in het PRD vast of omzetten mogelijk is, en zo ja met welke bevestiging.
- **Rechten:** leg vast welke rollen dummydata mogen aanmaken en verwijderen.

## Vastgestelde beslissingen (toelichting bij ISK_data_v2.md)

### B-1. Betekenis van "?" in het oorspronkelijke ISK_data.md
- `?` in de kolommen State of Bron betekent **onbekend**. Zo'n State of Bron wordt **leeg gelaten** (geen waarde, geen tekst "Onbekend"). Een lege State of Bron blokkeert niets.
- `?` in de kolom Invoer betekent **handmatige invoer**.

### B-2. Correcties op kolomnamen en waarden (al verwerkt in ISK_data_v2.md)
- `Type_LM` heet **`Type_LB`**. De afleiding gebruikt de **Product-tabel**.
- `RDDBMS_versie` heet **`RDBMS_versie`**.
- `<AB_listener_naam>` is **`AG_listener_naam`**.
- "Produktie" is **"Productie"**.
- Bij Loadbalancer wordt `Omgeving` afgeleid van het omgevingsdeel in **`LB_VIP_naam`** (niet van `<Tier>`).

### B-3. Servernaamconventie (`Server_naam`)
De servernaamconventie van het LCM-traject (vanaf Server 2022):

```
{PLATFORM}-{ALIAS}{OMGEVING}-{KAVEL}{VOLGNUMMER}
voorbeeld: MS-APPP-A01  (Microsoft, applicatieserver, Productie, kavel A, nummer 01)
```

| Deel | Waarden |
|-|-|
| PLATFORM | `MS` (Microsoft), `LX` (Linux), `LB` (Loadbalancer), `VA` (Virtual appliance), `NS` (Kubernetes namespace), `PD` (Kubernetes pod) |
| ALIAS | 3 letters voor de rol van de server, bijv. `WEB`, `APP`, `DBS`. Voor producten zie RD-06 in `ISK_data_v2.md`. |
| OMGEVING | `O` (Ontwikkel), `T` (Test), `A` (Acceptatie), `P` (Productie), `OTA` (gecombineerd Ontwikkel/Test/Acceptatie). De conventie kent ook `B` (Beheerdomein), maar **servers met omgevingsletter `B` vallen buiten de ISK** en worden niet geaccepteerd. |
| KAVEL / WORKLOAD | `S` (algemene servers), `A` (algemene registers, normale beschikbaarheid), `B` (gescheiden registers, normale beschikbaarheid), `C` (SBVZ, hoge beschikbaarheid), `D` en `E` (nader te bepalen), `N` (NCPeH), `O` (OLAV), `V` (VIR), `X` (testworkload), `U` (UZI). De template gebruikt daarnaast `K` (Koppelvlak) en `Q` (Kubernetes). |
| VOLGNUMMER | 2 cijfers (`01`, `02`, …) |

Uitzonderingen: DEVO-machines (alias `DEV`) hebben een volgnummer van 3 cijfers zonder workload (`MS-DEVO-001`). Op de UZI-omgeving wordt de workload wel meegenomen (`MS-DEVO-U01`).

Eisen aan de applicatie:
- `Server_naam` blijft **handmatige invoer**, maar wordt gevalideerd tegen de conventie (bijv. met een reguliere expressie zoals `^(MS|LX|LB|VA|NS|PD)-([A-Z]{3})(OTA|O|T|A|P)-([A-Z])(\d{2})$`, plus de DEVO-uitzondering). Een afwijkende naam is toegestaan, maar levert een duidelijke waarschuwing op. Een naam met omgevingsletter `B` wordt geweigerd met de melding dat beheerservers buiten de ISK vallen.
- Bied een hulpfunctie die op basis van platform, rol, omgeving, kavel en volgnummer een naam **voorstelt**.
- **`Tier` wordt afgeleid uit ALIAS** via een beheerbare koppeltabel:

  | Alias | Tier |
  |-|-|
  | `WEB` | FE |
  | `APP` | BE |
  | `DBS` | DB |
  | `DBE` | Reporting |
  | `BAT` | Batch (komt zelden of niet voor) |

  De aliassen `DBC`, `DBW`, `DBR` en `REP` komen bij servers van een product niet voor en worden niet in de koppeltabel opgenomen. Een servernaam met een alias zonder Tier-koppeling levert een waarschuwing op, en Tier moet dan handmatig worden gekozen.
- **`Omgeving` wordt afgeleid uit het OMGEVING-deel**: O→Ontwikkel, T→Test, A→Acceptatie, P→Productie. `OTA` betekent dat de server tegelijk tot Ontwikkel, Test én Acceptatie behoort. Het datamodel moet een VM dus aan meerdere omgevingen kunnen koppelen.
- Controleer of PLATFORM en `OS` bij elkaar passen (`MS` ↔ Windows, `LX` ↔ Ubuntu). Geef anders een waarschuwing.
- Controleer of de KAVEL-letter past bij de kavel van het product, via een beheerbare koppeltabel kavel → letter. Geef anders een waarschuwing. Beginwaarden uit de conventie en de template: Algemeen→`A`, Actieve Donorregister→`A` (template "ADR-22"), Zorro→`A` (template "Zorro-22"), SBVZ→`C`, VIR→`V`, NCPeH→`N`, OLAV→`O`, ZorgTSP (UZI)→`U`, Koppelvlak→`K` (alleen in de template, niet in de conventie).
- **RD-06 in `ISK_data_v2.md` is de volledige rollenlijst** (alias, rol en Tier) en wordt als beheerbare referentiedata opgenomen. Er komt geen aanvullende lijst. De servernaamconventie kent meer rollen voor algemene servers (bijv. domain controllers, mailservers), maar die komen bij producten niet voor.

### B-4. AD-domein en DNS-domein per kavel en omgeving
`AD_domain` wordt bepaald door **kavel + omgeving**, via een beheerbare koppeltabel. Beginwaarden uit de template (tabblad Lookups, tabel Kavels):

| Kavel | Ontwikkel | Test | Acceptatie | Productie |
|-|-|-|-|-|
| Standaard: Algemeen, Actieve Donorregister, SBVZ, VIR, Koppelvlak, NCPeH, Zorro, OLAV | mso.mhsrijk.nl | mst.mhsrijk.nl | msa.mhscibg.nl | msp.mhscibg.nl |
| ZorgTSP (UZI) (gelijk aan "UZI-22" in de template) | uzio.mhscibg.nl | uzit.mhscibg.nl | uzia.mhscibg.nl | uzip.mhscibg.nl |

**Correctie op de template:** in de Excel-template staan voor OLAV de domeinen `oalo/oalt/oala/oalp.mhscibg.nl`. Dat is fout. OLAV gebruikt de standaarddomeinen hierboven.

- Sla het volledige domein (FQDN) op. De korte code (`MSO`, `MST`, `MSA`, `MSP`, `UZIO`, …) wordt hiervan afgeleid: het eerste label in hoofdletters.
- Hetzelfde domein is het DNS-achtervoegsel van `Endpoint_FE` en `Endpoint_BE` (zie B-5).
- Let op: de kavellijst in de template (bijv. "Algemeen-22", "ADR", "Zorro-22") verschilt van de kavellijst in het oorspronkelijke `ISK_data.md`. **Leidend is RD-01 in `ISK_data_v2.md`. Ten opzichte van het oorspronkelijke bestand: de kavels DMS, LMA, PAM, DPMS, MCP, Beheer en Shared vervallen.** In die kavels worden geen producten geplaatst. Beheer en Shared zijn bedoeld voor beheer en gedeelde voorzieningen, niet voor een product. De kavels waaraan een product kan worden toegewezen, zijn dus: **Algemeen, Actieve Donorregister, Zorro, Koppelvlak, SBVZ, VIR, NCPeH, ZorgTSP (UZI) en OLAV**. Kavel **O&T** bestaat wel, maar is geen productkavel. Daar staan alleen de Ontwikkel- en Testomgevingen van Landingzone-producten (zie B-10).

### B-5. Endpoint-naamgeving (`Endpoint_FE`, `Endpoint_BE`)
Uit de template (tabblad API: de context staat in rij 5, `Endpoint_FE` in rij 27–30 en `Endpoint_BE` in rij 32–35, telkens voor Ontwikkel, Test, Acceptatie en Productie):

| Omgeving | Endpoint_FE | Endpoint_BE |
|-|-|-|
| Ontwikkel | `{Product_code}-web-{context}-dev.{domein}` | `{Product_code}-app-{context}.{domein}` |
| Test | `{Product_code}-web-{context}-dev.{domein}` | `{Product_code}-app-{context}.{domein}` |
| Acceptatie | `{Product_code}-web-{context}.{domein}` | `{Product_code}-app-{context}.{domein}` |
| Productie | `{Product_code}-web-{context}.{domein}` | `{Product_code}-app-{context}.{domein}` |

`{domein}` is het domein bij kavel + omgeving uit B-4.

Voorbeeld (code `ada`, kavel Algemeen, context Klant):

| Omgeving | Endpoint_FE | Endpoint_BE |
|-|-|-|
| Ontwikkel | `ada-web-klant-dev.mso.mhsrijk.nl` | `ada-app-klant.mso.mhsrijk.nl` |
| Test | `ada-web-klant-dev.mst.mhsrijk.nl` | `ada-app-klant.mst.mhsrijk.nl` |
| Acceptatie | `ada-web-klant.msa.mhscibg.nl` | `ada-app-klant.msa.mhscibg.nl` |
| Productie | `ada-web-klant.msp.mhscibg.nl` | `ada-app-klant.msp.mhscibg.nl` |

- **`Product_code` wordt in kleine letters opgeslagen** (invoer wordt genormaliseerd, bijv. `CISZa` → `cisza`). Alle endpoints (`Endpoint_FE`, `Endpoint_BE`, `Endpoint_extern_koppelvlak`) zijn volledig in kleine letters. `Database_naam`, `AG_naam` en `AG_listener_naam` zijn juist volledig in **hoofdletters** (B-9).
- Het achtervoegsel **`-dev` geldt alleen voor `Endpoint_FE` in Ontwikkel en Test**, niet voor `Endpoint_BE` en niet voor Acceptatie en Productie.
- `{context}` is de geselecteerde `Context`-waarde, letterlijk overgenomen **in kleine letters** (Klant → `klant`, Beheer → `beheer`). **De template is leidend voor de contextnamen:** de context die in het oorspronkelijke `ISK_data.md` "Keten" heette, heet **"Ketenpartner"**, met segment `ketenpartner`. Pas de keuzelijst `Context` hierop aan. Leg dit vast als beheerbare koppeltabel van `Context` naar endpoint-segment, met als beginwaarde telkens de waarde in kleine letters.
- Bij `Type` = RestAPI of SoapService is er **geen** `Endpoint_FE`, alleen `Endpoint_BE`.
- De contexten **Systeem Zoek, Levering en Verwerking** worden **alleen door een backend** geïmplementeerd. Ze krijgen dus nooit een `Endpoint_FE`, ook niet bij `Type` = Portaal. De applicatie staat bij deze contexten alleen `Type` = RestAPI of SoapService toe. Kiest de gebruiker toch Portaal, dan volgt een validatiefout.
- Ook deze drie contexten krijgen gewoon een **`Endpoint_BE`** volgens de tabel hierboven, en daarnaast een **`Endpoint_extern_koppelvlak`** (B-6). Voor Systeem Zoek is het endpoint-segment in `Endpoint_BE` **`systeemzoek`** (zonder spatie of koppelteken; vastgesteld door de opdrachtgever). Voorbeeld voor Productie: `ada-app-systeemzoek.msp.mhscibg.nl`. Let op: `api.{product_code}.nl/zoeken` is het **externe** koppelvlak-endpoint, niet het `Endpoint_BE`.
- Bij hosting op **Kubernetes** gelden **dezelfde** `Endpoint_FE` en `Endpoint_BE` als bij hosting op VM's.
- Bekende fouten in de template die de applicatie **niet** overneemt:
  - Bij twee kolommen gebruikt het Acceptatie-FE-endpoint het Test-domein. Gebruik altijd het domein van de eigen omgeving.
  - Bij twee kolommen ontbreekt `-dev` in Ontwikkel en Test.
  - De kolommen L t/m Z bevatten een afwijkende conceptformule zonder domein (`{code}-{Web|Api}-{context}-{DEV}`).

  De bovenstaande tabel is de geldende regel.

### B-6. `Endpoint_extern_koppelvlak`
Voor **alle contexten** is er een conventie. De applicatie vult het veld **automatisch** in (handmatig overschrijven blijft mogelijk).

**Gewone contexten** (alle contexten behalve Systeem Zoek, Levering en Verwerking): één extern endpoint **per omgeving**:

| Omgeving | Endpoint_extern_koppelvlak | Voorbeeld (code `ada`, context Beheer) |
|-|-|-|
| Ontwikkel | `ontwikkel.{context}.{product_code}.cibg.nl` | `ontwikkel.beheer.ada.cibg.nl` |
| Test | `test.{context}.{product_code}.cibg.nl` | `test.beheer.ada.cibg.nl` |
| Acceptatie | `acceptatie.{context}.{product_code}.cibg.nl` | `acceptatie.beheer.ada.cibg.nl` |
| Productie | `{context}.{product_code}.cibg.nl` | `beheer.ada.cibg.nl` |

`{context}` is het endpoint-segment uit B-5 (bijv. `klant`, `ketenpartner`).

**Backend-contexten** Systeem Zoek, Levering en Verwerking: één extern endpoint per portaal/API, zonder onderscheid per omgeving:

| Context | Endpoint_extern_koppelvlak | Voorbeeld (code `ada`) |
|-|-|-|
| Systeem Zoek | `api.{product_code}.nl/zoeken` | `api.ada.nl/zoeken` |
| Levering | `api.{product_code}.nl/data` | `api.ada.nl/data` |
| Verwerking | `api.{product_code}.nl/leveren` | `api.ada.nl/leveren` |

Deze koppeling is door de opdrachtgever vastgesteld. Wijzig haar niet, ook al lijkt Levering→`/leveren` logischer.

Leg beide conventies vast als beheerbare sjablonen (per omgeving voor de gewone contexten, per context voor de backend-contexten), zodat ze later zonder codewijziging kunnen worden aangepast.

### B-7. Kubernetes
- Het cluster **MCP OTA** bedient **Ontwikkel, Test en Acceptatie**. Het cluster **MCP Prod** bedient **Productie**.
- De echte URL's van de API-servers zijn nog onbekend. Gebruik een **beheerbare dummy-standaardwaarde** per cluster, bijv. `https://mcp-ota.placeholder.invalid:6443` en `https://mcp-prod.placeholder.invalid:6443`. Markeer zo'n placeholder in de UI en in de PDF duidelijk als "nog niet bekend".

### B-8. Loadbalancer
- Alleen **Acceptatie en Productie** hebben een loadbalancer-VIP. Ontwikkel en Test zijn enkelvoudig en krijgen geen VIP.
- `Type_LB` wordt bepaald uit de Product-tabel. Vastgestelde regel: is `Tenant_AP` gelijk aan RAAC DAF 2022/DEZI (10000111), dan "Edge tenant DEZI(10000111)". Is het OLAV (10000141), dan "Edge tenant OLAV(10000141)". In alle andere gevallen "F5". Dat komt neer op: een Greenfield-tenant (B-10) gebruikt de Edge-loadbalancer van die tenant, en een Landingzone-tenant gebruikt F5.

### B-9. Databases en clusters
- **Aantal:** een product heeft **per omgeving 0 of meer databases**. Het aantal mag per omgeving verschillen. Omdat Ontwikkel, Test en Acceptatie een afspiegeling zijn van Productie, biedt de applicatie bij het toevoegen van een database aan om hem meteen in alle vier de omgevingen aan te maken. Dat is een hulpmiddel en geen verplichting.
- **Waar een database staat**, hangt af van omgeving en `Database_rol`:

  | | OLTP | Rapportage |
  |-|-|-|
  | **Ontwikkel / Test** | Op één databaseserver | Op één databaseserver |
  | **Acceptatie / Productie** | In een cluster | Op één databaseserver, **nooit** in een cluster |

- **Cluster (alleen OLTP in Acceptatie en Productie):** een MSSQL-database zit in een **Always-On Availability Group (AG)**, een MySQL-database in een **MySQL InnoDB Cluster**. Het clustertype volgt automatisch uit `RDBMS`.
- **MSSQL gebruikt altijd de Standard-licentie.** Daardoor bevat een AG **precies één database**. Heeft een product meerdere MSSQL OLTP-databases in een omgeving, dan heeft het evenveel AG's. `RDBMS_licentie` wordt automatisch ingevuld: MSSQL → Standard, MySQL → Standaard.
- Een InnoDB Cluster bevat alle MySQL OLTP-databases van het product in die omgeving.
- Zowel een AG als een InnoDB Cluster heeft **`Cluster_members`**: een lijst van databaseservernamen, als verwijzingen naar VM's uit de VM-tabel (met Tier=DB, de juiste omgeving en het bijpassende OS: Windows voor MSSQL, Ubuntu voor MySQL).
- **Databaseserver (geen cluster):** een database die niet in een cluster staat, verwijst naar precies één VM in dezelfde omgeving met een OS dat past bij `RDBMS`. Voor een **OLTP**-database is dat een server met alias `DBS` (Tier=DB). Voor een **Rapportage**-database is dat altijd een server met alias `DBE` (Tier=Reporting), in alle omgevingen. Meerdere databases mogen op dezelfde server staan.
- De applicatie dwingt dit af: een AG of InnoDB Cluster kan alleen bestaan in Acceptatie en Productie, en alleen voor OLTP-databases.
- `Database_naam`, `AG_naam` en `AG_listener_naam` worden in **hoofdletters** gegenereerd, zoals in de template (bijv. `ADA_PRD`, `ADA_AG`, `ADA_AGLA`).
- **Meerdere databases in één omgeving:** de conventie `<PRODUCT_CODE>_<DEV|TST|ACC|PRD>` levert per omgeving maar één naam op. Vastgesteld: een optioneel, handmatig veld `Database_suffix`. Zonder suffix is de naam `<PRODUCT_CODE>_<OMG>`; met suffix `<PRODUCT_CODE>_<SUFFIX>_<OMG>` (bijv. `ADA_REPORT_PRD`). Binnen een product en omgeving moet `Database_naam` uniek zijn; vanaf de tweede database (en dus ook voor de derde, vierde, enz.) is een suffix verplicht. `Omgeving` wordt afgeleid uit het laatste deel van de naam. Omdat er per MSSQL OLTP-database een eigen AG is, krijgen **`AG_naam` en `AG_listener_naam` dezelfde suffix** als de database: `<PRODUCT_CODE>_<SUFFIX>_AG` en `<PRODUCT_CODE>_<SUFFIX>_AGLA` / `_AGLP` (bijv. `ADA_REPORT_AG`, `ADA_REPORT_AGLP`).

### B-10. Tenants, kavels en omgevingen
Er zijn twee soorten tenants, en de soort bepaalt waar de omgevingen van een product draaien:

| Soort tenant | Tenants (in scope) | Welke omgevingen van een product |
|-|-|-|
| **Landingzone** | 10000083 VGA, 10000087 VWS, 10000081 Koppelvlak, 10000082 SBVZ, 10000088 VIR, 10000086 NCPeH | Alleen **Acceptatie en Productie**. Ontwikkel en Test van zo'n product staan **altijd** in de **O&T-tenant (10000067)**, in kavel O&T. |
| **Greenfield** | 10000111 RAAC DAF 2022/DEZI, 10000141 OLAV | **Alle vier** omgevingen staan in dezelfde Greenfield-tenant. |
| **O&T** | 10000067 O/T | Alleen Ontwikkel en Test van producten waarvan Acceptatie en Productie in een Landingzone-tenant staan. Wordt nooit direct gekozen, maar altijd afgeleid. |

De tenants 10000163 LMA/SIEM, 10000044 MCP-OTA, 10000045 MCP-Prod en 10000046 Postgress Cluster DMS worden **niet opgenomen** in de referentiedata, omdat er geen product in wordt geplaatst. Hetzelfde geldt voor de legacy-tenants 10000084 RAAC DAF 2019 en 10000085 UZI-O, die niet meer worden gebruikt. Daardoor staan alle UZI-producten in de Greenfield-tenant RAAC DAF 2022/DEZI, en dus ook hun Ontwikkel- en Testomgeving (met de UZI-domeinen). De Kubernetes-clusters MCP OTA en MCP Prod blijven wel bestaan als keuze bij `Kubernetes_cluster_OTA` en `Kubernetes_cluster_P` (B-7).

Eisen aan de applicatie:
- Leg in de referentiedata per tenant vast: naam, ID, soort (Landingzone/Greenfield/O&T), managed/unmanaged, en aan welke kavels de tenant gekoppeld is.
- **Afleidingsregel `Tenant_AP` / `Tenant_OT`:** de gebruiker kiest `Tenant_AP`, de tenant voor Acceptatie en Productie, uit de tenants die bij de kavel van het product horen.
  - Is dat een Landingzone-tenant, dan vult de applicatie Ontwikkel en Test automatisch met de O&T-tenant (10000067).
  - Is het een Greenfield-tenant, dan gebruikt de applicatie dezelfde tenant voor alle vier de omgevingen.
  - Handmatig overschrijven blijft mogelijk (zie de algemene regel).
- De tenantkeuze wordt gefilterd op de kavel van het product, via een beheerbare koppeltabel kavel ↔ tenant (veel-op-veel).
- **Kavel O&T is geen productkavel:** een product kan niet aan kavel O&T worden toegewezen. O&T bestaat alleen als plek voor de Ontwikkel- en Testomgevingen van Landingzone-producten. Kavel O&T heeft de domeinen **mso.mhsrijk.nl** (Ontwikkel) en **mst.mhsrijk.nl** (Test). Voor `AD_domain` en endpoints van die omgevingen telt de kavel van het product zelf (B-4, B-5).

Beginwaarden voor de koppeltabel kavel ↔ tenant. Deze komen uit het architectuurdiagram "vSphere Cluster - Tenant - Kavel/Dienst" en zijn **bevestigd door de opdrachtgever**:

| Kavel | Tenant(s) |
|-|-|
| Algemeen | 10000083 VGA |
| Zorro | 10000083 VGA |
| Actieve Donorregister | 10000083 VGA, 10000087 VWS |
| Koppelvlak | 10000081 Koppelvlak |
| SBVZ | 10000082 SBVZ |
| VIR | 10000088 VIR |
| NCPeH | 10000086 NCPeH |
| ZorgTSP (UZI) | 10000111 RAAC DAF 2022/DEZI |
| OLAV | 10000141 OLAV |

Aanvullingen:
- **Het tenant-ID van OLAV is 10000141.** In het oorspronkelijke `ISK_data.md` stond ten onrechte 10000041. Gebruik overal 10000141.
- Volgens een notitie in het diagram staat de SBVZ-database nu in de VWS-tenant, maar hoort die vanwege de hoge beschikbaarheid in de SBVZ-tenant. De ISK legt de gewenste toestand vast, dus: de SBVZ-tenant.
- Onder de tenants liggen vSphere-clusters bij KPN. Landingzone: CL11 Amsterdam, CL09 Rotterdam, CL01 Arnhem. Greenfield: CL07 Amsterdam, CL05 Rotterdam (ESA). Deze vallen in v1 buiten het datamodel, maar het datamodel moet uitbreidbaar zijn voor een latere koppeling met vSphere.

### B-11. DFW
`DFW_tag` is **nu nog niet van toepassing**. Neem het veld op in het datamodel, maar verberg het of markeer het als "toekomstig". Er wordt geen afleidingsregel gebouwd.

## Functionele kern

### Entiteiten en relaties
Werk het datamodel uit voor alle tabellen in §3 van `ISK_data_v2.md`: Product, VM, NAS (File Share), Loadbalancer, Database, Always-On Availability Group, MySQL InnoDB Cluster, Kubernetes en Portaal/API. Let op de kardinaliteit:
- Elk product hoort bij precies één kavel en wordt gedeployed in Ontwikkel, Test, Acceptatie en Productie.
- Een product heeft per omgeving 0..n VM's. **VM's kunnen door meerdere producten gedeeld worden** (veel-op-veel), en een OTA-server hoort bij meerdere omgevingen (zie B-3).
- Een product kan per omgeving 0..n File Shares mounten. **File Shares kunnen gedeeld worden** (veel-op-veel).
- Per omgeving 0..1 tenant en 0..1 Kubernetes-cluster per product.
- Een product heeft per omgeving 0..n databases. In Acceptatie en Productie zit elke database in precies één AG (MSSQL) of InnoDB Cluster (MySQL), met een lijst van databaseservers als Cluster_members. In Ontwikkel en Test staat elke database op precies één databaseserver (zie B-9).

Neem een ER-diagram op (Mermaid) en een tabel per entiteit met: veldnaam, type, verplicht ja/nee, state (Desired/Live/leeg als onbekend), bron, invoerwijze, validatie en afleidingsregel.

### Invoerwijzen
- **Handmatig**: vrij tekstveld, met validatie waar een naamgevingsconventie geldt.
- **Enkele / meervoudige selectie**: keuze uit een lijst. **Alle keuzelijsten en koppeltabellen** moeten als beheerbare referentiedata in de database staan, niet hardcoded, zodat een beheerder ze kan aanpassen zonder codewijziging. Dat geldt voor kavels, tenants, Kubernetes-clusters (met hun API-URL), OS-versies, RDBMS-versies, contexten, authenticatiemiddelen, serverrollen/aliassen, alias→Tier, kavel→letter, kavel+omgeving→domein en context→endpoint-segment. Afhankelijke keuzelijsten (bijv. `OS_versie` afhankelijk van `OS`, en `RDBMS_versie` en `RDBMS_licentie` afhankelijk van `RDBMS`) passen zich in de UI dynamisch aan.
- **Automatisch**: afgeleid uit eerdere invoer en naamgevingsconventies. Beschrijf **elke afleidingsregel** apart en toetsbaar (invoer → uitvoer, met voorbeeld). Leg ook vast wanneer een afgeleide waarde opnieuw berekend wordt (bijv. als `Product_code` of de kavel verandert) en wat er dan gebeurt met handmatig overschreven waarden.

### Naamgevingsconventies
**Algemene regel: alle namen die de applicatie genereert, zijn volledig in kleine letters.** Dat geldt voor de endpoints en `LB_VIP_naam`. Uitzonderingen in **hoofdletters**: `Server_naam` (volgens de servernaamconventie, B-3), de korte AD-domeincode (`MSO`, `MSP`, …, B-4), `Database_naam`, `AG_naam` en `AG_listener_naam` (B-9), en de Kubernetes-`Namespace` (NC-09).

Maak naamgevingsconventies **configureerbaar** als sjablonen (bijv. `{Product_code}-web-{context}.{domein}`) in plaats van ze in code vast te leggen. Overzicht:
- `Server_naam`: zie B-3 (validatie en voorstel, geen automatische invulling).
- `Endpoint_FE` en `Endpoint_BE`: zie B-5.
- `LB_VIP_naam`: `<product_code>-<acceptatie|productie>-<fe|be>` (bijv. `ada-productie-fe`).
- `Database_naam`: `<PRODUCT_CODE>_<DEV|TST|ACC|PRD>`, of `<PRODUCT_CODE>_<SUFFIX>_<DEV|TST|ACC|PRD>` bij meerdere databases in één omgeving (B-9). In de praktijk is hiervan vaak afgeweken: afwijking toestaan, met een waarschuwing.
- `AG_naam`: `<PRODUCT_CODE>_AG`, of `<PRODUCT_CODE>_<SUFFIX>_AG` met `Database_suffix` (B-9).
- `AG_listener_naam`: `<PRODUCT_CODE>_AGLA` (Acceptatie) / `<PRODUCT_CODE>_AGLP` (Productie), of met `Database_suffix`: `<PRODUCT_CODE>_<SUFFIX>_AGLA` / `_AGLP` (B-9).
- `Namespace` (Kubernetes): `NS-<PRODUCT_CODE>-<O|T|A|P>`, volledig in hoofdletters (bijv. `NS-ADA-P`). Een product heeft per omgeving maximaal één namespace. Wordt automatisch ingevuld (NC-09).
- `Endpoint_extern_koppelvlak`: `api.{product_code}.nl/zoeken` (Systeem Zoek), `api.{product_code}.nl/data` (Levering) en `api.{product_code}.nl/leveren` (Verwerking). Overige contexten, per omgeving: `ontwikkel.{context}.{product_code}.cibg.nl`, `test.…`, `acceptatie.…` en `{context}.{product_code}.cibg.nl` (B-6).

### Beheer van naamgevingsconventies en referentiedata
Naamgevingsconventies en referentiedata wijzigen niet vaak, maar het kan gebeuren. De webapplicatie moet de mogelijkheid bieden om ze **later handmatig aan te passen via de gebruikersinterface**, zonder codewijziging, nieuwe deployment of directe aanpassing van de database. Werk dit in het PRD uit als een apart epic met user stories en acceptatiecriteria. Het moet minimaal het volgende omvatten:

- **Beheerschermen:** er is een beheerscherm voor **elke naamgevingsconventie** en voor **alle referentiedata en koppeltabellen** uit "Invoerwijzen". Alleen gebruikers met de rol beheerder mogen hier wijzigen. Andere gebruikers mogen alleen lezen.
- **Conventies:**
  - Je wijzigt een conventie als sjabloon met placeholders, zoals `{product_code}`, `{context}`, `{domein}` en `{omgeving}`. Ook regels die per omgeving verschillen kunnen worden aangepast, zoals het `-dev`-achtervoegsel in Ontwikkel en Test.
  - Hoofd- of kleine letters zijn per conventie in te stellen.
  - De validatieregel voor `Server_naam` (B-3) kan worden aangepast, inclusief de toegestane platforms, omgevingsletters en uitzonderingen.
  - Nieuwe conventies kunnen worden toegevoegd, bijvoorbeeld een afwijkend sjabloon voor `Endpoint_extern_koppelvlak` bij een nieuwe context (B-6).
- **Controle vóór het opslaan:** de applicatie controleert of een sjabloon alleen bekende placeholders gebruikt. Daarnaast toont ze een **voorbeeld** van het resultaat voor een bestaand product, voordat de wijziging wordt opgeslagen.
- **Referentiedata:**
  - Waarden kunnen worden toegevoegd, gewijzigd en gedeactiveerd.
  - Een waarde die nog in gebruik is, kan niet worden verwijderd, alleen gedeactiveerd. Een gedeactiveerde waarde verschijnt niet meer in keuzelijsten, maar blijft zichtbaar bij bestaande producten en in oude ISK-versies.
- **Gevolgen voor bestaande gegevens: een gewijzigde naamgevingsconventie geldt alleen voor nieuwe infrastamkaarten.**
  - De ISK van een bestaand product wordt **niet** aangepast. Omdat elk product precies één ISK heeft, betekent dit: de nieuwe conventie geldt alleen voor **producten die na de wijziging worden aangemaakt**.
  - Elke conventie heeft daarom versies. Bij het aanmaken van een product legt de applicatie vast met welke versie van elke conventie dat product werkt. Wijzigingen worden opgeslagen als nieuwe versie; oude versies blijven bewaard.
  - Ook onderdelen die later aan een **bestaand** product worden toegevoegd (bijv. een extra database of VM), volgen de conventieversie van **dat product**, zodat de namen binnen één ISK consistent blijven.
  - Dezelfde regel geldt voor koppeltabellen die namen bepalen, zoals kavel + omgeving → domein, context → endpoint-segment en kavel → kavel-letter.
  - Andere referentiedata, zoals nieuwe OS- of RDBMS-versies of een nieuwe tenant, wordt direct beschikbaar in de keuzelijsten van alle producten. Dat verandert geen bestaande waarden.
  - Handmatig overschreven waarden en gepubliceerde ISK-versies (snapshots) worden nooit aangepast.
- **Historie:** elke wijziging van een conventie of referentiedata wordt vastgelegd in de audit trail, met wie, wanneer, de oude waarde en de nieuwe waarde. Elk product en elke ISK-versie legt vast met welke versie van de conventies ze zijn gemaakt.
- **Beginwaarden:** de applicatie wordt geleverd met de conventies en referentiedata uit deze prompt als beginwaarden (seed). Daarna zijn ze alleen nog via de beheerschermen te wijzigen.

### ISK genereren, versiebeheer en PDF-export
- De applicatie genereert per product een ISK-weergave in de browser. Die is overzichtelijk ingedeeld per onderdeel, met een Desired/Live-markering, een herkenbare markering voor handmatig overschreven waarden, en een markering voor placeholders en conventie-afwijkingen.
- Een ISK kan als **PDF** worden geëxporteerd **met een versie**. Werk uit:
  - het versieschema. De huidige Excel-template gebruikt een versienummer (bijv. 0.38) met datum, wijzigingsomschrijving en auteur. Neem dat over of onderbouw een alternatief. Leg ook vast wie of wat een nieuwe versie aanmaakt;
  - dat een gepubliceerde versie een **onveranderlijke snapshot** is die later opnieuw als PDF opgevraagd kan worden;
  - versiegeschiedenis per product, met versie, datum, auteur en wijzigingsomschrijving;
  - bij voorkeur een vergelijking (diff) tussen twee versies;
  - de PDF-inhoud en -opmaak: voorblad, versie, datum, status (concept/definitief), versiegeschiedenis, inhoudsopgave, kop- en voettekst met paginanummers en versie, en een hoofdstuk per onderdeel.

### Overige functionele eisen om uit te werken
- Producten zoeken, filteren (op kavel, tenant, omgeving) en raadplegen.
- Gedeelde VM's en File Shares: laten zien welke producten een resource delen.
- Validatie en volledigheidscontrole: welke verplichte velden ontbreken nog, en welke waarden wijken af van een conventie, voordat een ISK definitief gemaakt kan worden.
- Audit trail: wie heeft wat wanneer gewijzigd.
- Gebruikers en rollen (bijv. lezer, invoerder, beheerder van referentiedata), inclusief een voorstel voor authenticatie (bijv. Windows/AD-integratie). Leg dit vast als open vraag als het niet duidelijk is.
- Export en import van gegevens (JSON), ook van referentiedata, als voorbereiding op de toekomstige PSA/Sparx EA-import.

## Codekwaliteit en documentatie

De code die Claude Code maakt, moet **toegankelijk zijn voor een menselijke softwareontwikkelaar** die het project later overneemt of uitbreidt. Werk dit in het PRD uit als toetsbare niet-functionele requirements (`NFR-xxx`). Neem daarnaast een hoofdstuk **Ontwikkelrichtlijnen** op dat Claude Code tijdens het bouwen volgt. Minimaal:

**Structuur**
- Een duidelijke, gelaagde opbouw met gescheiden verantwoordelijkheden: datamodel en opslag, domeinlogica (afleidingsregels, naamgevingsconventies, validatie), applicatielogica, webinterface (routes en templates) en PDF-generatie.
- De afleidingsregels en naamgevingsconventies staan in een **eigen module zonder afhankelijkheid van de webinterface of de database**, zodat ze los te lezen en te testen zijn.
- Kleine, overzichtelijke functies met één verantwoordelijkheid. Geen dubbele code, geen dode code en geen "magische" waarden in de code: alle waarden uit de referentiedata en conventies komen uit de database of uit configuratie.
- Configuratie (bijv. pad naar de database, poort, logniveau) staat in een configuratiebestand of omgevingsvariabelen, niet in de code. Geen wachtwoorden of geheimen in de code of in git.

**Stijl**
- Volg PEP 8 en gebruik **type hints** in alle code.
- Gebruik een formatter en linter (bijv. Ruff), met de instellingen in het project vastgelegd, zodat iedere ontwikkelaar dezelfde stijl krijgt.
- Duidelijke, beschrijvende namen. Taalkeuze: code-identifiers in het **Engels**, behalve domeinbegrippen. Velden uit `ISK_data_v2.md` houden hun naam in kleine letters (bijv. `product_code`, `lb_vip_naam`), zodat ze herkenbaar blijven. Commentaar, docstrings en documentatie in het **Nederlands**.

**Documentatie in de code**
- Elke module, klasse en publieke functie heeft een **docstring**: wat het doet, de parameters, de returnwaarde en eventuele uitzonderingen.
- Commentaar legt uit **waarom** iets zo is gedaan, niet wat de code letterlijk doet.
- Elke functie die een afleidingsregel of naamgevingsconventie implementeert, verwijst in de docstring naar het ID uit het PRD en `ISK_data_v2.md` (bijv. `DR-012`, `NC-05`). Zo is een regel in de code terug te vinden vanuit de documentatie, en omgekeerd.

**Documentatie in het project**
- `README.md`: doel van de applicatie, vereisten, installatie, starten, tests draaien, dummydata laden en verwijderen, en een korte rondleiding door de mappenstructuur.
- `docs/architectuur.md`: overzicht van de architectuur met een diagram (Mermaid), de lagen en hoe een verzoek door de applicatie loopt.
- `docs/datamodel.md`: het datamodel zoals het in de code is gebouwd.
- `docs/beheer.md`: hoe je een naamgevingsconventie of referentiedata wijzigt, en hoe je een back-up maakt en terugzet.
- **Architectuurbeslissingen** (ADR's) in `docs/adr/`: één kort document per belangrijke keuze, zoals het webframework en de PDF-bibliotheek, met context, besluit en gevolgen.
- `CHANGELOG.md`, bijgewerkt bij elke stap uit de fasering.
- Databasemigraties hebben een beschrijvende naam.

**Tests**
- Tests zijn leesbaar en vormen samen ook documentatie: de testnaam beschrijft het verwachte gedrag, en de test verwijst naar het requirement- of regel-ID dat hij controleert.
- Elke afleidingsregel en naamgevingsconventie heeft unit tests met positieve en negatieve voorbeelden.
- Alle tests en de linter moeten slagen voordat een stap uit de fasering als klaar geldt.

**Afhankelijkheden**
- Alle Python-packages staan in `pyproject.toml`, met vaste versies in de lockfile `uv.lock` (beide in git). Gebruik alleen gangbare, goed onderhouden packages, en motiveer elke dependency kort in het PRD.

## Technische randvoorwaarden

- **Taal**: Python (gebruik een actuele, ondersteunde versie).
- **Database**: SQLite. Gebruik een ORM en databasemigraties, zodat het schema kan meegroeien.
- **Platform**: Windows Server 2022.
- **Package managers**:
  - **Chocolatey** voor systeemcomponenten, zoals uv zelf en NSSM (of uv via de officiële installer, als Chocolatey geen geschikte versie heeft).
  - **uv** voor alles rond Python: de Python-versie (`uv python install`, vastgelegd in `.python-version`), de virtual environment, packages toevoegen (`uv add`), installeren vanuit de lockfile (`uv sync`) en commando's draaien (`uv run`, bijv. voor de applicatie, tests en linter).
  - Gebruik **geen pip** en geen handmatig aangemaakte venv, ook niet in documentatie of scripts.

Laat het PRD een onderbouwde keuze maken (met alternatieven en motivatie) voor:
- het webframework (bijv. Flask, FastAPI of Django) en de frontend-aanpak (bijv. server-side templates met HTMX, of een SPA). Kies bij voorkeur iets eenvoudigs en goed onderhoudbaars;
- de **PDF-bibliotheek**. Die moet betrouwbaar werken op Windows Server 2022 zonder lastige native afhankelijkheden (WeasyPrint heeft bijvoorbeeld GTK/Pango nodig). Weeg opties af zoals ReportLab, xhtml2pdf, WeasyPrint en een headless browser;
- de manier van hosten op Windows Server 2022: WSGI/ASGI-server (bijv. Waitress of Uvicorn), draaien als Windows-service (bijv. via NSSM uit Chocolatey) en eventueel IIS als reverse proxy;
- backup en herstel van het SQLite-bestand, en de gevolgen van gelijktijdig gebruik door meerdere gebruikers voor SQLite.

## Open vragen

Alle open vragen van de opdrachtgever zijn beantwoord en verwerkt in de beslissingen B-1 t/m B-11. De echte API-server-URL's van MCP OTA en MCP Prod blijven voorlopig placeholders (B-7). Vul dit hoofdstuk in het PRD alleen met vragen die je zelf tegenkomt bij het uitwerken.

## Vereiste structuur van het PRD

1. **Samenvatting en doel**: probleem, doel, scope en wat expliciet buiten scope valt (bijv. procesondersteuning, en in v1 de geautomatiseerde PSA/Sparx EA-import, live-koppelingen, DFW-tags en de extra velden uit de Excel-template die niet in `ISK_data_v2.md` staan, zoals VLAN-namen, IP-reeksen, diskindeling, IIS/.NET-versie, agents, certificaten, service accounts, healthcheck en sticky sessions).
2. **Stakeholders en gebruikersrollen**, met persona's.
3. **Begrippenlijst**: ISK, PSA, Sparx EA, LCM, kavel, tenant, tier, Desired/Live state, AG, InnoDB Cluster, VIP, OTA, MCP, enz.
4. **User stories**, gegroepeerd per epic, met **acceptatiecriteria in Gegeven/Wanneer/Dan-vorm**.
5. **Functionele requirements**: genummerd (`FR-xxx`), met prioriteit volgens **MoSCoW**.
6. **Datamodel**: ER-diagram (Mermaid) en een veldtabel per entiteit.
7. **Afleidingsregels**: genummerd (`DR-xxx`), elk met invoer, uitvoer, minstens één uitgewerkt voorbeeld, gedrag bij ontbrekende invoer en gedrag bij handmatige overschrijving. Neem minimaal op: Tier en Omgeving uit `Server_naam`, Tenant, AD_domain, Endpoint_FE/BE, Endpoint_extern_koppelvlak (backend-contexten), LB_VIP_naam, Type_LB, Server_pool, Database_naam, AG_naam, AG_listener_naam, Cluster_members, URL_API_Server, Namespace, RDBMS_licentie, Database_server.
8. **Referentiedata en koppeltabellen**: alle keuzelijsten en koppeltabellen met hun beginwaarden uit §4 van `ISK_data_v2.md` en deze prompt.
9. **UI-schetsen / schermoverzicht**: schermen, navigatie en de belangrijkste interacties (tekstueel of als wireframe in ASCII/Mermaid), inclusief de beheerschermen voor naamgevingsconventies en referentiedata, met het voorbeeld en de versiegeschiedenis van conventies.
10. **ISK-weergave en PDF-specificatie**: indeling, versiebeheer en snapshotgedrag.
11. **Niet-functionele requirements** (`NFR-xxx`): performance, beveiliging, beschikbaarheid, backup, logging, onderhoudbaarheid, toegankelijkheid, taal (Nederlands) en codekwaliteit en documentatie (zie "Codekwaliteit en documentatie").
12. **Technische architectuur en stackkeuzes**, met motivatie, mappenstructuur van het project en een overzicht van dependencies.
13. **Ontwikkelrichtlijnen**: de afspraken uit "Codekwaliteit en documentatie", uitgewerkt tot concrete regels voor structuur, stijl, naamgeving, docstrings, projectdocumentatie, tests en de "definition of done" per stap. Schrijf dit hoofdstuk zo dat het direct als basis voor `CLAUDE.md` kan dienen.
14. **Installatie en deployment op Windows Server 2022**: stap voor stap, met Chocolatey-commando's, uv-commando's (Python-versie, `uv sync`, starten met `uv run`), service-installatie en configuratie.
15. **Teststrategie**: unit tests (vooral voor de afleidingsregels en de servernaamvalidatie, met positieve en negatieve voorbeelden zoals `MS-APPP-A01`, `MS-WEBOTA-S01`, `MS-DEVO-001` en ongeldige namen), integratietests, PDF-tests en testdata (seed), gemarkeerd als **dummy**, met minstens vier voorbeeldproducten: één met gedeelde VM's, één met hosting op Kubernetes, één in een Landingzone-tenant (Ontwikkel en Test in de O&T-tenant) en één in een Greenfield-tenant.
16. **Toekomstige uitbreidingen**: PSA/Sparx EA-import, Zabbix-koppeling voor `IP`, KPN-loadbalancergegevens en DFW-tags, met de bijbehorende uitbreidingspunten in het ontwerp.
17. **Fasering / roadmap**: een MVP en daarna volgende fasen tot de volledige applicatie, opgesplitst in implementeerbare stappen die Claude Code één voor één kan uitvoeren. Neem de functies voor dummydata op in het MVP, zodat er vanaf het begin handmatig mee getest kan worden.
18. **Aannames** (`A-xx`) en **Open vragen** (`Q-xx`).

## Kwaliteitseisen voor het PRD

- Elke requirement is uniek genummerd, toetsbaar en verwijst waar relevant naar de tabel en kolom in `ISK_data_v2.md`, naar `RD-xx`/`NC-xx` en naar de beslissing (`B-x`) in deze prompt.
- Geen vage termen zoals "snel", "gebruiksvriendelijk" of "flexibel" zonder meetbaar criterium.
- Iedere kolom uit `ISK_data_v2.md` komt terug in het datamodel. Sluit af met een **traceerbaarheidsmatrix** (kolom in ISK_data_v2.md → entiteit/veld → requirement-ID → afleidingsregel-ID).
- Maak onderscheid tussen wat in de bronnen staat, wat in deze prompt is beslist, en wat jij aanneemt of voorstelt.
