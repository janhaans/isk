# ISK Data

De Infrastamkaart (ISK) bundelt alle technische informatie van een product, zodat alle partijen die werk uitvoeren voor dat product deze informatie snel kunnen raadplegen. De ISK richt zich op het bundelen van informatie, niet op processen.

Dit document beschrijft welke gegevens de ISK bevat, waar ze vandaan komen en hoe ze worden ingevuld.

---

## 1. Uitgangspunten

1. **Eén ISK per product.** Elk product heeft precies één infrastamkaart. Wijzigingen in de tijd worden vastgelegd als versies van die ISK.
2. **Desired en Live.** De ISK beschrijft vooral de gewenste toestand (*Desired*). Een klein deel beschrijft de operationele toestand (*Live*). De kolom **State** geeft aan welke van de twee het is.
3. **Automatisch waar het kan.** Elk veld dat met een naamgevingsconventie of afleidingsregel kan worden bepaald, wordt automatisch ingevuld. Kan een veld maar gedeeltelijk worden bepaald, dan krijgt de gebruiker een voorstel.
4. **Handmatig gaat altijd voor.** Elke automatisch ingevulde waarde kan handmatig worden gewijzigd. Een handmatig gewijzigde waarde wordt daarna **nooit meer automatisch overschreven**. Alleen de gebruiker kan haar terugzetten naar de automatische waarde. Uitzondering: wat een VM (§3.3) of database (§3.6) bepaalt, ligt na het opslaan vast, en wat een loadbalancer (§3.5) bepaalt, ligt altijd vast. **Handmatig moet alles ingevuld kunnen worden, zonder restricties; dat geldt voor alle invoer.** Wijkt invoer af van een conventie of regel in dit document, dan geeft de applicatie een waarschuwing en slaat zij de waarde op. Geweigerd wordt alleen een leeg verplicht veld, een Tier die niet bij de rol past en wat technisch niet op te slaan is (een dubbele naam, een waarde die niet in de referentiedata staat of te lang is).
5. **OTAP-spiegeling.** De infrastructuur van Ontwikkel, Test en Acceptatie is een afspiegeling van Productie. Uitzondering: **Ontwikkel en Test zijn altijd enkelvoudig uitgevoerd**, dus zonder loadbalancer en zonder databasecluster. In Acceptatie en Productie staan alleen OLTP-databases in een cluster.
6. **Onbekend is leeg.** Is een gegeven (nog) onbekend, dan blijft het veld leeg.
7. **Bronnen.** Veel gegevens komen uit het PSA (Project Start Architecture) en indirect uit Sparx EA. Voorlopig worden ze handmatig ingevoerd. Later kunnen ze worden ingelezen uit een export in CSV of JSON.

---

## 2. Legenda

### Invoer
| Waarde | Betekenis |
|-|-|
| **Automatisch** | De applicatie vult het veld zelf in met een regel (zie kolom *Regel*). Handmatig wijzigen kan altijd, behalve bij gegevens van een VM, loadbalancer of database die vastliggen (§3.3, §3.5, §3.6). |
| **Voorstel** | De applicatie vult een waarde in zodra de benodigde invoer bekend is. De gebruiker kan hem aanpassen. Na het opslaan wijzigt de waarde niet meer vanzelf. |
| **Selectie** | Keuze uit een lijst (referentiedata, zie §4). *Enkel* = één keuze, *Meervoudig* = nul of meer keuzes. |
| **Handmatig** | Vrije invoer, eventueel gecontroleerd tegen een conventie. |

### State
| Waarde | Betekenis |
|-|-|
| **D** | Desired: gewenste toestand |
| **L** | Live: operationele toestand |
| *(leeg)* | Nog onbekend |

### Omgevingen
`O` = Ontwikkel, `T` = Test, `A` = Acceptatie, `P` = Productie. De kolom **OTAP** geeft aan in welke omgevingen een veld of object voorkomt.

### Verwijzingen
- `NC-xx` verwijst naar een naamgevingsconventie (§5).
- `RD-xx` verwijst naar referentiedata (§4).

---

