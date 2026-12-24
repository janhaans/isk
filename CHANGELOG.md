# Changelog

Alle noemenswaardige wijzigingen in dit project staan in dit bestand. Het formaat volgt [Keep a Changelog](https://keepachangelog.com/nl/1.1.0/); de stappen volgen de roadmap in PRD §17.

## [Unreleased]

### Toegevoegd — Stap 1.5: databases, clusters en loadbalancers

- Tabblad Databases & clusters (S-03) met sub-tabbladen O/T/A/P, net als bij VM's; de knoppen voor toevoegen en verwijderen noemen alle vier de omgevingen (PRD 1.28): databases toevoegen, wijzigen en verwijderen (FR-048). Een nieuwe database komt altijd in O, T, A en P (PRD 1.21, US-03.03).
- Automatische Database_naam, Beheer, RDBMS_licentie en Database_server (DR-020 t/m DR-024). Bij één passende server is die ingevuld, bij meer kiest de gebruiker; past er nog geen server, dan is de database niet toe te voegen (PRD 1.21).
- Bij het toevoegen kiest de gebruiker per omgeving de servers: één Database_server (keuzerondjes), of bij een cluster de Cluster_members (aankruisvakjes), standaard alle passende (DR-024, DR-029, PRD 1.22).
- AG's en InnoDB Clusters ontstaan en verdwijnen vanzelf met de databases in A en P, met namen, listener, poort en Cluster_members (FR-030, FR-050, DR-025 t/m DR-030).
- Tabblad Loadbalancers: ontstaan vanzelf per omgeving (A, P) en Tier (FE, BE), met Type_LB, Server_poort en Server_pool (FR-047, DR-015 t/m DR-019, US-03.04).
- Afgeleide velden zijn te overschrijven en terug te zetten, behalve wat vastligt (FR-024 t/m FR-027). LB_VIP en AG_listener_VIP zijn vrije velden; een ongeldig IP-adres geeft een waarschuwing.
- Een afgeleid onderdeel met handmatige gegevens blijft staan als het niet meer nodig is, met een waarschuwing, en is dan te verwijderen (FR-030, VR-018).
- RDBMS_versie en RDBMS_licentie tonen alleen waarden van het gekozen RDBMS (FR-056).
- Een wijziging van een VM, een koppeling, Product_code of Tenant_AP werkt door in databases, clusters en loadbalancers; het impactoverzicht toont de nieuwe namen (FR-008, AR-1, AR-2).
- Product verwijderen verwijdert ook databases, clusters en loadbalancers; het overzicht telt ze (FR-100, FR-101). Verdwijnt daarbij een VM waarop een database van een ander product staat, dan wordt haar Database_server leeg.
- Migratie `0005_sta_lege_cluster_en_lb_velden_toe` (zie `docs/datamodel.md`); draai `uv run isk db upgrade`.

### Gewijzigd — Stap 1.5

- LB_VIP_naam, Type_LB, Tier, Omgeving en Beheer van een loadbalancer liggen vast; het wijzigformulier toont ze als tekst. LB_VIP, Server_poort en Server_pool blijven te wijzigen (FR-047, PRD 1.32).
- Bij het wijzigen van een loadbalancer toont Server_pool alleen VM's met dezelfde Tier en Omgeving; andere VM's zijn niet te kiezen (DR-019, FR-056, PRD 1.31).
- Tabblad VM's: binnen elke omgeving een tabel per Tier. Tabblad Loadbalancers: sub-tabbladen A en P, met een tabel per Tier (S-03, PRD 1.30).
- Bestaat een VM of File Share al bij het toevoegen, dan legt het formulier uit wat er kan (koppelen, of: hoort al bij dit product) in plaats van een foutmelding, ook na "Opslaan" (FR-042, FR-046, PRD 1.29).
- Database_suffix is verplicht bij een tweede OLTP-database met hetzelfde RDBMS, ook bij een zelf ingevulde naam; zo krijgen twee AG's nooit dezelfde naam (VR-009, PRD 1.27).
- Database_naam, Omgeving, Database_rol, Database_suffix en RDBMS van een opgeslagen database liggen vast; het wijzigformulier toont ze als tekst (FR-048, PRD 1.26).
- Een databasenaam die van de conventie afwijkt, is bij het toevoegen per omgeving in te vullen (DR-020, PRD 1.26).
- Een database verwijderen haalt haar weg uit alle vier de omgevingen (FR-048, PRD 1.26). Migratie `0007_voeg_reeks_aan_database_toe`; draai `uv run isk db upgrade`.
- Een VM waar een database op staat, of die de enige server van een cluster is, is niet te verwijderen of te ontkoppelen; het scherm zegt wat eerst moet gebeuren (FR-042, PRD 1.26).
- "Product verwijderen" noemt databases van andere producten die hun Database_server verliezen (FR-101).
- OLTP- en Rapportage-databases staan in aparte tabellen op het tabblad Databases & clusters (S-03, PRD 1.25).
- Een Rapportage-database heet `{product_code}_REPORTING_{omgeving}`, met suffix `{product_code}_REPORTING_{suffix}_{omgeving}`, en botst zo niet meer met de OLTP-database (DR-020, NC-05, PRD 1.24). Migratie `0006_voeg_reporting_databasenaam_toe`; draai `uv run isk db upgrade`.
- Ontbreekt er een databaseserver, dan zegt de melding welke: een OLTP- of rapportage-databaseserver, met het OS en `DBS` of `DBE` in de Server_naam (US-03.03, PRD 1.24).
- Bij een database en bij Cluster_members zijn alleen servers te kiezen waar de database op mag staan: `DBS` voor OLTP, `DBE` voor Rapportage, in dezelfde omgeving en met het juiste OS (VR-011, DR-024, DR-029, PRD 1.23).
- Het databaseformulier meldt tijdens het invullen niet meer dat RDBMS_versie ontbreekt (VR-016).
- Alle formulieren, ook die van product en VM: achter de naam van een veld dat leeg mag blijven, staat "(optioneel)" (FR-063, §9.1, PRD 1.19).
- Tenant en AD_domain van een VM zijn verplicht: zonder waarde wordt opslaan geweigerd (FR-063, PRD 1.20).
- De melding bij een afwijkende naam noemt "de naamgevingsconventie" in plaats van de code ervan (VR-023, NFR-041).

### Handmatige teststappen — Stap 1.5

1. `uv run isk db upgrade`, `uv run isk serve --dev`, aanmelden als beheerder, product `tstada` (Algemeen, 10000083 VGA) aanmaken.
2. VM's toevoegen: `MS-DBSO-A91`, `MS-DBST-A91`, `MS-DBSA-A91`, `MS-DBSA-A92`, `MS-DBSP-A91`, `MS-DBSP-A92`, `MS-WEBP-A91`, `MS-WEBP-A92`.
3. "Loadbalancers" → sub-tabblad P → `tstada-productie-fe` met beide WEB-servers. "Wijzigen" → LB_VIP_naam, Type_LB, Tier, Omgeving en Beheer staan er als tekst; Server_pool toont alleen die twee VM's → LB_VIP `192.0.2.10` → Opslaan.
4. "Databases & clusters" → "+ Database toevoegen (O, T, A en P)": OLTP, MSSQL, 2022 → onder "Servers per omgeving" zijn de servers al gekozen → Opslaan. Elk sub-tabblad O, T, A en P toont één database: `TSTADA_DEV`, `_TST`, `_ACC` en `_PRD`. In A en P staat ook AG `TSTADA_AG` met `TSTADA_AGLA` en `TSTADA_AGLP`.
5. Nogmaals een database toevoegen zonder suffix → geweigerd, ook met eigen namen: vul een Database_suffix in. Met suffix `REPORT` lukt het. Kies daarna Rapportage → de melding noemt de ontbrekende rapportage-databaseserver; voeg `MS-DBEO-A91`, `MS-DBET-A91`, `MS-DBEA-A91` en `MS-DBEP-A91` toe → zonder suffix ontstaan `TSTADA_REPORTING_DEV` t/m `_PRD`.
6. `MS-WEBP-A91` en `MS-WEBP-A92` verwijderen → de loadbalancer blijft staan met een waarschuwing, omdat LB_VIP is ingevuld → "Verwijderen".
7. Van `TSTADA_DEV` op "Wijzigen" → naam, omgeving, rol, suffix en RDBMS staan er als tekst. `MS-DBSO-A91` verwijderen → het scherm meldt dat `TSTADA_DEV` erop staat.
8. `TSTADA_PRD` verwijderen → de bevestiging noemt de database in alle vier de omgevingen en AG `TSTADA_AG` in Acceptatie en Productie → bevestigen → alles daarvan is weg.
9. `tstada` verwijderen → het overzicht telt databases en clusters → bevestigen → alles is weg.

### Toegevoegd — Stap 1.4: VM's en File Shares

- Tabblad VM's (S-03) met sub-tabbladen O/T/A/P: toevoegen met automatisch samengestelde Server_naam (FR-023, FR-041, DR-005), controle tegen NC-01 (VR-004 t/m VR-007, VR-020), afgeleide Tier, Omgeving, OS, Tenant, AD_domain en Tier_block_storage (FR-021, DR-004, DR-006 t/m DR-010), IP alleen-lezen en leeg (FR-045), DFW_tag verborgen (FR-044).
- Overschrijven van elk afgeleid VM-veld en van Tenant_OT, "Terugzetten" met bevestiging, melding bij een gewijzigde afleiding (FR-024 t/m FR-027, VR-015) en "Wacht op: ..." bij ontbrekende invoer (FR-022).
- Tabblad File Shares: toevoegen en wijzigen, naam uniek zonder onderscheid in hoofdletters (FR-046, A-07).
- Bestaande VM's en File Shares zoeken, koppelen en ontkoppelen; verwijderen alleen als niemand het object nog gebruikt en na bevestiging (FR-042).
- Herberekening van Tenant en AD_domain van de eigen VM's bij een wijziging van kavel of tenant, met automatische auditregels en in het impactoverzicht (FR-008, FR-028, FR-136, AR-1, AR-2).
- Product verwijderen met VM's en File Shares: overzicht van wat verdwijnt en wat blijft, behoud van gedeelde objecten met herberekening (FR-101 t/m FR-103).
- Formulieren passen zich aan zonder volledige paginaherlaad met het lokaal meegeleverde HTMX 2.0.11: OS_versie na OS, Tenant_AP na Kavel, genormaliseerde Product_code (FR-056, NFR-043). Zonder JavaScript werkt een knop.
- Migratie `0002_voeg_gekoppeld_op_toe_aan_product_file_share` (nodig voor FR-103; zie `docs/datamodel.md`).

### Gewijzigd — Stap 1.4

- Rol is geen invoerveld meer op het formulier "VM toevoegen": de gebruiker kiest de Tier en de rol volgt daaruit, FE–WEB, BE–APP, DB–DBS, Reporting–DBE, Batch–BAT (DR-006, FR-041, PRD 1.16). Een Tier die niet bij de rol in een getypte Server_naam past, wordt geweigerd (VR-005); een opgeslagen VM houdt haar Tier.
- Rustiger VM-formulier: het kader "Tenant, domein en opslag", IP en de teksten bij Volgnummer, Server_naam, AD_domain en OS_versie zijn weg (FR-022, FR-045, PRD 1.16).
- AD_domain bevat de volledige domeinnaam, bijv. `mso.mhsrijk.nl` in plaats van `MSO`; migratie `0004_volledige_domeinnaam_in_ad_domain` zet bestaande automatische waarden om (DR-009, PRD 1.18).
- Een getypte Server_naam vult ook Volgnummer in; het veld is dan alleen-lezen (FR-041, DR-005, PRD 1.17).
- Invoervelden zijn even groot en uitgelijnd; een kader in een formulier is heel lichtgrijs (§9.1, PRD 1.16).
- Het productoverzicht toont Tenant_AP niet meer; die staat op het tabblad Algemeen (S-01, PRD 1.16).
- Een leeg verplicht veld krijgt bij het opslaan een rode rand en opslaan lukt pas als het een waarde heeft (FR-063, VR-016, PRD 1.15). Dat geldt voor producten, VM's en File Shares; alle lege velden worden tegelijk gemeld.
- Velden tonen alleen hun waarde: de markeringen A en H, "(leeg)" en "automatisch: ..." zijn weg, en IP toont "—" (§9.1, FR-045, PRD 1.15). "Terugzetten" staat nu op het wijzigformulier (FR-027).
- Tabellen hebben ook lijnen tussen de kolommen (§9.1).
- Alle schermen hebben een minimale, lichte vormgeving met één oranje accentkleur (§9.1, NFR-040, PRD 1.14). Alleen de opmaak is gewijzigd.
- Server_naam, OS, rol, Tier en omgeving van een opgeslagen VM zijn niet meer te wijzigen; Tenant, AD_domain, Tier_block_storage, OS_versie, Beheer en VLAN wel (FR-040, PRD 1.13).
- Een VM in een andere tenant dan een product erop geeft een waarschuwing (VR-019).
- Een VM of File Share heeft geen eigenaar-product meer; producten worden erop gehost (A-06, FR-103, PRD 1.12). De kolom Gedeeld toont alleen de producten. Tenant en AD_domain volgen uit de producten op de VM; staat een product in een andere tenant dan de VM, dan volgt waarschuwing VR-019 (DR-004, DR-009). Migratie `0003` verwijdert de kolommen; draai `uv run isk db upgrade`.
- `isk db upgrade` voert migraties alles-of-niets uit en controleert daarna de verwijzingen tussen tabellen (NFR-033).
- Bestaat een ingevoerde Server_naam of File_Share al bij een ander product, dan biedt het toevoegformulier een knop om die VM of File Share meteen te koppelen (FR-041, FR-042, FR-046, DR-005, PRD 1.11). Na het koppelen opent het tabblad van de omgeving waarin de VM staat; de zoekresultaten bij "Bestaande ... koppelen" tonen nu ook de omgeving.
- Tenant_AP en Tenant_OT tonen op het productformulier de automatisch bepaalde tenant zodra de kavel bekend is, en hebben een keuze "geen" voor producten zonder tenant, bijvoorbeeld alleen op het Kubernetes-platform (FR-005, FR-006, FR-063, DR-002, DR-003, PRD 1.10). Een automatische Tenant_AP volgt een kavelwissel; een gekozen tenant blijft staan (FR-009).
- Schermen en meldingen tonen geen regelcodes meer; de code van een bevinding staat in de tooltip (NFR-041).
- Geen restricties op handmatige invoer (AR-10, PRD 1.5): afwijkende invoer wordt opgeslagen met een waarschuwing. Dat geldt nu ook voor beheerservers (`B`), `OTA` en DEVO-machines (VR-020), het formaat van Product_code (VR-001), Kavel (VR-002), Tenant_AP (VR-003), Kubernetes-clusters (FR-007), een Database_server van een ander product (VR-011) en een OS_versie van een ander OS (nieuw: VR-025). Keuzelijsten tonen eerst wat past en daarna de overige waarden. Alleen invoer die technisch niet op te slaan is, geeft nog een fout.
- De knop in de lijst van VM's en File Shares heet "Verwijderen" als alleen dit product het object gebruikt en "Ontkoppelen" als het gedeeld is; het bevestigingsscherm noemt het gevolg (FR-042, FR-046, PRD 1.9).
- "Formulier bijwerken" en "Tenants van deze kavel tonen" zijn alleen nog zichtbaar als JavaScript uitstaat (FR-056, PRD 1.9). Enter in een formulier slaat nu op.
- Server_naam van een nieuwe VM wordt automatisch samengesteld uit OS, rol, omgeving, kavel en een handmatig volgnummer; de stap "Overnemen" vervalt (FR-023, FR-041, DR-005, PRD 1.8). Een volgnummer dat niet vrij is, wordt geweigerd met het eerstvolgende vrije nummer als hulp. Tier, Tenant, AD_domain en de andere velden zijn al ingevuld voordat het volgnummer bekend is. De naam van een bestaande VM wijzigt niet vanzelf.
- VM-formulier zonder dubbele velden (FR-041, DR-005, DR-007, PRD 1.7): OS vervangt Platform en er is één veld Omgeving, standaard die van het tabblad. Beide bepalen de naam; volgt dezelfde waarde uit de Server_naam, dan blijft het veld automatisch, anders is het een overschrijving.
- AD_domain toont de automatische waarde in het veld zelf, zoals de andere afgeleide velden (FR-024).
- OS_versie toont alleen versies van het OS: bij Windows alleen Windows, bij Ubuntu alleen Ubuntu, ook als er nog geen rol of Server_naam is (FR-056, PRD 1.6). Past een gekozen versie niet meer na een ander OS, dan vervalt zij in het formulier; een al opgeslagen afwijkende versie blijft zichtbaar met waarschuwing VR-025. Handmatige teststap: "VM toevoegen" → OS Windows → OS_versie toont alleen Windows-versies.
- NC-01 en RD-10 kennen alleen nog de platforms `MS` en `LX`; `LB`, `VA`, `NS` en `PD` zijn geen VM's en vervallen (NC-01, RD-10, FR-041, DR-005, PRD 1.5). Een zelf ingevoerde naam met zo'n platform geeft waarschuwing VR-004. De beginwaarden (versie 1 van NC-01) zijn gecorrigeerd omdat er nog geen productiedatabase is; een bestaande testdatabase houdt de oude waarden en moet opnieuw worden aangemaakt. Handmatige teststap: de naam `PD-APPP-A01` geeft een waarschuwing.
- Bevindingen noemen het onderdeel (bijv. de Server_naam); productoverzicht en product tellen de bevindingen van VM's mee.
- De audit trail legt een gewijzigde veldstatus vast als aparte regel (`<veld>.veldstatus`, FR-134).
- De gekozen omgeving op het VM-formulier gaat voor de omgeving in het webadres; zonder HTMX won het webadres.
- Een gelijktijdige wijziging tussen lezen en schrijven geeft HTTP 409 in plaats van een onverwachte fout (NFR-021).

### Opmerkingen — Stap 1.4

- Omgeving volgt uit Server_naam (DR-007). Kiest de gebruiker op het formulier een andere omgeving dan die in de naam, dan geldt de keuze, met waarschuwing VR-004.
- VR-007 meldt een kavel-letter die niet (meer) past.
- Een VM is te wijzigen vanuit elk gekoppeld product; alle gekoppelde producten krijgen dan een nieuwe `versie_teller`.
- Bij "Product verwijderen" ontstaan naast de ene auditregel van FR-105 alleen (automatische) regels als Tenant of AD_domain van een VM die blijft echt wijzigt (FR-136).
- RDBMS_versie en RDBMS_licentie na RDBMS (FR-056) volgen met de databases in stap 1.5; ook daar alleen passende waarden (PRD 1.6).

### Handmatige teststappen — Stap 1.4

1. `uv run isk db upgrade`, `uv run isk serve --dev`, aanmelden als beheerder, product `tstada` (Algemeen, 10000083 VGA) en `tstuzi` (ZorgTSP (UZI), 10000111) aanmaken.
2. `tstada` → VM's → P → "VM toevoegen": OS Windows, Tier DB, volgnummer 91 → Server_naam `MS-DBSP-A91` → OS_versie 2022, Beheer Managed → Opslaan → DB, msp.mhscibg.nl, 10000083. Nogmaals met volgnummer 91 → geweigerd: niet vrij.
3. "Wijzigen": Server_naam, OS, rol, Tier en omgeving staan er als tekst. Tier_block_storage Tier2 → markering H → "Terugzetten" → bevestigen → Tier1 (A).
4. Omgeving A kiezen en naam `MS-APPB-A01` toevoegen → opgeslagen in A met de beheerdomein-waarschuwing; hetzelfde voor `MS-DEVO-001`.
5. `tstuzi` → "Bestaande VM koppelen" → zoeken op `DBS` → Koppelen → kolom Gedeeld toont beide producten; waarschuwing: verschillende tenants.
6. File Share `\\test-fs01\gedeeld` (O, P) toevoegen bij `tstada`.
7. `tstada` verwijderen → overzicht noemt de gedeelde VM (`tstuzi`) → bevestigen → de VM staat bij `tstuzi` met AD_domain uzip.mhscibg.nl.

### Toegevoegd — Stap 1.3: web-basis

- App factory `create_app` met CSRF op alle POST-routes (NFR-011), Jinja2-autoescape (NFR-014), beveiligingsheaders en `X-Request-ID` (NFR-016), roterend applicatielog met request-ID, gebruiker, route en duur (NFR-035), Nederlandse foutpagina's met request-ID en stacktrace in het log (NFR-036); de app start niet op een verouderd schema (NFR-033).
- Aanmelden: `header`-modus met de gebruikersnaam van IIS, alleen van een vertrouwd proxyadres (FR-130, NFR-015); `dev`-modus met keuze van een naam (FR-131). Onbekende gebruikers worden Lezer, gedeactiveerde krijgen geen toegang (A-17).
- Rollen Lezer, Invoerder en Beheerder, cumulatief (§2.2): controle per route (`requires_role`, HTTP 403) én in de service; knoppen alleen bij de juiste rol (FR-132, FR-133, NFR-012).
- Audit trail schrijven: `AuditWriter` met één `correlatie_id` per gebruikershandeling; afgeleide wijzigingen met automatisch = ja op naam van dezelfde gebruiker (FR-134, FR-136).
- Productoverzicht S-01 (basis): Product_code, Productnaam, Kavel, Tenant_AP, laatste versie, aantallen waarschuwingen en fouten/onvolledig, paginering per 50.
- Product aanmaken (S-02) en wijzigen (S-03, tabblad Algemeen): Product_code genormaliseerd en uniek (FR-003, DR-001, VR-001), alleen actieve productkavels (FR-004, VR-002), Tenant_AP uit de tenants van de kavel met voorselectie (FR-005, DR-002, VR-003), Tenant_OT afgeleid (FR-006, DR-003), Kubernetes-clusters per omgeving (FR-007), veldstatus met markering A/H, bevindingen, aangemaakt/gewijzigd op en door (FR-011).
- Impactoverzicht vóór opslaan bij een wijziging van Product_code, Kavel of Tenant_AP: afgeleide waarden die wijzigen, overschreven waarden die blijven, bevindingen die ontstaan (FR-008, A-36); na een kavelwissel blijft Tenant_AP staan met VR-003 Onvolledig (FR-009); optimistic locking met melding (NFR-021).
- Product verwijderen (S-12, basis): overzicht met aantallen en ISK-versies, bevestigen met de Product_code, alleen Beheerder, één transactie voor product, ISK, ISK-versies met PDF's, regelset en veldstatussen, één auditregel met de aantallen (FR-100, FR-101, FR-104, FR-105, A-19).
- CLI: `isk create-user` (FR-132) en `isk serve` (Waitress; `--dev` voor de ontwikkelserver, niet in productie).
- Domein: `resolve_tenant_ap` (DR-002 met FR-009), `AuditActie`, en `isk.domain.tijd` voor weergave in Europe/Amsterdam zonder `tzdata` (NFR-041, ADR-011).
- Tests: services (product, verwijderen, gebruikers), webroutes via de Flask-testclient (o.a. NFR-012: een Lezer krijgt 403 op elke wijzigende route; FR-104: tabellen vóór en na verwijderen vergeleken), CLI, tijdzone; importgrenstest uitgebreid: `isk.web` importeert niets uit `isk.persistence`.
- Documentatie: weblaag en services in `docs/architectuur.md`, gebruikers, aanmelden, starten en log in `docs/beheer.md`, gebruik van `veldstatus` in `docs/datamodel.md`, ADR-011, README.

### Opmerkingen — Stap 1.3

- Zonder JavaScript ververst de knop "Tenants van deze kavel tonen" de keuzelijst Tenant_AP (§9.1: basisfuncties werken zonder JavaScript). De afhankelijke keuzelijsten met HTMX en het live tonen van de genormaliseerde Product_code volgen in stap 1.4, waar de roadmap HTMX noemt.
- Een Tenant_AP die gelijk is aan de voorselectie blijft `automatisch`; een andere keuze is `overschreven`; leegmaken zet terug naar de voorselectie. Een door de gebruiker gekozen Tenant_AP telt in audit en impactoverzicht niet als automatische wijziging.
- Het impactoverzicht bevat in deze stap alleen Tenant_AP en Tenant_OT; endpoints, namen en VM-tenants komen erbij met hun objecten (stappen 1.4 t/m 1.6).
- `isk create-user` schrijft de auditregel op naam van de gebruiker zelf, omdat de CLI geen aangemelde gebruiker heeft.
- Productoverzicht: zoeken en filters volgen in stap 3.1 (FR-120); het menu toont alleen "Producten" zolang de andere schermen er niet zijn.

### Handmatige teststappen — Stap 1.3

1. `uv run isk db upgrade`, `uv run isk seed`, `uv run isk create-user "DOMEIN\beheerder" --rol beheerder --naam "Test Beheerder"`.
2. `uv run isk serve --dev`, naar `http://127.0.0.1:8080/`, aanmelden als `DOMEIN\beheerder`.
3. "Nieuw product": Productnaam "Test ADA", Product_code `TSTADA`, kavel Algemeen → product `tstada` met Tenant_AP 10000083 VGA (A) en Tenant_OT 10000067 O/T (A).
4. "Wijzigen", kavel OLAV, opslaan → impactoverzicht met bevinding "Tenant 10000083 VGA hoort niet bij kavel OLAV." → bevestigen → bevinding Onvolledig op het product.
5. "Product verwijderen" → overzicht → `tstada` typen → "Definitief verwijderen" → het product staat niet meer in het overzicht.
6. Aanmelden als een nieuwe naam (Lezer): geen knoppen "Nieuw product", "Wijzigen" of "Product verwijderen"; `/producten/nieuw` geeft "Geen toegang".

### Toegevoegd — Stap 1.2: persistentie

- SQLAlchemy-modellen voor alle 42 tabellen uit PRD §6 en §8 (`isk.persistence.models`), zonder bedrijfslogica; standaardkolommen, vaste constraintnamen, CHECK-constraints op formele waarden en `ON DELETE CASCADE` alleen voor zuivere productonderdelen (§6.5, ADR-002).
- Eerste migratie `0001_eerste_schema`, met triggers voor FR-002 (ISK ontstaat met het product en bestaat niet zonder product), ADR-007 (conventieversies onveranderlijk) en FR-085 (regelsetrij hoort bij haar regel). Migraties worden met het package meegeleverd; `alembic.ini` voor ontwikkelaars.
- SQLite-pragma's bij elke verbinding: WAL, `busy_timeout` 5000 ms, `foreign_keys` aan; optimistic locking via `product.versie_teller` (NFR-021). Tijdstippen in UTC (`UtcDateTime`).
- `uv run isk db upgrade` (migreren, ook een nieuwe database) en `uv run isk seed`; de seed weigert te draaien op een verouderd schema (NFR-033, controle `check_up_to_date` voor `isk serve` in stap 1.3).
- Seed met alle beginwaarden uit §8 (`seed/beginwaarden.json`, 125 rijen, versie 1 van NC-01 t/m NC-09 en KT-01 t/m KT-04): idempotent, voegt alleen ontbrekende waarden toe, laat gewijzigde en gedeactiveerde waarden ongemoeid, en controleert de conventies met de domeinparser vóór het opslaan (FR-093, FR-082).
- Repositories: referentiedata als domeinobject (`load_reference_data`), actieve versies en nieuwe versies van naamgevingsregels (FR-084), regelset per product vastleggen en laden (FR-085), product aanmaken met ISK en regelset in één transactie (FR-002), gebruikers hoofdletterongevoelig (A-17). Service `isk.services.database` beheert de transacties van migreren en seeden.
- `Rol` als systeemcode in `isk.domain.codes`.
- Integratietests (`tests/integration`) met per test een tijdelijke SQLite-database: modellen en migratie lopen gelijk, migratie is terug te draaien, pragma's, NFR-033, seed (aantallen, idempotent, gewijzigde waarden blijven, ongeldige conventie → niets opgeslagen), seed levert exact de referentiedata en regelset van de domeinfixture, FR-002, FR-084, FR-085, ADR-007, NFR-021, uniciteit en CLI.
- De beginwaarden voor de tests staan nu in `tests/fixtures/beginwaarden.py` (gedeeld door unit- en integratietests); `pythonpath` (pytest) en `explicit_package_bases` (mypy) zijn daarop ingesteld.
- Documentatie: schema, triggers, seed en verschillen met het PRD in `docs/datamodel.md`; persistentielaag in `docs/architectuur.md`; database inrichten in `docs/beheer.md`; README; in `CLAUDE.md` het migratiecommando met `--rev-id`.

### Opmerkingen — Stap 1.2

- De Edge-koppeling (B-8) staat als `tenant.edge_type_lb_id` aan de tenantkant, om een kringverwijzing tenant ↔ keuzelijst_waarde te vermijden; zie `docs/datamodel.md`.
- Door de FR-002-trigger verwijdert "Product verwijderen" (FR-100, stap 1.3) de ISK en haar versies via de cascade van het product, niet als aparte stap ervóór.
- `versie_teller` wordt door SQLAlchemy bij elke wijziging van de productrij verhoogd; de servicelaag moet de productrij bij elke wijziging van het aggregaat aanraken (stap 1.4).
- DoD-punt 7 (`uv run isk serve --dev`, test-ISK invoeren) is in deze stap niet van toepassing: de webapplicatie komt in stap 1.3.

### Handmatige teststappen — Stap 1.2

1. `$env:ISK_CONFIG` naar een configuratie met een tijdelijk `database.path` laten wijzen en `uv run isk seed` draaien: foutmelding dat eerst `isk db upgrade` nodig is.
2. `uv run isk db upgrade`: "staat op migratie 0001".
3. `uv run isk seed`: 125 waarden toegevoegd, met aantallen per tabel. Nogmaals `uv run isk seed`: niets toegevoegd.
4. `uv run alembic current` en `uv run alembic check`: `0001 (head)` en "No new upgrade operations detected".

### Toegevoegd — Stap 1.1: domeinmodule

- `isk.domain.codes`: stabiele codes van systeemwaarden als `StrEnum` (Omgeving, Tier, Database_rol, Type, Beheer, soort tenant, clustertype, regelcodes, veldstatus, versiestatus, bevindingniveau) (NFR-055, FR-091).
- `isk.domain.refdata` en `isk.domain.model`: onveranderlijke dataclasses voor referentiedata (RD-01 t/m RD-12) en voor het aggregaat zoals de regels het gebruiken, met afleidingssleutels `LB:{omgeving}:{tier}`, `AG:db={id}`, `INNODB:{omgeving}`, `K8S:{omgeving}` (AR-9).
- Conventie-engine (`isk.domain.conventions`, PRD §8.3): sjablonen met hoofdletterongevoelige placeholders, hoofdletterinstelling (AR-7), varianten per omgeving/context/suffix met keuze context > omgeving > algemeen, omgevings- en tierwaarden, sjabloon → regex voor ontleden; inlezen en controleren van `definitie_json` (onbekende placeholder, accolades, ontbrekende variant/omgevingswaarde/tierwaarde) (FR-081, FR-082); regelset met alle NC's en KT's (FR-085).
- NC-01 met beheerbare validatieregel (FR-086): ruim en strikt ontleden, uitzonderingen, VR-004 (waarschuwing) en VR-020 (fout voor `B`, `OTA` en DEVO, Q-14).
- Afleidingsregels DR-001 t/m DR-033 als zuivere functies (`isk.domain.derivation`), inclusief de bevindingen die het PRD bij ontbrekende invoer noemt (DR-009, DR-017, DR-024, DR-025, DR-028, KT-04) en het aanmaak-/verwijderplan voor afgeleide objecten op afleidingssleutel (FR-030, VR-018).
- Validatieregels VR-001 t/m VR-024 (VR-019 vervallen) met de niveaus en meldingen uit PRD §7.3 (besluit 1.4: afwijken van een conventie is een waarschuwing); verplichte velden voor definitief (FR-063); blokkade van opslaan en definitief publiceren (FR-060, FR-074).
- Overschrijflogica (`isk.domain.overrides`): afleiden, overschrijven, voorstel overnemen, terugzetten en melding VR-015 (AR-1 stap 4, AR-3 t/m AR-6, FR-023 t/m FR-027).
- Versienummering volgens §10.3 (`isk.domain.versioning`).
- Unit tests (`tests/unit/domain`) met de beginwaarden uit PRD §8 als fixture: alle voorbeelden uit §7.2 en de tabel uit §15.1, per DR en VR een positieve en negatieve test, en een test dat elk DR-, VR- en NC-ID uit het PRD in de domeincode en elk DR- en VR-ID in een testnaam voorkomt (NFR-054). Dekking `isk.domain` 99%.
- Documentatie: formaat van `definitie_json` in `docs/datamodel.md`, opbouw van de domeinmodule in `docs/architectuur.md`, README bijgewerkt.

### Opmerkingen — Stap 1.1

- De orkestratie `herbereken(product)` (AR-1) die alle regels op het hele aggregaat toepast, volgt in stap 1.4 samen met de services; snapshot en diff staan in de roadmap bij stap 1.8 en 3.2.
- Meldingsteksten die het PRD niet letterlijk geeft, zijn in de geest van §7.3 geformuleerd: "Kavel is verplicht." (VR-002), "Geen vrij volgnummer beschikbaar" (DR-005), de Onvolledig-meldingen bij DR-017, DR-024 en DR-028, en de deelmeldingen van VR-012 voor databases in een verkeerd cluster.
- DR-021: de omgeving van een database blijft de aanmaakomgeving; het einde van een overschreven Database_naam wordt alleen gebruikt voor waarschuwing VR-021.
- DoD-punt 7 (`uv run isk serve --dev`, test-ISK invoeren) is in deze stap niet van toepassing: de webapplicatie komt in stap 1.3. Er zijn geen schemawijzigingen.

### Handmatige teststappen — Stap 1.1

1. `uv run pytest tests/unit/domain -v -k dr011`: toont de Endpoint_FE-voorbeelden uit §7.2 (met `-dev` alleen in O/T).
2. `uv run pytest --cov=isk.domain --cov-report=term-missing`: dekking ≥ 90%.

### Toegevoegd — Stap 0.1: projectskelet

- Projectskelet met src-layout (package `isk`), `.python-version` (3.13) en `pyproject.toml` met de configuratie van Ruff (NFR-051, NFR-056, NFR-061), mypy (strict voor `isk.domain` en `isk.services`, NFR-052) en pytest/coverage (drempel 75% totaal, NFR-053).
- Runtime-dependencies uit PRD §12.5 (`flask`, `flask-wtf`, `sqlalchemy`, `alembic`, `reportlab`, `waitress`, `pydantic`) en dev-dependencies (`pytest`, `pytest-cov`, `ruff`, `mypy`, `pypdf`), vastgelegd in `uv.lock` (NFR-071).
- Lege laagpakketten `domain`, `services`, `persistence`, `pdf`, `integrations` en `web` (§12.4).
- CLI-skelet `isk` met `--help`, `--version` en `isk config` (configuratie controleren en tonen, zonder geheim).
- `isk.config`: configuratie uit TOML (`ISK_CONFIG` of `config.toml`) plus `ISK_SECRET_KEY` uit de omgeving; onbekende sleutels en ongeldige waarden worden geweigerd; in productie verplicht geheim van ≥ 32 tekens en `auth.mode = "header"` (ADR-010, NFR-013, ADR-005).
- `config.example.toml` (PRD §14.4); `config.toml` staat in `.gitignore`.
- Importgrenstest: `isk.domain` importeert niets uit `flask`, `sqlalchemy`, `isk.web`, `isk.persistence`, `isk.pdf` of `isk.services`, met positieve en negatieve tests van de controle zelf (NFR-050).
- Documentatie: `README.md`, `CHANGELOG.md`, ADR-001 t/m ADR-010 (`docs/adr/`), `docs/architectuur.md`, `docs/datamodel.md` (nog geen schema) en `docs/beheer.md` (configuratie) (NFR-060). `CLAUDE.md` bestond al en volgt §13.

### Opmerkingen — Stap 0.1

- Ruff slaat `docs/` over: Ruff formatteert ook codefragmenten in Markdown, en de fragmenten in het PRD zijn illustratief en moeten ongewijzigd blijven.
- DoD-punt 7 (`uv run isk serve --dev`, test-ISK invoeren) is in deze stap niet van toepassing: de webapplicatie komt in stap 1.3.

### Handmatige teststappen — Stap 0.1

1. `uv sync` en daarna `uv run isk --help`: toont de opdrachten in het Nederlands.
2. `uv run isk config` zonder `config.toml`: toont de ontwikkelstandaarden en `secret_key = niet gezet`.
3. `config.example.toml` kopiëren naar `config.toml` en `uv run isk config` draaien: foutmelding dat `ISK_SECRET_KEY` ontbreekt. Na `$env:ISK_SECRET_KEY = "<≥ 32 tekens>"` slaagt het en wordt het geheim niet getoond.