## 3. Gegevensmodel

### 3.1 Overzicht van de relaties

```mermaid
erDiagram
    KAVEL ||--o{ PRODUCT : bevat
    TENANT }o--o{ KAVEL : "hoort bij"
    PRODUCT ||--|| ISK : heeft
    ISK ||--o{ ISK_VERSIE : "heeft versies"
    PRODUCT }o--o{ VM : gebruikt
    PRODUCT }o--o{ FILE_SHARE : mount
    PRODUCT ||--o{ PORTAAL_API : bestaat_uit
    PRODUCT ||--o{ DATABASE : heeft
    PRODUCT ||--o{ LOADBALANCER : heeft
    PRODUCT ||--o{ KUBERNETES : "gehost op"
    DATABASE |o--o| AG : "A/P, OLTP, MSSQL: 1 database per AG"
    DATABASE }o--o| INNODB_CLUSTER : "A/P, OLTP, MySQL"
    DATABASE }o--o| VM : "O/T, of Rapportage: op databaseserver"
    AG }o--|{ VM : cluster_members
    INNODB_CLUSTER }o--|{ VM : cluster_members
    LOADBALANCER }o--|{ VM : server_pool
```

### 3.2 Product

Elk product hoort bij precies één kavel en wordt gedeployed in Ontwikkel, Test, Acceptatie en Productie.

| Kolom | State | Bron | Invoer | Regel / validatie | Waarden |
|-|-|-|-|-|-|
| Productnaam | D | PSA | Handmatig | Verplicht | |
| Product_code | D | PSA | Handmatig | Verplicht, uniek. Wordt opgeslagen in **kleine letters**. | bijv. `ada` |
| Kavel | D | PSA | Selectie (enkel) | Verplicht | RD-01 |
| Tenant_AP | D | PSA | Automatisch | De tenant van de kavel (RD-02) als dat er één is; heeft de kavel er meer, dan kiest de gebruiker. "Geen" is mogelijk, bijv. voor een product dat alleen op het Kubernetes-platform draait. Bij voorkeur een tenant die bij de kavel hoort (RD-02); een andere tenant geeft een waarschuwing | RD-02 |
| Tenant_OT | D | | Automatisch | Is Tenant_AP een Landingzone-tenant, dan de O&T-tenant (10000067). Is het een Greenfield-tenant, dan gelijk aan Tenant_AP. Heeft het product geen Tenant_AP, dan ook geen Tenant_OT. "Geen" is ook apart te kiezen. | RD-02 |
| Kubernetes_cluster_OTA | D | PSA | Selectie (enkel), optioneel | Geldt voor Ontwikkel, Test en Acceptatie | RD-03 |
| Kubernetes_cluster_P | D | PSA | Selectie (enkel), optioneel | Geldt voor Productie | RD-03 |

### 3.3 VM

Een product heeft per omgeving 0 of meer VM's. Producten kunnen VM's delen. Een VM hoort altijd bij precies één omgeving.

| Kolom | State | Bron | Invoer | Regel / validatie | Waarden |
|-|-|-|-|-|-|
| Server_naam | D | PSA | Voorstel | NC-01. De applicatie stelt de naam samen uit OS (Windows → `MS`, Ubuntu → `LX`), rol (volgt uit de Tier), omgeving, kavel en volgnummer. De gebruiker vult het volgnummer zelf in; een tweede VM met dezelfde naam kan niet. Is de naam van een VM van een ander product, dan kan die VM worden gekoppeld; hoort de VM al bij dit product, dan meldt de applicatie dat. Een afwijkende naam geeft een waarschuwing. Na het opslaan liggen Server_naam, OS, rol, Tier en Omgeving vast; de overige gegevens blijven te wijzigen. Beheerservers (omgevingsletter `B`), `OTA`-servers en DEVO-machines (`MS-DEVO-…`) komen bij producten normaal niet voor; handmatig toevoegen kan en geeft een waarschuwing. | bijv. `MS-APPP-A01` |
| Tier | D | | Automatisch | Uit het ALIAS-deel van Server_naam (RD-06). Bij een nieuwe VM kiest de gebruiker de Tier; de rol volgt daaruit en is geen invoerveld | FE \| BE \| DB \| Reporting \| Batch |
| Omgeving | D | | Automatisch | Uit het OMGEVING-deel van Server_naam | O \| T \| A \| P |
| Tenant | D | | Automatisch | Tenant_AP of Tenant_OT van de producten op de VM, afhankelijk van de omgeving. Een VM staat in één tenant; producten op dezelfde VM staan dus in dezelfde tenant | RD-02 |
| Beheer | D | PSA | Selectie (enkel) | | Managed \| Unmanaged |
| VLAN | D | PSA | Handmatig | | |
| IP | L | Zabbix | Automatisch | **On hold**, nu niet van toepassing | |
| OS | D | PSA | Automatisch | Uit het PLATFORM-deel van Server_naam: `MS` → Windows, `LX` → Ubuntu | Windows \| Ubuntu |
| OS_versie | D | PSA | Selectie (enkel) | Alleen versies van het OS (Windows bij platform `MS`, Ubuntu bij `LX`). Een andere versie kan door eerst het OS te wijzigen | RD-07 |
| AD_domain | D | | Automatisch | Volledige domeinnaam bij kavel + omgeving (RD-04) | bijv. `mso.mhsrijk.nl` |
| Tier_block_storage | D | | Automatisch | Standaard Tier1 | Tier1 \| Tier2 \| Tier3 |
| DFW_tag | D | | — | **Toekomstig**, nu niet van toepassing | |

### 3.4 NAS (File Share)

Een product kan per omgeving 0 of meer File Shares mounten. Producten kunnen File Shares delen.

| Kolom | State | Bron | Invoer | Regel / validatie | Waarden |
|-|-|-|-|-|-|
| File_Share | D | | Handmatig | | |
| Omgeving | D | | Selectie (meervoudig) | | O \| T \| A \| P |

### 3.5 Loadbalancer

**OTAP:** alleen A en P. Een loadbalancer-VIP is er alleen als het product in die omgeving FE- en/of BE-VM's heeft.

LB_VIP_naam, Type_LB, Tier, Omgeving en Beheer liggen vast; zij volgen uit het product en zijn VM's. LB_VIP, Server_poort en Server_pool zijn te wijzigen.

| Kolom | State | Bron | Invoer | Regel / validatie | Waarden |
|-|-|-|-|-|-|
| LB_VIP_naam | D | | Automatisch | NC-04 | bijv. `ada-productie-fe` |
| LB_VIP | L | KPN | Handmatig | | |
| Type_LB | D | | Automatisch | Greenfield-tenant → Edge van die tenant, anders F5 (RD-02) | F5 \| Edge tenant DEZI(10000111) \| Edge tenant OLAV(10000141) |
| Tier | D | | Automatisch | Uit LB_VIP_naam | FE \| BE |
| Omgeving | D | | Automatisch | Uit LB_VIP_naam | A \| P |
| Beheer | D | | Automatisch | Altijd Managed | Managed |
| Server_pool | D | | Automatisch | Alle VM's van het product met dezelfde Tier en omgeving. De gebruiker kan er zelf uit kiezen | lijst van Server_naam |
| Server_poort | D | | Automatisch | Standaard 443 | 80 (HTTP) \| 443 (HTTPS) |

### 3.6 Database

Een product heeft **per omgeving 0 of meer databases**. Elke database in elke omgeving is een eigen record. Een database wordt altijd in alle vier de omgevingen tegelijk toegevoegd en verwijderd (OTAP-spiegeling). Toevoegen kan pas als er in elke omgeving een passende databaseserver is.

Na het opslaan liggen Database_naam, Omgeving, Database_rol, Database_suffix en RDBMS vast. RDBMS_versie, RDBMS_licentie, Beheer en de servers blijven per omgeving te wijzigen. Klopt een vast gegeven niet, dan verwijdert de gebruiker de database en voegt haar opnieuw toe. Een VM waar een database op staat, of die de enige server van een cluster met een database is, is niet te verwijderen of te ontkoppelen.

Waar een database staat, hangt af van omgeving en Database_rol:

| | OLTP | Rapportage |
|-|-|-|
| **O / T** | Op één databaseserver | Op één databaseserver |
| **A / P** | In een cluster: een eigen Availability Group (MSSQL) of een InnoDB Cluster (MySQL) | Op één databaseserver, **nooit** in een cluster |

- MSSQL gebruikt altijd de **Standard**-licentie. Daarom bevat een Availability Group **precies één database**. Heeft een product meerdere MSSQL OLTP-databases in een omgeving, dan heeft het ook evenveel AG's.
- Een InnoDB Cluster bevat alle MySQL OLTP-databases van het product in die omgeving.
- Op één databaseserver mogen meerdere databases staan.

| Kolom | State | Bron | Invoer | OTAP | Regel / validatie | Waarden |
|-|-|-|-|-|-|-|
| Database_suffix | D | DBA | Handmatig, optioneel | OTAP | Verplicht bij een tweede OLTP-database met hetzelfde RDBMS; elke OLTP-database heeft dan een eigen suffix en één ervan mag zonder. Bij voorkeur hoofdletters en cijfers, zonder spaties (anders een waarschuwing). | bijv. `REPORT` |
| Database_naam | D | DBA | Automatisch | OTAP | NC-05. Uniek binnen product en omgeving. Een afwijkende naam is bij het toevoegen per omgeving in te vullen en geeft een waarschuwing. | bijv. `ADA_PRD`, `ADA_REPORTING_PRD` |
| Database_rol | D | PSA | Selectie (enkel) | OTAP | | OLTP \| Rapportage |
| Omgeving | D | | Automatisch | OTAP | Vastgelegd bij het toevoegen: één record per omgeving | O \| T \| A \| P |
| Beheer | D | PSA | Automatisch | OTAP | Standaard Unmanaged | Managed \| Unmanaged |
| RDBMS | D | PSA | Selectie (enkel) | OTAP | | MSSQL \| MySQL |
| RDBMS_versie | D | PSA | Selectie (enkel) | OTAP | Alleen versies van het gekozen RDBMS | RD-08 |
| RDBMS_licentie | D | PSA | Automatisch | OTAP | MSSQL → Standard, MySQL → Standaard (RD-08); alleen licenties van het gekozen RDBMS | RD-08 |
| Database_server | D | | Voorstel | O, T; A, P bij Rapportage | Een VM van het product in dezelfde omgeving, OS passend bij RDBMS. OLTP: alias `DBS` (Tier=DB). Rapportage: altijd alias `DBE` (Tier=Reporting). Andere servers zijn niet te kiezen. Bij het wijzigen mag ook een passende VM van een ander product, met een waarschuwing. | Server_naam |
| Cluster | D | | Automatisch | A, P bij OLTP | MSSQL → de eigen AG van deze database, MySQL → het InnoDB Cluster van het product | AG_naam / InnoDB-cluster |

### 3.7 Always-On Availability Group (AG)

**OTAP:** alleen A en P. Voor MSSQL-databases met Database_rol=OLTP. Een MSSQL-server is altijd een Windows-server. Door de Standard-licentie bevat een AG **precies één database**: er is één AG per MSSQL OLTP-database per omgeving.

| Kolom | State | Bron | Invoer | Regel / validatie | Waarden |
|-|-|-|-|-|-|
| AG_naam | D | | Automatisch | NC-06. Gebruikt de Database_suffix van de database. | bijv. `ADA_AG`, `ADA_REPORT_AG` |
| Omgeving | D | | Automatisch | | A \| P |
| Database | D | | Automatisch | Precies één database van het product in deze omgeving, met RDBMS=MSSQL en Database_rol=OLTP | Database_naam |
| Cluster_members | D | | Automatisch | VM's van het product met alias `DBS`, OS=Windows en dezelfde omgeving. De gebruiker kan er zelf uit kiezen | lijst van Server_naam |
| AG_listener_naam | D | | Automatisch | NC-07. Gebruikt de Database_suffix van de database. | bijv. `ADA_AGLP`, `ADA_REPORT_AGLP` |
| AG_listener_VIP | L | | Handmatig | | |
| AG_listener_poort | D | | Automatisch | Standaard 1433 | 1433 |

### 3.8 MySQL InnoDB Cluster

**OTAP:** alleen A en P. Voor MySQL-databases met Database_rol=OLTP. Een MySQL-server is altijd een Linux-server (Ubuntu).

| Kolom | State | Bron | Invoer | Regel / validatie | Waarden |
|-|-|-|-|-|-|
| Omgeving | D | | Automatisch | | A \| P |
| Databases | D | | Automatisch | Databases van het product in deze omgeving met RDBMS=MySQL en Database_rol=OLTP | lijst van Database_naam |
| Cluster_members | D | | Automatisch | VM's van het product met alias `DBS`, OS=Ubuntu en dezelfde omgeving. De gebruiker kan er zelf uit kiezen | lijst van Server_naam |

### 3.9 Kubernetes

De FE en BE van een product kunnen in een Kubernetes-cluster draaien. In dat geval gelden dezelfde Endpoint_FE en Endpoint_BE als bij hosting op VM's. Een product heeft per omgeving maximaal één namespace.

| Kolom | State | Bron | Invoer | Regel / validatie | Waarden |
|-|-|-|-|-|-|
| Kubernetes_cluster | D | Product | Automatisch | Kubernetes_cluster_OTA of Kubernetes_cluster_P, afhankelijk van de omgeving | RD-03 |
| URL_API_Server | D | | Automatisch | Uit RD-03. Zolang de echte URL onbekend is, een placeholder. | |
| Omgeving | D | | Automatisch | | O \| T \| A \| P |
| Namespace | D | | Automatisch | NC-09 | bijv. `NS-ADA-P` |
| Kubernetes_manifests | | CBT | Handmatig | URL van de Azure DevOps-repo | Plain YAML \| Kustomize \| Helm |

### 3.10 Portaal / API

Een product bestaat uit 0 of meer portalen en API's.
- Een **portaal** draait op een FE- en een BE-server (of pod).
- Een **API** draait alleen op een BE-server (of pod).

| Kolom | State | Bron | Invoer | Regel / validatie | Waarden |
|-|-|-|-|-|-|
| Naam | D | PSA | Handmatig | Volgens de *Domeingerichte applicatie-referentiearchitectuur* | |
| Context | D | PSA | Selectie (enkel) | | RD-05 |
| Type | D | PSA | Selectie (enkel) | Bij een context die alleen een backend heeft (RD-05), geeft Portaal een waarschuwing | Portaal \| RestAPI \| SoapService |
| Endpoint_FE (per omgeving) | D | | Automatisch | NC-02. Leeg bij RestAPI en SoapService. | bijv. `ada-web-klant-dev.mso.mhsrijk.nl` |
| Endpoint_BE (per omgeving) | D | | Automatisch | NC-03 | bijv. `ada-app-klant.msp.mhscibg.nl` |
| Endpoint_extern_koppelvlak | D | Koppelvlak | Automatisch | NC-08. Per omgeving, behalve bij Systeem Zoek, Levering en Verwerking (één endpoint). | bijv. `acceptatie.beheer.ada.cibg.nl`, `api.ada.nl/zoeken` |
| Poort_extern_koppelvlak | L | Koppelvlak | Handmatig | | |
| JWT_authenticatie | | Koppelvlak | Selectie (enkel) | | Ja \| Nee |
| Authenticatiemiddel | | Koppelvlak | Selectie (meervoudig) | | RD-09 |

---

## 4. Referentiedata

Alle lijsten zijn door een beheerder aan te passen zonder codewijziging.

### RD-01 Kavels

| Kavel | Kavel-letter (NC-01) | Domeingroep (RD-04) | Productkavel |
|-|-|-|-|
| Algemeen | A | Standaard | Ja |
| Actieve Donorregister | A | Standaard | Ja |
| Zorro | A | Standaard | Ja |
| Koppelvlak | K | Standaard | Ja |
| SBVZ | C | Standaard | Ja |
| VIR | V | Standaard | Ja |
| NCPeH | N | Standaard | Ja |
| ZorgTSP (UZI) | U | UZI | Ja |
| OLAV | O | Standaard | Ja |
| O&T | — | Standaard (alleen O en T: mso.mhsrijk.nl, mst.mhsrijk.nl) | Nee: hier staan alleen Ontwikkel en Test van Landingzone-producten |

Vervallen (geen producten): DMS, LMA, PAM, DPMS, MCP, Beheer, Shared.

### RD-02 Tenants

| ID | Naam | Soort | Beheer | Kavel(s) |
|-|-|-|-|-|
| 10000083 | VGA | Landingzone | Managed | Algemeen, Zorro, Actieve Donorregister |
| 10000087 | VWS | Landingzone | Managed | Actieve Donorregister |
| 10000081 | Koppelvlak | Landingzone | Managed | Koppelvlak |
| 10000082 | SBVZ | Landingzone | Managed | SBVZ |
| 10000088 | VIR | Landingzone | Managed | VIR |
| 10000086 | NCPeH | Landingzone | Managed | NCPeH |
| 10000111 | RAAC DAF 2022/DEZI | Greenfield | Managed | ZorgTSP (UZI) |
| 10000141 | OLAV | Greenfield | Unmanaged | OLAV |
| 10000067 | O/T | O&T (wordt nooit gekozen, altijd afgeleid) | Unmanaged | O&T |

Gevolgen van de soort tenant:

| Soort | Ontwikkel en Test | Acceptatie en Productie | Type_LB |
|-|-|-|-|
| Landingzone | O&T-tenant (10000067) | Landingzone-tenant | F5 |
| Greenfield | Dezelfde Greenfield-tenant | Dezelfde Greenfield-tenant | Edge van die tenant |

### RD-03 Kubernetes-clusters

| Cluster | Omgevingen | URL_API_Server |
|-|-|-|
| MCP OTA | O, T, A | *placeholder* (nog onbekend) |
| MCP Prod | P | *placeholder* (nog onbekend) |

### RD-04 Domeinen per domeingroep en omgeving

| Domeingroep | O | T | A | P |
|-|-|-|-|-|
| Standaard | mso.mhsrijk.nl | mst.mhsrijk.nl | msa.mhscibg.nl | msp.mhscibg.nl |
| UZI | uzio.mhscibg.nl | uzit.mhscibg.nl | uzia.mhscibg.nl | uzip.mhscibg.nl |

Het domein wordt gebruikt voor AD_domain en als achtervoegsel van Endpoint_FE en Endpoint_BE.

### RD-05 Contexten

| Context | Endpoint-segment | Alleen backend | Sjabloon extern koppelvlak |
|-|-|-|-|
| Beheer | beheer | Nee | Standaard (NC-08) |
| Behandel | behandel | Nee | Standaard (NC-08) |
| Ketenpartner | ketenpartner | Nee | Standaard (NC-08) |
| Klant | klant | Nee | Standaard (NC-08) |
| Zoek | zoek | Nee | Standaard (NC-08) |
| Systeem | systeem | Nee | Standaard (NC-08) |
| KCC | kcc | Nee | Standaard (NC-08) |
| Systeem Zoek | systeemzoek | Ja | `api.{product_code}.nl/zoeken` |
| Levering | levering | Ja | `api.{product_code}.nl/data` |
| Verwerking | verwerking | Ja | `api.{product_code}.nl/leveren` |

### RD-06 Serverrollen (alias → Tier)

| Alias | Rol | Tier |
|-|-|-|
| WEB | Webserver | FE |
| APP | Applicatieserver | BE |
| DBS | Databaseserver | DB |
| DBE | Database Extended (DWH/SSIS/Reporting) | Reporting |
| BAT | Batch | Batch (komt zelden voor) |

Rol en Tier zijn 1-op-1: bij elke rol hoort één Tier en omgekeerd.

De overige rollen uit de servernaamconventie komen niet voor bij servers van een product.

### RD-07 Besturingssystemen

| OS | Versies |
|-|-|
| Windows | 2019 \| 2022 \| 2025 |
| Ubuntu | 22.04 LTS \| 24.04 LTS |

### RD-08 RDBMS

| RDBMS | Versies | Licenties |
|-|-|-|
| MSSQL | 2019 \| 2022 \| 2025 | Standard |
| MySQL | 8.4 LTS \| 9.7 LTS | Standaard |

### RD-09 Authenticatiemiddelen

Geen \| ADFS \| Big Login \| minvws login \| Email login \| DigiD \| DigiD machtiging \| DigiD voor bedrijven \| eHerkenning \| eIDAS \| UZI pas \| Totp \| Entra ID (cibg.nl) \| Dezi login

---

## 5. Naamgevingsconventies

**Hoofdletterregel:**
- **Kleine letters:** Product_code, alle endpoints en LB_VIP_naam.
- **Hoofdletters:** Server_naam, de korte AD-domeincode, Database_naam, AG_naam, AG_listener_naam en Namespace.

| ID | Veld | Conventie | Voorbeeld |
|-|-|-|-|
| NC-01 | Server_naam | `{PLATFORM}-{ALIAS}{OMGEVING}-{KAVEL}{VOLGNUMMER}`. PLATFORM: MS, LX. ALIAS: RD-06. OMGEVING: O, T, A, P. KAVEL: RD-01. VOLGNUMMER: 2 cijfers. | `MS-WEBP-A01`, `MS-APPT-A01` |
| NC-02 | Endpoint_FE | O/T: `{product_code}-web-{context}-dev.{domein}`. A/P: `{product_code}-web-{context}.{domein}` | `ada-web-klant-dev.mst.mhsrijk.nl` |
| NC-03 | Endpoint_BE | `{product_code}-app-{context}.{domein}` | `ada-app-systeemzoek.msa.mhscibg.nl` |
| NC-04 | LB_VIP_naam | `{product_code}-{acceptatie\|productie}-{fe\|be}` | `ada-acceptatie-be` |
| NC-05 | Database_naam | `{PRODUCT_CODE}_{DEV\|TST\|ACC\|PRD}`; met Database_suffix: `{PRODUCT_CODE}_{SUFFIX}_{DEV\|TST\|ACC\|PRD}`. Database_rol Rapportage: `{PRODUCT_CODE}_REPORTING_{DEV\|TST\|ACC\|PRD}`; met Database_suffix: `{PRODUCT_CODE}_REPORTING_{SUFFIX}_{DEV\|TST\|ACC\|PRD}` | `ADA_TST`, `ADA_REPORT_TST`, `ADA_REPORTING_TST` |
| NC-06 | AG_naam | `{PRODUCT_CODE}_AG`; met Database_suffix: `{PRODUCT_CODE}_{SUFFIX}_AG` | `ADA_AG`, `ADA_REPORT_AG` |
| NC-07 | AG_listener_naam | A: `{PRODUCT_CODE}_AGLA`. P: `{PRODUCT_CODE}_AGLP`. Met Database_suffix: `{PRODUCT_CODE}_{SUFFIX}_AGLA` / `_AGLP` | `ADA_AGLA`, `ADA_REPORT_AGLP` |
| NC-08 | Endpoint_extern_koppelvlak | **Standaard** (per omgeving): O: `ontwikkel.{context}.{product_code}.cibg.nl`. T: `test.{context}.{product_code}.cibg.nl`. A: `acceptatie.{context}.{product_code}.cibg.nl`. P: `{context}.{product_code}.cibg.nl`. **Systeem Zoek, Levering, Verwerking**: het vaste sjabloon uit RD-05 (één endpoint). | `test.klant.ada.cibg.nl`, `beheer.ada.cibg.nl`, `api.ada.nl/data` |
| NC-09 | Namespace (Kubernetes) | `NS-{PRODUCT_CODE}-{O\|T\|A\|P}` | `NS-ADA-A` |

`{context}` = het endpoint-segment uit RD-05. `{domein}` = het domein uit RD-04 bij de kavel en omgeving.
