# Product Requirements Document — Infrastamkaart-applicatie (ISK)

| Kenmerk | Waarde |
|-|-|
| Document | PRD Infrastamkaart-applicatie |
| Versie | 1.32 |
| Datum | 2026-12-24 |
| Status | Concept; alle open vragen beantwoord |
| Bronnen | `docs/ISK_data_v2.md` (leidend datamodel), `docs/Prompt_PRD_Infrastamkaart.md` (beslissingen B-1 t/m B-11), `Template_Infrastamkaart_v0.51.xlsx` (alleen referentie, niet geraadpleegd) |

**Wijzigingen in versie 1.32** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Wat een loadbalancer bepaalt, ligt vast | LB_VIP_naam, Type_LB, Tier, Omgeving en Beheer van een loadbalancer zijn niet te wijzigen. LB_VIP, Server_poort en Server_pool wel. | FR-024, FR-027, FR-047, §6.3, AR-9, AR-10, DR-015 t/m DR-019, VR-012 en VR-023 aangepast. Derde uitzondering op Q-13, na de VM (FR-040) en de database (FR-048). De vaste velden blijven automatisch: een nieuwe Product_code of Tenant_AP werkt erin door (FR-008). Een loadbalancer kan niet meer in O of T staan, dus het tabblad Loadbalancers heeft altijd alleen A en P (besluit 1.30). |

**Wijzigingen in versie 1.31** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Alleen passende VM's bij een loadbalancer | De lijst Server_pool toont alleen VM's van het product met dezelfde Tier en Omgeving als de loadbalancer. | FR-056, AR-10, §6.3 (Server_pool) en DR-019 aangepast, net als bij Cluster_members (besluit 1.23). Een andere VM kiezen wordt geweigerd. |

**Wijzigingen in versie 1.30** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| VM's per Tier | Het tabblad VM's heeft binnen elke omgeving een tabel per Tier (FE, BE, DB, Reporting, Batch). Een Tier zonder VM's heeft geen tabel; de kolom Tier vervalt. | S-03 (§9.3) en 9.4.2 aangepast. |
| Loadbalancers per omgeving en Tier | Het tabblad Loadbalancers heeft sub-tabbladen voor Acceptatie en Productie, met daarin een tabel per Tier. O en T hebben geen sub-tabblad, want daar zijn geen loadbalancers. | S-03 (§9.3). De uitzondering voor een naar O of T overschreven loadbalancer is vervallen (besluit 1.32). |

**Wijzigingen in versie 1.29** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Bestaande VM is geen fout | Bestaat de VM bij "VM toevoegen" al, dan legt het formulier uit wat er kan in plaats van een foutmelding te tonen, ook na "Opslaan". Hoort de VM bij een ander product, dan is zij te koppelen. Hoort zij al bij dit product, dan staat dat er, met de andere producten en een vrij volgnummer. | US-03.02 en FR-042 aangevuld; geldt via FR-046 ook voor File Shares. Opslaan van een tweede VM met dezelfde naam blijft onmogelijk (FR-040). |

**Wijzigingen in versie 1.28** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Databases en clusters per omgeving | Het tabblad Databases & clusters krijgt dezelfde sub-tabbladen per omgeving O/T/A/P als het tabblad VM's, met het aantal databases erachter. Dit vervangt "Geen sub-tabbladen bij databases" uit versie 1.21. | S-03 (§9.3). Toevoegen en verwijderen blijven voor alle vier de omgevingen gelden (FR-048); de knoppen zeggen dat: "+ Database toevoegen (O, T, A en P)" en "Verwijderen (O, T, A en P)". Na een handeling komt de gebruiker terug in de omgeving waar hij vandaan kwam. |

**Wijzigingen in versie 1.27** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Suffix bij een tweede OLTP-database | Heeft het product al een OLTP-database met hetzelfde RDBMS zonder Database_suffix, dan is Database_suffix bij de volgende verplicht, ook bij een zelf ingevulde Database_naam. Een suffix die al in gebruik is, wordt om dezelfde reden geweigerd. Zonder deze regel zouden twee AG's en listeners dezelfde naam krijgen (DR-026, DR-027). | VR-009, FR-063, US-03.03, §6.3.7 en A-12 aangepast. Sluit aan op `ISK_data_v2.md` §3.6. |

**Wijzigingen in versie 1.26** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Wat een database bepaalt, ligt vast | Database_naam, Omgeving, Database_rol, Database_suffix en RDBMS van een opgeslagen database zijn niet te wijzigen. RDBMS_versie, RDBMS_licentie, Beheer en de servers wel, per omgeving. Klopt een vast gegeven niet, dan verwijdert de gebruiker de database en voegt haar opnieuw toe. Alleen een nieuwe Product_code werkt nog door in een automatische naam (FR-008). | FR-024, FR-027, FR-048, AR-10, DR-020 en DR-021 aangepast. Tweede uitzondering op Q-13, na de VM (FR-040). |
| Afwijkende databasenaam | Een database mag een naam hebben die van de conventie afwijkt. | Die naam is bij het toevoegen per omgeving in te vullen (FR-048, DR-020); waarschuwing VR-023 blijft. |
| Verwijderen in alle omgevingen | Een database verwijderen haalt haar weg uit O, T, A en P tegelijk, net als toevoegen. | FR-048. Nieuw veld `reeks` (§6.3.7), dat dezelfde database in de vier omgevingen bij elkaar houdt. |
| VM met een database erop | Een VM waar een database op staat, is niet te verwijderen of te ontkoppelen; het scherm zegt wat eerst moet gebeuren. Van een cluster moet minstens één server overblijven. | FR-042. Dit geldt niet voor "Product verwijderen"; dat overzicht noemt de databases van andere producten die hun server verliezen (FR-101). |

**Wijzigingen in versie 1.25** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| OLTP en Rapportage gescheiden | Het tabblad Databases & clusters heeft een tabel voor OLTP-databases en een tabel voor Rapportage-databases. | S-03 (§9.3). De kolom Database_rol vervalt; de kolom Cluster staat alleen bij OLTP, of als een Rapportage-database handmatig aan een cluster is gekoppeld. |

**Wijzigingen in versie 1.24** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Naam van een Rapportage-database | `{product_code}_REPORTING_{suffix}_{omgeving}`; zonder Database_suffix `{product_code}_REPORTING_{omgeving}`. | NC-05, DR-020, US-03.03, §8.3.1 en scenario D1 aangepast. Een variant van een conventie kan ook voor één Database_rol gelden. Een bestaande installatie krijgt NC-05 versie 2. Eenmalige uitzondering op FR-085: producten zonder Rapportage-database gaan mee naar versie 2, want hun namen veranderen daardoor niet; een product met een Rapportage-database houdt versie 1. |
| Duidelijke melding bij een ontbrekende databaseserver | De melding noemt welke server nodig is: een OLTP- of rapportage-databaseserver, met het OS en `DBS` of `DBE` in de Server_naam. | US-03.03 aangevuld. |

**Wijzigingen in versie 1.23** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Alleen geschikte databaseservers | Een VM waarop de database niet mag staan, wordt niet getoond. Een OLTP-database staat altijd op een VM met `DBS` in de Server_naam, een Rapportage-database altijd op een VM met `DBE`. | FR-048, FR-056, AR-10, DR-024, DR-029 en VR-011 aangepast. Dit geldt bij het toevoegen en wijzigen van een database en voor de Cluster_members. Ook omgeving en OS moeten passen. Een andere server kiezen wordt geweigerd; een opgeslagen server die later niet meer past, blijft staan met een waarschuwing. Cluster_members volgen uit `DBS` in de naam in plaats van uit Tier DB. |

**Wijzigingen in versie 1.22** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Rustiger databaseformulier | De tabel met wat er wordt aangemaakt, vervalt bij het toevoegen van een database. | Geen eis gewijzigd; het tabblad toont de databases na het opslaan. |
| Servers overal hetzelfde kiezen | Bij het toevoegen van een database staan de servers in elke omgeving in een kader met alle keuzes zichtbaar: keuzerondjes waar één server hoort, aankruisvakjes bij een cluster. | FR-048. De lijst toont de VM's van het product in die omgeving. Een server van een ander product of een andere omgeving kiest de gebruiker daarna via "Wijzigen" (VR-011). |

**Wijzigingen in versie 1.21** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Database altijd in alle omgevingen | Een productdatabase wordt altijd in O, T, A en P geïnstalleerd. De keuze "In alle vier de omgevingen aanmaken" vervalt. | US-03.03, FR-048, DR-021 en A-11 aangepast. |
| Geen sub-tabbladen bij databases | Het tabblad Databases & clusters toont alle databases en alle clusters van alle omgevingen bij elkaar. | S-03 (§9.3). Een bevinding bij een AG noemt ook de omgeving, want de AG heet in A en P hetzelfde. |
| Eerst de servers | Een database is pas toe te voegen als de databaseservers in elke omgeving bestaan. Het formulier heeft per omgeving een veld voor de servers waar de database op komt te staan. | US-03.03, FR-048, DR-024 en DR-029 aangepast. Op een Database_server (FR-049) is dat één server; bij een cluster zijn het de Cluster_members, standaard alle passende. Verdwijnt later een VM, dan blijft de database staan met niveau Onvolledig. |
| Indeling formulier | In het lichtgrijze kader onder elkaar: Database_rol, Database_suffix en Beheer. Daaronder RDBMS, RDBMS_versie en RDBMS_licentie. | §9.1. |

**Wijzigingen in versie 1.20** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Tenant en AD_domain verplicht | Tenant en AD_domain van een VM zijn niet optioneel. | FR-063 en §6.3.4 aangepast. Beide volgen meestal vanzelf uit het product (DR-004, DR-009). Lukt dat niet, bijv. bij `Tenant_AP` = "geen", dan vult de gebruiker ze in; leeg opslaan wordt geweigerd. Een al opgeslagen VM zonder waarde krijgt niveau Onvolledig. |

**Wijzigingen in versie 1.19** (besluit van de opdrachtgever, 2026-12-24):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Optionele velden herkenbaar | Bij elk invoerveld dat leeg mag blijven, staat "(optioneel)" achter de veldnaam, op alle formulieren. | FR-063 en §9.1 aangevuld. Het gaat om Tenant_OT, Kubernetes_cluster_OTA, Kubernetes_cluster_P, VLAN, Database_suffix, LB_VIP en AG_listener_VIP: de velden met N of — in de kolom "Verpl." van §6.3. |

**Wijzigingen in versie 1.18** (besluit van de opdrachtgever, 2026-12-23):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| AD_domain voluit | AD_domain toont de volledige domeinnaam, bijv. `mso.mhsrijk.nl`, in plaats van de korte code `MSO`. | DR-009, §6.3.4, US-03.01, 9.4.2 en scenario D2 aangepast; het veld is nu tekst(255). Een migratie zet opgeslagen automatische waarden om; handmatige waarden blijven staan (AR-3). |

**Wijzigingen in versie 1.17** (besluit van de opdrachtgever, 2026-12-23):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Volgnummer uit getypte naam | Wie bij het toevoegen van een VM meteen de Server_naam typt, krijgt ook het Volgnummer automatisch ingevuld, net als OS, Tier en Omgeving. | FR-041 en DR-005 aangepast. Zolang er een getypte naam staat, is Volgnummer alleen-lezen. |

**Wijzigingen in versie 1.16** (besluit van de opdrachtgever, 2026-12-23):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Rol is geen invoerveld | Rol en Tier zijn 1-op-1, dus de Tier kiezen is genoeg. Rol vervalt als invoerveld bij het toevoegen van een VM. | DR-005, DR-006, FR-041, FR-056, FR-063 en 9.4.2 aangepast. De rol in Server_naam volgt uit de Tier. Bevat een zelf getypte Server_naam een bekende rol, dan volgt de Tier daaruit. |
| Rustiger VM-formulier | Het kader "Tenant, domein en opslag", IP en de begeleidende teksten bij Volgnummer, Server_naam, AD_domain en OS_versie vervallen. | FR-022, FR-045, DR-005, A-04 en 9.4.2 aangepast. IP staat alleen nog in de tabel. Is een volgnummer bezet, dan noemt de melding het eerstvolgende vrije nummer. |
| Uitlijning formulier | Alle invoervelden zijn even groot en staan op één lijn. Het kader rond de velden voor Server_naam heeft een heel lichtgrijze achtergrond. | §9.1. Geldt voor elk formulier met een kader. |
| Productoverzicht | Kolom Tenant_AP vervalt; Tenant_OT en de Kubernetes-clusters staan er ook niet. | S-01 en 9.4.1. Deze velden staan op het tabblad Algemeen van het product. |

**Wijzigingen in versie 1.15** (besluit van de opdrachtgever, 2026-12-23):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Rol en Tier zijn 1-op-1 | FE hoort bij WEB, BE bij APP, DB bij DBS, Reporting bij DBE en Batch bij BAT. Wie de rol kiest, krijgt de Tier erbij, en omgekeerd. | DR-006, FR-041, FR-056 en RD-06 aangepast. Een Tier die niet bij de rol past, wordt bij het invoeren geweigerd (VR-005 wordt een Fout; dit vervangt de waarschuwing uit besluit 1.13). Een opgeslagen VM houdt haar Tier altijd, ook bij "Herberekenen" (US-02.05). |
| Verplicht veld | Heeft een verplicht veld bij het opslaan geen waarde, dan krijgt het een rode rand en lukt het opslaan pas als het is ingevuld. | FR-060, FR-063, AR-10, DR-002 en VR-016 aangepast. "Verplicht voor definitief" wordt "verplicht"; niveau Onvolledig blijft voor gegevens die eerder of op een andere manier zijn opgeslagen. |
| Rustige velden | Een veld toont alleen zijn waarde: niet of die automatisch of handmatig is, en geen tekst als het leeg is. | §9.1, FR-022, FR-024, FR-070, US-02.03 en 9.4.2 aangepast: de markeringen "A" en "H" vervallen op de schermen. Terugzetten staat op het wijzigformulier. De veldstatus blijft bestaan (FR-025). `IP` toont "—" (FR-045). |
| Tabellen | Ook tussen de kolommen staat een lijn. | §9.1. |

**Wijzigingen in versie 1.14** (besluit van de opdrachtgever, 2026-12-22):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Vormgeving | Alle schermen krijgen een minimale, lichte vormgeving in de stijl van de Svelte-website: wit, dunne lijnen, afgeronde hoeken en één oranje accentkleur. | §9.1 aangevuld. Alleen de opmaak wijzigt: geen nieuw framework, geen lettertype of bestand van internet (NFR-043), en contrast en focus blijven aan NFR-040 voldoen. |

**Wijzigingen in versie 1.13** (besluit van de opdrachtgever, 2026-12-22):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Wat een VM bepaalt, ligt vast | Server_naam, OS, rol, Tier en omgeving van een opgeslagen VM mogen nooit worden gewijzigd. De rest wel: Tenant, AD_domain, Tier_block_storage, OS_versie, Beheer en VLAN. | FR-040. Het wijzigscherm toont de vaste gegevens als tekst; ook Terugzetten kan daar niet (FR-024, FR-027). Een vast gegeven dat bij het opslaan nog leeg was, mag één keer worden ingevuld. Klopt een vast gegeven niet, dan verwijdert de gebruiker de VM en voegt hem opnieuw toe. |
| Rol bepaalt Tier | Bij elke rol hoort precies één Tier. | Een Tier die niet bij de rol past, geeft bij het toevoegen waarschuwing VR-005 (AR-10). Wijzigt een beheerder later RD-06, dan houdt een opgeslagen VM haar Tier; die verandert alleen via de bewuste actie "Herberekenen" (US-02.05). |
| Tenant blijft te wijzigen | De naam van een VM wordt bepaald door de kavel, niet door de tenant. | De regels uit besluit 1.12 blijven gelden: de tenant volgt de producten op de VM, tenzij hij handmatig is gekozen. VR-019 vergelijkt nu de tenant van de VM met die van de producten, zodat ook een afwijkende handmatige keuze een waarschuwing geeft. |

**Wijzigingen in versie 1.12** (besluit van de opdrachtgever, 2026-12-22):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Geen eigenaar | Geen enkel product is eigenaar van een VM of File Share; een product wordt er alleen op gehost. | Kolom `eigenaar_product_id` vervalt (migratie `0003`), net als de eigenaarsoverdracht. A-06, FR-103, FR-104, FR-123, DR-004, DR-009, VR-007, AR-2, S-08, S-12 en §6.3 aangepast. |
| Eén tenant per VM | Een VM staat in één tenant; producten die op dezelfde VM draaien, staan dus altijd in dezelfde tenant. | Tenant en AD_domain van een VM volgen uit alle producten samen. Verschillen die producten van tenant, dan klopt de invoer niet: waarschuwing VR-019 (opnieuw ingevoerd), en de VM houdt de tenant die zij had. Dit vervangt "zonder waarschuwing" uit Q-07; verschillende kavels binnen dezelfde tenant blijven toegestaan. |

**Wijzigingen in versie 1.11** (besluit van de opdrachtgever, 2026-12-22):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Bestaande VM koppelen vanuit "VM toevoegen" | Is een ingevoerde Server_naam al in gebruik bij een ander product, dan is dat alleen een fout als het om een andere VM gaat. Draait het product op dezelfde VM, dan moet het daaraan gekoppeld kunnen worden. | Het formulier meldt dat de VM bestaat, met omgeving en producten, en biedt een knop om haar meteen te koppelen. Een tweede VM met dezelfde naam blijft onmogelijk. US-03.02, FR-041, FR-042 en DR-005 aangepast; geldt via FR-046 ook voor File Shares. |

**Wijzigingen in versie 1.10** (besluit van de opdrachtgever, 2026-12-22):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Tenants automatisch zichtbaar | Zodra de kavel bekend is, tonen Tenant_AP en Tenant_OT de automatisch bepaalde tenant, bijv. "— automatisch: 10000083 VGA —". Een kavel met meer tenants heeft geen automatische Tenant_AP; dan staat er "— kies een tenant —". | FR-005, FR-006, DR-002 aangepast. Een automatische Tenant_AP volgt voortaan ook een kavelwissel; FR-009 geldt alleen nog voor een gekozen tenant. |
| Geen tenant | Een product kan alleen uit onderdelen op het Kubernetes-platform bestaan en dan geen tenant hebben. | Keuze "geen" bij Tenant_AP en Tenant_OT. Dit is een bewuste keuze: het veld telt als ingevuld (FR-063, VR-016). Is Tenant_AP "geen", dan is Tenant_OT dat automatisch ook (DR-003). |
| Geen regelcodes in beeld | Codes zoals DR-003 zeggen een gebruiker niets. | NFR-041 en §9.1: schermen en meldingen gebruiken gewone tekst. De code van een bevinding staat alleen nog in de tooltip van het niveau, voor beheer. DR-005: melding aangepast. |

**Wijzigingen in versie 1.9** (besluit van de opdrachtgever, 2026-12-22):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Verwijderen en ontkoppelen | De knop zegt wat er gebeurt: "Verwijderen" als alleen dit product de VM of File Share gebruikt, "Ontkoppelen" als een ander product hem ook gebruikt. | FR-042 aangevuld; geldt via FR-046 ook voor File Shares. |
| Knoppen om een formulier bij te werken | "Formulier bijwerken" en "Tenants van deze kavel tonen" zijn overbodig als het formulier zichzelf bijwerkt. Ze zijn alleen zichtbaar als JavaScript uitstaat. | FR-056 aangevuld. |

**Wijzigingen in versie 1.8** (besluit van de opdrachtgever, 2026-12-22):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Geen stap "Overnemen" | Zodra de benodigde invoer bekend is, wordt een waarde automatisch ingevuld; apart overnemen is overbodig. | FR-023 herschreven voor `Server_naam` en `Database_server` (deze laatste te bouwen in stap 1.5); US-02.02, FR-041, DR-005, DR-024, §9.4.2 en de term "Voorstel" aangepast. |
| Volgnummer handmatig | De gebruiker vult het volgnummer van een nieuwe VM zelf in. De applicatie controleert of het vrij is; een bezet nummer wordt geweigerd. | Nieuw veld Volgnummer op het toevoegformulier (FR-041); DR-005 vult het nummer niet meer in, maar toont het eerstvolgende vrije nummer als hulp. A-04 vervangen. |
| Naam van een bestaande VM | De naam wijzigt niet vanzelf mee met OS of Omgeving; de server kan al onder die naam draaien. | DR-005. Een niet passende combinatie geeft VR-004 of VR-006. |

**Wijzigingen in versie 1.7** (besluit van de opdrachtgever, 2026-12-22):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| VM-formulier: OS in plaats van platform | Platform en OS zijn dubbelop. De gebruiker kiest het OS; daaruit volgt `MS` of `LX` in de Server_naam. | Het veld Platform vervalt op het formulier; `platform` blijft een systeemveld. DR-005, FR-041, FR-056, US-02.02, RD-10, A-05 en §9.4.2 aangepast. |
| VM-formulier: één veld Omgeving | "Omgeving voor het voorstel" en "Omgeving" zijn dubbelop. Er is één veld Omgeving, standaard die van het tabblad. | OS en Omgeving bepalen het voorstel. Levert de Server_naam dezelfde waarde op, dan is het veld `automatisch`; alleen een afwijkende keuze is een overschrijving, met VR-004 of VR-006. DR-005, DR-007 en FR-041 aangepast. |
| VM-formulier: AD_domain | Het vrije tekstveld toont de automatische waarde in het veld zelf, zoals de keuzelijsten. | FR-024 aangevuld. |

**Wijzigingen in versie 1.6** (besluit van de opdrachtgever, 2026-12-22):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Keuzelijst OS_versie | Is het OS bekend, bijvoorbeeld Windows bij platform `MS`, dan zijn alleen versies van dat OS te kiezen. Dit is een uitzondering op "eerst wat past, daarna de rest" uit besluit 1.5. | FR-056, AR-10 en §6.3.4 (OS_versie) aangepast. Het gekozen platform bepaalt het OS ook als er nog geen Server_naam is. Een andere OS_versie kan door eerst het OS te overschrijven. VR-025 blijft voor een versie die door een latere wijziging, terugzetten of import niet (meer) bij het OS past. |
| Keuzelijsten RDBMS_versie en RDBMS_licentie | Hetzelfde geldt voor databases: is het RDBMS gekozen, dan zijn alleen versies en licenties van dat RDBMS te kiezen. | FR-056, AR-10 en de velden RDBMS_versie en RDBMS_licentie (§6.3) aangepast; te bouwen in stap 1.5. |

**Wijzigingen in versie 1.5** (besluit van de opdrachtgever, 2026-12-22):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| NC-01, platforms | Een VM heeft platform `MS` of `LX`. `LB`, `VA`, `NS` en `PD` zijn geen geldige platforms voor een VM; dit vervangt de platformlijst uit B-3. | NC-01 en RD-10 bevatten alleen `MS` en `LX`, ook in `ISK_data_v2.md`. De keuzelijst Platform toont alleen deze twee. Een zelf ingevoerde naam met een ander platform geeft waarschuwing VR-004, volgens AR-10. FR-041, DR-005, DR-008, VR-004, §15.1 en A-05 aangepast. |
| Geen restricties op handmatige invoer | Handmatig moet alles ingevuld kunnen worden; dat geldt voor alle invoer. Wijkt invoer af van een conventie, keuzelijstfilter of regel, dan volgt een **Waarschuwing** en nooit een weigering. Ook beheerservers (`B`), `OTA` en DEVO-machines zijn handmatig toe te voegen. Dit vervangt de uitzonderingen uit besluit 1.4 en de weigering uit Q-01, Q-10 en Q-14. | VR-001 (formaat), VR-002, VR-003, VR-011, VR-020 en FR-007 worden W; nieuw is VR-025 (OS_versie past niet bij OS). Keuzelijsten tonen eerst wat past en daarna de overige waarden. Een **Fout** blijft alleen voor invoer die technisch niet op te slaan is (AR-10). FR-005, FR-007, FR-009, FR-043, FR-056, FR-060, FR-086, §1.4, §3, US-03.01, DR-002, DR-007, DR-024, §15.1, A-02, A-37 en A-41 aangepast. |

**Wijzigingen in versie 1.4** (besluiten van de opdrachtgever, 2026-12-21):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Q-10 | Het veld `Beheer` van een VM wordt niet vooraf ingevuld; de invoerder kiest zelf. | Geen wijziging in gedrag; Q-10 gesloten (§6.3.4, §18.2). |
| Q-12 | Er komt geen veld bij of af in de lijst "verplicht voor definitief". | Geen wijziging in gedrag; Q-12 gesloten (FR-063, §18.2). |
| Validatie versoepeld | Wijkt handmatige invoer af van een conventie of regel, dan is dat een bewuste keuze en geen reden om opslaan te weigeren. Een **Fout** blijft alleen voor dubbele namen, ongeldige verwijzingen, keuzelijsten (Kavel, Tenant_AP), het formaat van Product_code (VR-001) en de weigering van `B`/`OTA`/DEVO-servernamen (VR-020). Al het andere is een **Waarschuwing**. | VR-008 en VR-022 worden W; VR-009 wordt W en de verplichting "suffix vanaf de tweede database" vervalt (een dubbele naam vangt VR-010 af); `Endpoint_FE` is ook bij RestAPI/SoapService en backend-contexten invoerbaar, met nieuwe waarschuwing VR-024. AR-10, FR-053, FR-054, DR-011, US-03.03, US-03.05, A-12, A-37, A-40 aangepast; principe vastgelegd in §7.3. |
| VR-010 | Gesplitst: VR-010 is alleen nog "Database_naam is uniek" (F); de conventie-afwijking van overschreven namen is nu VR-023 (W). | Alle verwijzingen naar VR-010, VR-010a en VR-010b aangepast. |
| VR-003 | Niveau F bij invoer, O na een kavelwissel; Tenant_AP is ook bij overschrijven alleen te kiezen uit de tenants van de kavel. | FR-009 en AR-10 in lijn gebracht met VR-003. |
| FR-094 | Verplaatst van §8.2 naar §5.6. | Inhoud ongewijzigd. |
| Audit-acties | Alleen `aanmaken`, `wijzigen` en `verwijderen`, plus een kolom `automatisch` (ja/nee) voor wijzigingen die de applicatie zelf afleidt. `omzetten` (dummyproducten) vervalt. | FR-105, FR-134, FR-135, FR-136, AR-1 en tabel `audit_log` (§6.5) aangepast. |

**Wijzigingen in versie 1.3** (antwoorden van de opdrachtgever, 2026-12-21):

| Vraag | Antwoord | Gevolg in dit PRD |
|-|-|-|
| Q-03 | Koppeling per share. | Geen wijziging (A-07). |
| Q-04 | `Kubernetes_manifests` is een URL per omgeving naar de versioned source code repository (en het pad) met de Kubernetes-YAML-bestanden, Helm-charts of Kustomize-bestanden. | Het veld "Kubernetes_manifests (type)" en de keuzelijst `manifest_type` zijn vervallen; er blijft één URL-veld per Kubernetes-record (§6.3.10, A-09, §15.5). |
| Q-05 | Nee; het Kubernetes-cluster heeft een Ingress- of Gateway-resource. | Geen loadbalancers voor Kubernetes (DR-015, herkomst aangevuld). |
| Q-06 | Geen naamconventie voor MySQL InnoDB Clusters. | Geen wijziging (A-39). |
| Q-07 | Een VM kan gedeeld worden door producten van verschillende kavels, maar zit altijd in één tenant. | Tenant en AD_domain komen van het eigenaar-product, zonder waarschuwing; VR-019 vervalt. DR-004, FR-123, A-06 aangepast. |
| Q-10 | Beheerservers komen in een ISK niet voor. | Bevestigt de weigering van omgevingsletter `B` (VR-020). De eigenlijke vraag over het veld `Beheer` (Managed/Unmanaged) is verduidelijkt en staat nog open. |
| Q-11 | Direct doorwerken; gepubliceerde versies blijven ongewijzigd. | Geen wijziging (A-14, DR-032). |
| Q-12 | Vraag niet duidelijk. | Vraag in §18.2 opnieuw en concreter geformuleerd; staat nog open. |
| Q-14 | DEVO-machines horen niet in een ISK. | DEVO is geen uitzondering meer maar een geweigerd naampatroon: `MS-DEVO-…` geeft een fout (VR-020, NC-01, FR-086, DR-006, DR-007, A-41, §15.1). |
| Q-15 | Nee; Namespace volgt alleen NC-09. | Geen wijziging (DR-033). |

**Wijzigingen in versie 1.2** (besluit van de opdrachtgever, 2026-12-21):

| Onderwerp | Besluit | Gevolg in dit PRD |
|-|-|-|
| Dummyproducten | De dummyproducten vervallen. Voor testen maakt de gebruiker een gewone test-ISK; die moet met de bijbehorende gegevens handmatig verwijderd kunnen worden. | Het dummykenmerk, de DUMMY-markering, het watermerk, "Voorbeeld-dummydata laden", "Alle dummydata verwijderen" en "omzetten" zijn geschrapt. Epic E7 is nu "Product verwijderen": elk product (en dus elke test-ISK) kan met al zijn gegevens worden verwijderd; VM's en File Shares die een ander product nog gebruikt, blijven staan (FR-100 t/m FR-105). Q-08 is hiermee beantwoord. De vier voorbeeldproducten zijn alleen nog testgegevens voor de geautomatiseerde tests (§15.5), niet laadbaar in de applicatie. |

**Wijzigingen in versie 1.1** (antwoorden van de opdrachtgever, 2026-12-21):

| Vraag | Antwoord | Gevolg in dit PRD |
|-|-|-|
| Q-01 | Volg `ISK_data_v2.md`. | Een VM hoort bij precies één omgeving (kolom `vm.omgeving`, geen koppeltabel meer); omgevingsdeel `OTA` wordt geweigerd (VR-020). FR-043, §6.3.4, §15.1, §16.1 aangepast. |
| Q-02 | Volg `ISK_data_v2.md`. | OS wordt automatisch afgeleid uit PLATFORM (DR-008); de controle VR-006 geldt alleen na overschrijven. |
| Q-09 | Of IIS met Windows Authentication op de doelserver beschikbaar is, is voor de ISK niet relevant. | Geen open vraag meer. IIS met Windows Authentication blijft het ontwerp (ADR-005) en is een randvoorwaarde voor de installatie (§14.7), geen onderdeel van de ISK-functionaliteit. De verificatiestap in fase 4 is vervallen. |
| Q-13 | Alles moet handmatig overschrijfbaar zijn. | Ook de voormalige "structurele sleutelvelden" zijn overschrijfbaar. Afgeleide objecten krijgen een interne afleidingssleutel (A-37, AR-9); overschrijvingen die regels schenden geven een waarschuwing in plaats van een fout (AR-10). CHECK-constraints op overschrijfbare velden zijn vervallen. |

## Leeswijzer en herkomstmarkering

Dit PRD is de bouwopdracht voor de applicatie. Elke eis heeft een uniek ID:

| Prefix | Betekenis |
|-|-|
| `US-xx.yy` | User story (epic xx, story yy) |
| `FR-xxx` | Functionele requirement |
| `NFR-xxx` | Niet-functionele requirement |
| `DR-xxx` | Afleidingsregel (derivation rule) |
| `VR-xxx` | Validatieregel |
| `KT-xx` | Naamgevende koppeltabel (geversioneerd, zie §8.2) |
| `A-xx` | Aanname of voorstel van de opsteller |
| `Q-xx` | Open vraag |
| `RD-xx`, `NC-xx` | Referentiedata en naamgevingsconventies uit `ISK_data_v2.md` §4 en §5 |
| `B-x` | Vastgestelde beslissing uit de prompt |

**Herkomst.** Bij elke eis staat waar die vandaan komt:

- **v2 §x** — staat in `ISK_data_v2.md`.
- **B-x** — beslist door de opdrachtgever (prompt, hoofdstuk "Vastgestelde beslissingen").
- **P** — staat elders in de prompt (context, epics, randvoorwaarden).
- **A-xx** — aanname of voorstel van de opsteller; moet door de opdrachtgever worden bevestigd of kan zonder bezwaar zo worden gebouwd.

Bij tegenstrijdigheid tussen prompt en `ISK_data_v2.md` volgt dit PRD `ISK_data_v2.md` en staat het verschil in §18.2 als open vraag.

**Terminologie in requirements.** "MOET" is verplicht, "MAG" is toegestaan, "MAG NIET" is verboden. Veldnamen staan zoals in `ISK_data_v2.md` (bijv. `Product_code`); in de code heten ze gelijk, in kleine letters (`product_code`).

---

## 1. Samenvatting en doel

### 1.1 Probleem

De technische informatie over een product (servers, databases, clusters, loadbalancers, Kubernetes, endpoints, tenants) staat nu verspreid over het PSA, Sparx EA en een Excel-sjabloon (`Template_Infrastamkaart_v0.51.xlsx`). Het Excel-sjabloon wordt per product handmatig ingevuld. Namen die volgens vaste conventies zijn af te leiden, worden met de hand overgetypt; daardoor sluipen fouten in (de template zelf bevat bekende fouten, zie B-5 en B-4). Er is geen centrale plek, geen versiegeschiedenis per veld en geen controle op volledigheid.

### 1.2 Doel

Een interne webapplicatie die per product precies één Infrastamkaart (ISK) bijhoudt, die:

1. alle gegevens uit `ISK_data_v2.md` §3 vastlegt, met onderscheid tussen Desired en Live (State);
2. elk veld dat volgens een conventie of regel afleidbaar is **zelf invult**, en voor gedeeltelijk afleidbare velden een **voorstel** doet;
3. handmatig overschrijven van elke afgeleide waarde toestaat, bijhoudt en terug laat draaien;
4. conventies en referentiedata beheerbaar maakt via de UI, met versies, zodat bestaande ISK's niet ongemerkt veranderen;
5. een ISK als onveranderlijke, geversioneerde PDF publiceert;
6. een product (bijvoorbeeld een test-ISK) met al zijn gegevens handmatig laat verwijderen, zonder gegevens te raken die een ander product nog gebruikt.

### 1.3 Scope v1 (deze PRD)

- Alle entiteiten uit `ISK_data_v2.md` §3: Product, VM, NAS (File Share), Loadbalancer, Database, Always-On Availability Group, MySQL InnoDB Cluster, Kubernetes, Portaal/API.
- Alle referentiedata RD-01 t/m RD-09 en conventies NC-01 t/m NC-09 als beheerbare, geseede gegevens.
- Afleidingsregels, voorstellen, validatie, volledigheidscontrole, overschrijven en terugzetten.
- ISK-weergave in de browser, versiebeheer met snapshots, PDF-export, versievergelijking.
- Beheerschermen voor conventies (met versies, voorbeeld en historie) en referentiedata.
- Zoeken, filteren, gedeelde resources, audit trail, rollen en authenticatie.
- JSON-export en -import van productgegevens en referentiedata.
- Product verwijderen, inclusief ISK, versies en alle eigen gegevens; gedeelde VM's en File Shares blijven staan als een ander product ze gebruikt.
- Uitbreidingspunten (interfaces) voor PSA/Sparx EA-import en live-bronnen (Zabbix, KPN), zonder implementatie.
- Installatie en hosting op Windows Server 2022.

### 1.4 Buiten scope (v1)

| Onderwerp | Toelichting | Herkomst |
|-|-|-|
| Procesondersteuning | Geen workflow, goedkeuringsrondes, tickets of taken. De ISK bundelt informatie. | P (Context) |
| Geautomatiseerde PSA/Sparx EA-import | Alleen het ontwerp van de importlaag (interface + JSON-importer van het eigen formaat). | P, v2 §1.7 |
| Live-koppelingen | Geen koppeling met Zabbix (`IP`, on hold), KPN (`LB_VIP`) of vSphere. Wel een uitbreidingspunt. | P, B-10 |
| `DFW_tag` | Veld bestaat in het datamodel, verborgen/gemarkeerd als "toekomstig"; geen afleiding. | B-11 |
| Extra velden uit de Excel-template die niet in `ISK_data_v2.md` staan | VLAN-namen, IP-reeksen, diskindeling, IIS/.NET-versie, agents, certificaten, service accounts, healthcheck, sticky sessions. (Het veld `VLAN` uit v2 §3.3 is wél in scope.) | P |
| vSphere-clusters (CL01, CL05, CL07, CL09, CL11) | Niet in het datamodel; het model moet uitbreidbaar zijn. | B-10 |
| Servers met omgevingsletter `B` (Beheerdomein) | Vallen buiten de ISK. Handmatig toevoegen kan en geeft een waarschuwing (VR-020). | B-3, v2 §3.3 |
| Meertaligheid | Alleen Nederlands. | P, A-34 |
| Dummyproducten | Geen dummykenmerk, watermerk of voorbeelddata in de applicatie; testen gebeurt met een gewone test-ISK die daarna wordt verwijderd (E7). | Besluit 1.2 |
| Archiveren van producten | Geen status "uit dienst"; een product wordt verwijderd of blijft bestaan. | Besluit 1.2, A-25 |

---

## 2. Stakeholders en gebruikersrollen

### 2.1 Stakeholders

| Stakeholder | Belang |
|-|-|
| Opdrachtgever (architectuur / infrastructuur) | Eigenaar van de ISK-inhoud en van de conventies; besluit over open vragen. |
| Product- en solution-architecten | Leveren gegevens uit het PSA; vullen de ISK. |
| Infrastructuurbeheer (Windows/Linux, DBA, netwerk/loadbalancing) | Raadplegen de ISK; vullen Live-gegevens (`LB_VIP`, `AG_listener_VIP`). |
| Ontwikkelteams en CBT | Raadplegen endpoints, namespaces, Kubernetes-manifests. |
| Koppelvlakbeheer | Raadplegen en vullen `Endpoint_extern_koppelvlak`, `Poort_extern_koppelvlak`, authenticatie. |
| KPN (externe hostingpartij) | Ontvangt de ISK als PDF; geen toegang tot de applicatie. |
| Applicatiebeheer van de ISK-applicatie | Installeert, maakt back-ups, beheert gebruikers. |

### 2.2 Rollen

Rollen worden in de applicatie zelf toegekend (A-18). Rollen zijn cumulatief: een hogere rol heeft alle rechten van de lagere.

| Rol | Rechten |
|-|-|
| **Lezer** | Producten, ISK-weergave, versies, PDF's, gedeelde resources, conventies, referentiedata en audit trail raadplegen. |
| **Invoerder** | Alles van Lezer, plus: producten (ook test-ISK's) aanmaken en wijzigen, afgeleide waarden overschrijven en terugzetten, versies publiceren (concept en definitief), productgegevens exporteren en importeren. |
| **Beheerder** | Alles van Invoerder, plus: **producten verwijderen** (E7, A-19), conventies en referentiedata wijzigen, gebruikers en rollen beheren, referentiedata importeren. |

Een geauthenticeerde gebruiker die nog niet bekend is, wordt automatisch aangemaakt met de rol **Lezer** (A-17).

### 2.3 Persona's

| Persona | Rol | Doel | Frustratie nu |
|-|-|-|-|
| **Sanne, solution-architect** | Invoerder | Binnen een uur de ISK van een nieuw product vullen vanuit het PSA, zonder namen zelf te verzinnen. | Overtypen van tientallen endpoints en databasenamen; fouten in de template. |
| **Erik, Windows-/DBA-beheerder** | Invoerder | AG-listener-VIP's invullen en snel zien welke servers in een AG zitten. | Moet zoeken in meerdere Excel-bestanden; weet niet welke versie actueel is. |
| **Fatima, ontwikkelaar** | Lezer | Het juiste `Endpoint_BE` en de `Namespace` voor Acceptatie opzoeken. | Onduidelijk of een waarde gewenst (Desired) of werkelijk (Live) is. |
| **Joost, infrastructuurarchitect** | Beheerder | Een conventie wijzigen (bijv. nieuw domein) zonder bestaande ISK's te breken. | Conventies staan in formules verspreid door de template. |
| **Tester van de opdrachtgever** | Beheerder | De applicatie uitproberen met een zelfgemaakte test-ISK en die daarna met alle gegevens weer verwijderen. | Testdata blijft achter tussen echte gegevens. |

---

## 3. Begrippenlijst

| Begrip | Betekenis |
|-|-|
| **ISK (Infrastamkaart)** | Bundeling van alle technische informatie over één product. Precies één per product. |
| **Werkversie** | De actuele, bewerkbare inhoud van de ISK. Er is altijd precies één werkversie. |
| **ISK-versie** | Een gepubliceerde, onveranderlijke snapshot van de werkversie, met versienummer, status, datum, auteur en wijzigingsomschrijving, plus de bijbehorende PDF. |
| **Concept / Definitief** | Status van een ISK-versie. Definitief vereist een volledigheidscontrole zonder blokkerende bevindingen. |
| **Product** | Een applicatie/dienst waarvoor een ISK bestaat. Hoort bij precies één kavel. |
| **Product_code** | Korte, unieke code van een product in kleine letters (bijv. `ada`); basis van bijna alle namen. |
| **PSA** | Project Start Architecture: architectuurdocument waaruit veel ISK-gegevens komen. |
| **Sparx EA** | Sparx Enterprise Architect: modelleertool waarin architectuurmodellen staan; indirecte bron van PSA-gegevens. |
| **LCM** | Lifecycle management-traject waarin de servernaamconventie (vanaf Server 2022) is vastgesteld. |
| **Kavel** | Logische indeling (segment) van het hostingplatform, bijv. Algemeen, SBVZ, ZorgTSP (UZI). Bepaalt o.a. domeinen, kavel-letter en toegestane tenants (RD-01). |
| **Productkavel** | Kavel waaraan een product kan worden toegewezen. O&T is géén productkavel. |
| **Tenant** | Afgescheiden omgeving bij KPN met een tenant-ID (bijv. 10000083 VGA). Soort: Landingzone, Greenfield of O&T (RD-02). |
| **Landingzone-tenant** | Tenant waarin alleen Acceptatie en Productie van een product draaien; Ontwikkel en Test staan in de O&T-tenant (10000067). |
| **Greenfield-tenant** | Tenant waarin alle vier de omgevingen van een product draaien; heeft een eigen Edge-loadbalancer. |
| **O&T-tenant / kavel O&T** | Tenant 10000067 en kavel O&T: plaats voor Ontwikkel en Test van Landingzone-producten. Wordt nooit gekozen, altijd afgeleid. |
| **Omgeving (OTAP)** | Ontwikkel (O), Test (T), Acceptatie (A), Productie (P). |
| **OTA** | Ontwikkel, Test en Acceptatie samen; bijv. Kubernetes-cluster MCP OTA. (Servers met omgevingsdeel `OTA` zijn niet toegestaan; een VM hoort bij precies één omgeving, Q-01.) |
| **OTAP-spiegeling** | O, T en A zijn een afspiegeling van P; O en T zijn altijd enkelvoudig (geen LB, geen databasecluster). |
| **Tier** | Functionele laag van een server: FE (frontend), BE (backend), DB (database), Reporting, Batch. Afgeleid uit de alias (RD-06). |
| **Alias** | Drieletterige rolcode in de servernaam (bijv. `WEB`, `APP`, `DBS`, `DBE`, `BAT`). |
| **Desired / Live (State)** | Desired (D) = gewenste toestand, Live (L) = operationele toestand zoals gemeten/opgegeven. Leeg = onbekend (B-1). |
| **Bron** | Herkomst van een gegeven: PSA, DBA, KPN, Zabbix, CBT, Koppelvlak, Product. Leeg = onbekend. |
| **Afgeleide waarde** | Waarde die de applicatie zelf berekent via een afleidingsregel (DR). |
| **Voorstel** | Afgeleide waarde die bij het toevoegen automatisch wordt ingevuld en die de gebruiker kan aanpassen; na het opslaan wijzigt zij niet meer vanzelf. |
| **Overschrijving** | Handmatige waarde op een veld dat normaal wordt afgeleid. Wordt nooit meer automatisch aangepast; kan worden teruggedraaid. |
| **Naamgevingsconventie (NC)** | Sjabloon met placeholders waarmee een naam wordt gegenereerd (bijv. `{product_code}-web-{context}.{domein}`). Geversioneerd. |
| **Naamgevende koppeltabel (KT)** | Koppeltabel die namen bepaalt (kavel→letter, kavel→domeingroep, domeingroep+omgeving→domein, context→endpoint-segment). Geversioneerd zoals conventies. |
| **Regelset van een product** | De vastgelegde versies van alle NC's en KT's waarmee een product werkt; vastgelegd bij het aanmaken. |
| **VM** | Virtuele machine (server). Kan door meerdere producten worden gedeeld. |
| **File Share (NAS)** | Netwerkshare die een product mount. Kan worden gedeeld. |
| **VIP** | Virtueel IP-adres van een loadbalancer of AG-listener. |
| **Server_pool** | De servers achter een loadbalancer-VIP. |
| **F5 / Edge** | Typen loadbalancer: F5 voor Landingzone, Edge van de tenant voor Greenfield. |
| **AG (Always-On Availability Group)** | MSSQL-clustervorm voor één database (Standard-licentie) in A en P. |
| **AG-listener** | Netwerknaam + VIP waarlangs een AG wordt benaderd (`..._AGLA`/`..._AGLP`). |
| **InnoDB Cluster** | MySQL-clustervorm voor alle MySQL OLTP-databases van een product in A of P. |
| **Cluster_members** | De databaseservers die samen een AG of InnoDB Cluster vormen. |
| **OLTP / Rapportage** | `Database_rol`: transactionele database resp. rapportagedatabase. |
| **MCP** | Het Kubernetes-platform; clusters MCP OTA (O, T, A) en MCP Prod (P). |
| **Namespace** | Kubernetes-namespace van een product per omgeving (`NS-ADA-P`). |
| **Context** | Functioneel domein van een portaal/API (Klant, Beheer, Systeem Zoek, …) volgens de domeingerichte applicatie-referentiearchitectuur (RD-05). |
| **Backend-context** | Context die alleen door een backend wordt geïmplementeerd: Systeem Zoek, Levering, Verwerking. |
| **Endpoint_FE / Endpoint_BE** | Interne DNS-naam van de frontend resp. backend van een portaal/API, per omgeving. |
| **Endpoint_extern_koppelvlak** | Externe URL/hostnaam waarlangs het koppelvlak bereikbaar is. |
| **DEVO** | Ontwikkelwerkplek-machines (`MS-DEVO-001`, `MS-DEVO-U01`). Horen niet in een ISK; handmatig toevoegen kan en geeft een waarschuwing (VR-020). |
| **DFW** | Distributed Firewall (NSX); tags zijn toekomstig. |
| **Test-ISK** | Een gewoon product dat een gebruiker aanmaakt om de applicatie te testen. Heeft geen apart kenmerk; wordt na gebruik met "Product verwijderen" (E7) weggehaald. |
| **Placeholder** | Tijdelijke standaardwaarde die "nog niet bekend" betekent (bijv. `https://mcp-ota.placeholder.invalid:6443`). |

---

## 4. User stories per epic

Epics:

| Epic | Naam |
|-|-|
| E1 | Product en ISK vastleggen |
| E2 | Automatisch afleiden, voorstellen en overschrijven |
| E3 | Infrastructuurobjecten (VM, File Share, Loadbalancer, Database, clusters, Kubernetes, Portaal/API) |
| E4 | Validatie en volledigheid |
| E5 | ISK-weergave, versiebeheer en PDF |
| E6 | Beheer van naamgevingsconventies en referentiedata |
| E7 | Product verwijderen (o.a. test-ISK's) |
| E8 | Zoeken, filteren en gedeelde resources |
| E9 | Gebruikers, rollen en audit trail |
| E10 | Import, export en uitbreidingspunten |

### E1 — Product en ISK vastleggen

**US-01.01 Product aanmaken.** Als invoerder wil ik een product aanmaken, zodat de ISK van dat product ontstaat.
- *Gegeven* ik ben invoerder en kavel "Algemeen" bestaat, *wanneer* ik een product aanmaak met Productnaam "Actieve Donor Administratie", Product_code `ADA` en kavel Algemeen, *dan* wordt het product opgeslagen met Product_code `ada`, bestaat er direct een ISK met een lege werkversie en zonder gepubliceerde versies, en is de actuele regelset (alle actieve NC- en KT-versies) aan het product vastgelegd.
- *Gegeven* product `ada` bestaat, *wanneer* ik een tweede product met code `Ada` aanmaak, *dan* krijg ik de fout "Product_code `ada` is al in gebruik" en wordt niets opgeslagen.
- *Gegeven* het aanmaakscherm, *wanneer* ik de kavellijst open, *dan* staat O&T er niet in.

**US-01.02 Tenant kiezen.** Als invoerder wil ik alleen tenants kunnen kiezen die bij de kavel horen, en wil ik dat de tenant voor O en T vanzelf wordt bepaald.
- *Gegeven* een product in kavel Actieve Donorregister, *wanneer* ik `Tenant_AP` kies, *dan* bevat de lijst precies 10000083 VGA en 10000087 VWS.
- *Gegeven* een product in kavel Algemeen, *wanneer* ik `Tenant_AP` = 10000083 VGA kies, *dan* is `Tenant_OT` automatisch 10000067 O/T.
- *Gegeven* een product in kavel OLAV, *wanneer* de kavel is gekozen, *dan* is `Tenant_AP` automatisch voorgeselecteerd op 10000141 OLAV (enige tenant, DR-002) en is `Tenant_OT` ook 10000141.

**US-01.03 Kubernetes-clusters kiezen.** Als invoerder wil ik per product optioneel `Kubernetes_cluster_OTA` en `Kubernetes_cluster_P` kiezen.
- *Gegeven* een product zonder Kubernetes, *wanneer* ik `Kubernetes_cluster_OTA` = MCP OTA en `Kubernetes_cluster_P` = MCP Prod kies, *dan* ontstaan vier Kubernetes-records (O, T, A, P) met `Namespace` `NS-ADA-O` … `NS-ADA-P` en de API-URL van het cluster.

**US-01.04 Productgegevens wijzigen.** Als invoerder wil ik `Product_code` of kavel achteraf kunnen wijzigen, met inzicht in de gevolgen.
- *Gegeven* product `ada` met afgeleide endpoints, *wanneer* ik Product_code wijzig in `adr`, *dan* toont de applicatie vóór opslaan een overzicht van alle afgeleide waarden die wijzigen en alle overschreven waarden die niet wijzigen, en na bevestiging zijn alle niet-overschreven afgeleide waarden herberekend.
- *Gegeven* twee invoerders openen hetzelfde product, *wanneer* de tweede opslaat nadat de eerste heeft opgeslagen, *dan* krijgt de tweede de melding "Dit product is intussen gewijzigd door {gebruiker}; laad opnieuw" en wordt niets overschreven (NFR-021).

### E2 — Automatisch afleiden, voorstellen en overschrijven

**US-02.01 Automatisch invullen.** Als invoerder wil ik dat afleidbare velden vanzelf worden ingevuld zodra de benodigde invoer bekend is.
- *Gegeven* product `ada` in kavel Algemeen met een Portaal "Klant" (Type Portaal, context Klant), *wanneer* ik het portaal opsla, *dan* zijn zonder verdere handeling ingevuld: `Endpoint_FE` O = `ada-web-klant-dev.mso.mhsrijk.nl`, A = `ada-web-klant.msa.mhscibg.nl`; `Endpoint_BE` P = `ada-app-klant.msp.mhscibg.nl`; `Endpoint_extern_koppelvlak` T = `test.klant.ada.cibg.nl`, P = `klant.ada.cibg.nl`.

**US-02.02 Servernaam samenstellen.** Als invoerder wil ik dat de servernaam van een nieuwe VM automatisch wordt ingevuld uit mijn keuzes en het volgnummer.
- *Gegeven* product `ada` in kavel Algemeen zonder VM's, *wanneer* ik in omgeving P een VM toevoeg met OS Windows, rol APP en volgnummer 01, *dan* is de Server_naam zonder verdere handeling `MS-APPP-A01`.
- *Gegeven* `MS-APPP-A01` bestaat al, *wanneer* ik nog een APP-server in P toevoeg met volgnummer 01, *dan* wordt er geen tweede VM opgeslagen; het formulier legt uit bij welke producten `MS-APPP-A01` hoort en dat 02 het eerstvolgende vrije nummer is (US-03.02).

**US-02.03 Overschrijven.** Als invoerder wil ik elke afgeleide waarde handmatig kunnen overschrijven.
- *Gegeven* `Endpoint_BE` P = `ada-app-klant.msp.mhscibg.nl` (automatisch), *wanneer* ik hem overschrijf met `ada-klant-api.msp.mhscibg.nl`, *dan* is de veldstatus "handmatig overschreven", en biedt het wijzigformulier "Terugzetten" aan; het bevestigingsscherm daarvan toont de afgeleide waarde.
- *Gegeven* die overschrijving, *wanneer* Product_code wijzigt in `adr`, *dan* blijft de handmatige waarde staan en verschijnt de melding "De afgeleide waarde zou nu `adr-app-klant.msp.mhscibg.nl` zijn".

**US-02.04 Overschrijving terugdraaien.** Als invoerder wil ik een overschreven waarde terugzetten naar de afgeleide waarde.
- *Gegeven* een overschreven `Endpoint_BE`, *wanneer* ik "Terugzetten naar afgeleide waarde" kies en bevestig, *dan* krijgt het veld de actuele afgeleide waarde, status "automatisch", en wordt het voortaan weer automatisch bijgewerkt.

**US-02.05 Herberekenen.** Als invoerder wil ik expliciet laten herberekenen nadat referentiedata is gewijzigd.
- *Gegeven* een beheerder heeft de standaardwaarde van `Tier_block_storage` van Tier1 naar Tier2 gezet, *wanneer* ik bij product `ada` "Afgeleide waarden herberekenen" kies, *dan* toont de applicatie eerst welke waarden wijzigen, en na bevestiging zijn alleen niet-overschreven waarden bijgewerkt.

### E3 — Infrastructuurobjecten

**US-03.01 VM toevoegen.** Als invoerder wil ik een VM aan een product toevoegen.
- *Gegeven* product `ada` (kavel Algemeen, `Tenant_AP` VGA), *wanneer* ik VM `MS-WEBA-A01` toevoeg, *dan* zijn automatisch ingevuld: Tier FE, Omgeving A, Tenant 10000083 VGA, OS Windows, AD_domain `msa.mhscibg.nl`, Tier_block_storage Tier1.
- *Gegeven* datzelfde product, *wanneer* ik `MS-WEBT-A01` toevoeg, *dan* is Tenant 10000067 O/T en AD_domain `mst.mhsrijk.nl`.
- *Wanneer* ik `MS-APPB-A01` invoer, *dan* wordt de VM opgeslagen in de gekozen omgeving, met de waarschuwing "Servers in het beheerdomein (omgevingsletter B) vallen buiten de ISK."

**US-03.02 Bestaande VM delen.** Als invoerder wil ik een VM van een ander product aan mijn product koppelen.
- *Gegeven* VM `MS-DBSP-A01` hoort bij product `ada`, *wanneer* ik hem via "Bestaande VM koppelen" aan product `dmo` koppel, *dan* toont de VM-detailpagina beide producten en is de VM niet gedupliceerd.
- *Gegeven* VM `MS-WEBO-A01` hoort bij product `abc`, *wanneer* ik bij product `cef` een VM toevoeg waarvan de naam op `MS-WEBO-A01` uitkomt, *dan* meldt het formulier dat deze VM al bestaat en kan ik haar met één knop aan `cef` koppelen, of een ander volgnummer kiezen.
- *Gegeven* VM `MS-WEBO-A01` is al aan `abc` en `cef` gekoppeld, *wanneer* ik bij `abc` een VM toevoeg waarvan de naam op `MS-WEBO-A01` uitkomt, *dan* meldt het formulier dat deze VM al bij `abc` hoort en ook door `cef` wordt gebruikt, en welk volgnummer vrij is.

**US-03.03 Database toevoegen in alle omgevingen.** Als invoerder wil ik een database in één handeling in O, T, A en P aanmaken.
- *Gegeven* product `ada` zonder databases, maar met databaseservers in elke omgeving, *wanneer* ik een MSSQL OLTP-database toevoeg, *dan* ontstaan `ADA_DEV`, `ADA_TST`, `ADA_ACC`, `ADA_PRD` met RDBMS_licentie Standard, en ontstaan in A en P de AG's `ADA_AG` met listeners `ADA_AGLA` resp. `ADA_AGLP` (poort 1433).
- *Gegeven* `ADA_PRD` bestaat, *wanneer* ik een tweede database in P toevoeg zonder `Database_suffix`, *dan* krijg ik de fout "Er is al een OLTP-database zonder Database_suffix. Vul een Database_suffix in." (VR-009), ook als ik zelf een andere naam invul; met suffix `REPORT` wordt het `ADA_REPORT_PRD` en kan ik opslaan.
- *Gegeven* `ADA_PRD` bestaat en er zijn `DBE`-servers in elke omgeving, *wanneer* ik een Rapportage-database zonder suffix toevoeg, *dan* ontstaan `ADA_REPORTING_DEV`, `_TST`, `_ACC` en `_PRD`.
- *Gegeven* er is nog geen `DBE`-server in Test, *wanneer* ik een Rapportage-database wil toevoegen, *dan* meldt het formulier dat er in Test nog geen rapportage-databaseserver is en welke VM ik eerst moet toevoegen.

**US-03.04 Loadbalancers.** Als invoerder wil ik dat loadbalancer-VIP's vanzelf ontstaan.
- *Gegeven* product `ada` met VM's `MS-WEBP-A01` en `MS-WEBP-A02`, *wanneer* de tweede VM is opgeslagen, *dan* bestaat loadbalancer `ada-productie-fe` met Server_pool [`MS-WEBP-A01`, `MS-WEBP-A02`], Type_LB F5, Beheer Managed, Server_poort 443.
- *Gegeven* product `ada` met VM `MS-WEBT-A01`, *dan* bestaat er geen loadbalancer voor Test.

**US-03.05 Portaal/API met backend-context.** Als invoerder wil ik gewaarschuwd worden als ik een portaal maak in een backend-context, maar ik wil er bewust van kunnen afwijken.
- *Gegeven* context Systeem Zoek, *wanneer* ik Type Portaal kies en opsla, *dan* wordt het portaal opgeslagen en verschijnt waarschuwing VR-008 bij het veld en in het tabblad "Volledigheid".
- *Gegeven* een RestAPI met context Systeem Zoek in product `ada`, *dan* is `Endpoint_FE` leeg, `Endpoint_BE` P = `ada-app-systeemzoek.msp.mhscibg.nl`, en `Endpoint_extern_koppelvlak` = `api.ada.nl/zoeken` (één waarde, geen onderscheid per omgeving).

### E4 — Validatie en volledigheid

**US-04.01 Volledigheidscontrole.** Als invoerder wil ik vóór het definitief maken zien wat ontbreekt en wat afwijkt.
- *Gegeven* product `ada` zonder `Tenant_AP`, *wanneer* ik het tabblad "Volledigheid" open, *dan* staat er een blokkerende bevinding "Tenant_AP ontbreekt" met een link naar het veld.
- *Gegeven* een VM `MS-WEBP-X99` in kavel Algemeen, *dan* staat er een waarschuwing "Kavel-letter X past niet bij kavel Algemeen (verwacht A)".

**US-04.02 Waarschuwingen bevestigen.** Als invoerder wil ik met openstaande waarschuwingen toch definitief kunnen publiceren, maar wel bewust.
- *Gegeven* geen blokkerende bevindingen en twee waarschuwingen, *wanneer* ik "Definitief publiceren" kies, *dan* moet ik een vinkje "Ik heb de 2 waarschuwingen gezien" zetten voordat publiceren mogelijk is, en worden de waarschuwingen in de PDF opgenomen.

### E5 — ISK-weergave, versiebeheer en PDF

**US-05.01 ISK raadplegen.** Als lezer wil ik de ISK overzichtelijk zien, met Desired/Live-markering.
- *Gegeven* product `ada` met `LB_VIP` ingevuld, *wanneer* ik de ISK-weergave open, *dan* is `LB_VIP` gemarkeerd als **Live** en `LB_VIP_naam` als **Desired**, en hebben overschreven waarden, placeholders en conventie-afwijkingen elk een eigen markering met legenda.

**US-05.02 Versie publiceren.** Als invoerder wil ik een versie publiceren met omschrijving.
- *Gegeven* product `ada` zonder versies, *wanneer* ik een conceptversie publiceer met omschrijving "Eerste opzet", *dan* ontstaat versie 0.1, status Concept, met mijn naam en de datum, wordt de PDF gegenereerd en opgeslagen, en staat de versie in de versiegeschiedenis.
- *Gegeven* laatste versie 0.3 (concept), *wanneer* ik definitief publiceer, *dan* wordt het versie 1.0, status Definitief.

**US-05.03 Oude versie opnieuw opvragen.** Als lezer wil ik een oude versie opnieuw als PDF downloaden.
- *Gegeven* versie 0.1 van `ada`, en daarna is de werkversie en een conventie gewijzigd, *wanneer* ik de PDF van 0.1 download, *dan* is die byte-voor-byte gelijk aan de PDF bij publicatie.

**US-05.04 Versies vergelijken.** Als lezer wil ik twee versies vergelijken.
- *Gegeven* versies 0.1 en 0.2, waarbij in 0.2 VM `MS-APPP-A02` is toegevoegd en `LB_VIP` is gewijzigd, *wanneer* ik beide vergelijk, *dan* toont de applicatie "VM toegevoegd: MS-APPP-A02" en "Loadbalancer ada-productie-be — LB_VIP: 10.0.0.1 → 10.0.0.2".

### E6 — Beheer van naamgevingsconventies en referentiedata

**US-06.01 Conventie wijzigen met voorbeeld.** Als beheerder wil ik een conventie wijzigen en vooraf het resultaat zien.
- *Gegeven* NC-03 versie 1 `{product_code}-app-{context}.{domein}`, *wanneer* ik het sjabloon wijzig in `{product_code}-api-{context}.{domein}` en product `ada` als voorbeeld kies, *dan* toont de applicatie vóór opslaan `ada-api-klant.msp.mhscibg.nl` (P) naast de huidige waarde.
- *Wanneer* ik `{product}-api-{context}.{domein}` invoer, *dan* weigert de applicatie opslaan met "Onbekende placeholder: {product}".

**US-06.02 Conventie geldt alleen voor nieuwe producten.** 
- *Gegeven* product `ada` aangemaakt met NC-03 v1, *wanneer* een beheerder NC-03 v2 opslaat, *dan* blijven alle `Endpoint_BE`-waarden van `ada` ongewijzigd, ook bij later toegevoegde portalen van `ada`, en gebruikt een daarna aangemaakt product `nwp` NC-03 v2.

**US-06.03 Referentiedata deactiveren.** Als beheerder wil ik een OS-versie uitfaseren.
- *Gegeven* Windows 2019 is in gebruik bij VM `MS-APPP-A01`, *wanneer* ik "Windows 2019" probeer te verwijderen, *dan* weigert de applicatie dat met "In gebruik bij 1 VM; alleen deactiveren is mogelijk"; *wanneer* ik deactiveer, *dan* verschijnt 2019 niet meer in de keuzelijst maar blijft het zichtbaar bij `MS-APPP-A01` en in oude versies.

**US-06.04 Historie.** Als beheerder wil ik zien wie een conventie wanneer heeft gewijzigd.
- *Gegeven* NC-03 heeft versies 1 en 2, *wanneer* ik de versiegeschiedenis open, *dan* zie ik per versie het sjabloon, de auteur, het tijdstip, de toelichting en het aantal producten dat die versie gebruikt.

### E7 — Product verwijderen (o.a. test-ISK's)

**US-07.01 Test-ISK maken en gebruiken.** Als tester wil ik de applicatie uitproberen met een zelfgemaakte test-ISK.
- *Gegeven* ik ben invoerder, *wanneer* ik een product aanmaak met bijv. Productnaam "Test ADA" en Product_code `tstada`, *dan* is dat een gewoon product: ik kan gegevens invoeren, de ISK bekijken, versies publiceren en PDF's exporteren zoals bij elk ander product. Er is geen apart testkenmerk.

**US-07.02 Product verwijderen.** Als beheerder wil ik een product, bijvoorbeeld een test-ISK, met al zijn gegevens verwijderen.
- *Gegeven* product `tstada` met VM's, File Shares, databases, AG's, loadbalancers, portalen/API's, Kubernetes-records, 2 ISK-versies en PDF's, *wanneer* ik op de productpagina "Product verwijderen" kies, *dan* toont de applicatie eerst een overzicht: wat wordt verwijderd (aantallen per soort, ISK-versies met PDF's) en welke VM's en File Shares blijven bestaan omdat een ander product ze gebruikt (met de naam van dat product).
- *Gegeven* dat overzicht, *wanneer* ik bevestig door de Product_code `tstada` te typen, *dan* zijn het product, de ISK, alle ISK-versies en PDF's en alle eigen gegevens van het product verwijderd, in één transactie.
- *Gegeven* ik typ een andere tekst dan de Product_code, *dan* blijft de knop "Definitief verwijderen" uitgeschakeld en wordt niets verwijderd.
- *Gegeven* ik ben invoerder of lezer, *dan* zie ik de knop "Product verwijderen" niet en weigert de server een verzoek daartoe met HTTP 403.

**US-07.03 Gedeelde gegevens blijven staan.** Als beheerder wil ik dat het verwijderen van een product nooit gegevens raakt die een ander product nog gebruikt.
- *Gegeven* VM `MS-DBSP-A91` hoort bij `tstada` en wordt ook gebruikt door `tstdel`, *wanneer* ik `tstada` verwijder, *dan* bestaat `MS-DBSP-A91` nog, is alleen de koppeling met `tstada` weg, en zijn Server_pool, Cluster_members en Database_server van `tstdel` ongewijzigd.
- *Gegeven* VM `MS-WEBP-A91` wordt alleen door `tstada` gebruikt, *wanneer* ik `tstada` verwijder, *dan* is `MS-WEBP-A91` ook verwijderd.
- *Gegeven* alle andere producten, de referentiedata, de conventies, de gebruikers en de audit trail, *dan* zijn die na het verwijderen ongewijzigd, op de nieuwe auditregel voor de verwijdering na.

### E8 — Zoeken, filteren en gedeelde resources

**US-08.01 Zoeken en filteren.** Als lezer wil ik producten vinden.
- *Gegeven* 200 producten, *wanneer* ik zoek op "donor", *dan* zie ik alle producten waarvan Productnaam of Product_code "donor" bevat (hoofdletterongevoelig).
- *Wanneer* ik filter op kavel SBVZ en tenant 10000082, *dan* zie ik alleen producten in kavel SBVZ met `Tenant_AP` 10000082.
- *Wanneer* ik filter op omgeving "Productie", *dan* zie ik alleen producten met minstens één object (VM, database, Kubernetes-record) in Productie.

**US-08.02 Gedeelde resources.** Als lezer wil ik zien welke producten een VM of File Share delen.
- *Gegeven* VM `MS-DBSP-A01` gebruikt door `ada` en `dmo`, *wanneer* ik het overzicht "Gedeelde resources" open, *dan* staat `MS-DBSP-A01` erin met beide producten.

### E9 — Gebruikers, rollen en audit trail

**US-09.01 Rollen toekennen.** Als beheerder wil ik rollen toekennen.
- *Gegeven* gebruiker `CIBG\jjansen` heeft rol Lezer, *wanneer* ik de rol wijzig in Invoerder, *dan* kan die gebruiker bij het volgende verzoek producten wijzigen, en staat de wijziging in de audit trail.

**US-09.02 Audit trail.** Als lezer wil ik zien wie wat wanneer heeft gewijzigd.
- *Gegeven* een invoerder wijzigt `LB_VIP` van `ada-productie-fe`, *wanneer* ik de audit trail van `ada` open, *dan* zie ik tijdstip, gebruiker, object, veld, oude en nieuwe waarde.

### E10 — Import, export en uitbreidingspunten

**US-10.01 Product exporteren en importeren.** Als invoerder wil ik een product als JSON exporteren en (elders) importeren.
- *Gegeven* product `ada`, *wanneer* ik "Exporteren (JSON)" kies, *dan* krijg ik een JSON-bestand volgens het schema in §16.2 met alle invoer, overschrijvingen en veldstatussen.
- *Gegeven* dat bestand en een omgeving zonder `ada`, *wanneer* ik het importeer, *dan* toont de applicatie eerst een samenvatting en bevindingen (droog draaien) en maakt na bevestiging het product aan.
- *Gegeven* `ada` bestaat al, *wanneer* ik importeer, *dan* weigert de applicatie met "Product_code bestaat al".

**US-10.02 Referentiedata exporteren en importeren.** Als beheerder wil ik referentiedata en conventies als JSON exporteren en importeren.
- *Wanneer* ik importeer, *dan* toont de applicatie per lijst de toevoegingen, wijzigingen en deactiveringen, en worden gewijzigde conventies als nieuwe versie opgeslagen (nooit bestaande versies overschreven).

---

## 5. Functionele requirements

Prioriteit volgens MoSCoW: **M** = Must, **S** = Should, **C** = Could, **W** = Won't (v1).

### 5.1 Product en ISK (E1)

| ID | Requirement | Prio | Herkomst |
|-|-|-|-|
| FR-001 | Een product heeft de velden uit v2 §3.2 (Productnaam, Product_code, Kavel, Tenant_AP, Tenant_OT, Kubernetes_cluster_OTA, Kubernetes_cluster_P). | M | v2 §3.2, P |
| FR-002 | Bij het aanmaken van een product ontstaan in dezelfde transactie de ISK en de vastlegging van de regelset (actuele versie van elke NC en KT). Een product zonder ISK of een ISK zonder product kan niet bestaan (databaseconstraint + domeinregel). | M | P, v2 §1.1 |
| FR-003 | `Product_code` wordt bij invoer genormaliseerd naar kleine letters (DR-001), is verplicht en uniek over alle producten, en voldoet bij voorkeur aan het formaat van VR-001. | M | v2 §3.2, B-5, A-02 |
| FR-004 | `Kavel` is verplicht en kan alleen een actieve productkavel zijn (RD-01, kolom Productkavel = Ja). | M | v2 RD-01, B-4, B-10 |
| FR-005 | De keuzelijst `Tenant_AP` toont bovenaan de actieve tenants die via de koppeltabel kavel↔tenant aan de kavel van het product gekoppeld zijn en niet van soort O&T zijn. Daaronder staan de overige actieve tenants met de toelichting "hoort niet bij deze kavel"; zo'n keuze geeft waarschuwing VR-003 (AR-10). De lijst begint met de automatische tenant (DR-002) en de keuze "geen", voor een product zonder tenant. | M | B-10, v2 RD-02 |
| FR-006 | `Tenant_OT` wordt afgeleid volgens DR-003; het formulier toont de afgeleide tenant. De gebruiker kan een andere tenant of "geen" kiezen. | M | B-10, v2 §3.2 |
| FR-007 | `Kubernetes_cluster_OTA` en `Kubernetes_cluster_P` zijn optioneel. De lijst voor `_OTA` toont clusters met omgevingen O, T en A; de lijst voor `_P` clusters met omgeving P. De overige clusters staan daaronder; zo'n keuze geeft een waarschuwing (AR-10). | M | v2 §3.2, RD-03, B-7 |
| FR-008 | Wijziging van `Product_code`, `Kavel` of `Tenant_AP` toont vóór opslaan een impactoverzicht (afgeleide waarden die wijzigen, overschreven waarden die blijven, bevindingen die ontstaan) en vraagt bevestiging. | S | A-35, A-36 |
| FR-009 | Wordt de kavel gewijzigd, dan volgt een automatische `Tenant_AP` de nieuwe kavel (DR-002). Een zelf gekozen `Tenant_AP` blijft staan; hoort die niet bij de nieuwe kavel, dan ontstaat waarschuwing VR-003. | M | A-35 |
| FR-010 | Een product kan met al zijn gegevens worden verwijderd volgens §5.7 (FR-100 t/m FR-105). Archiveren (status "uit dienst") bestaat niet. | M | Besluit 1.2, A-25 |
| FR-011 | Elk product legt `aangemaakt_op`, `aangemaakt_door`, `gewijzigd_op`, `gewijzigd_door` en een `versie_teller` (optimistic locking) vast. | M | P (audit), A-29 |

### 5.2 Afleiden, voorstellen en overschrijven (E2)

| ID | Requirement | Prio | Herkomst |
|-|-|-|-|
| FR-020 | Elk veld heeft een vaste invoerwijze: Automatisch, Voorstel, Selectie of Handmatig, zoals in de veldtabellen van §6. | M | P, v2 §2 |
| FR-021 | Automatische velden worden door de applicatie gevuld zodra alle invoer van de betreffende DR bekend is, zonder handeling van de gebruiker, in dezelfde transactie als de wijziging die de invoer completeerde. | M | P, v2 §1.3 |
| FR-022 | Ontbreekt invoer voor een DR, dan blijft het afgeleide veld leeg en toont het formulier onder het veld welke invoer ontbreekt (bijv. "Product heeft geen Tenant_AP"). Uitzondering: bij Volgnummer, Server_naam, AD_domain en OS_versie van een VM staat geen tekst (besluit 1.16). In tabellen en leesschermen is een leeg veld gewoon leeg. | M | P, v2 §1.6 |
| FR-023 | Voorstel-velden (`Server_naam`, `Database_server`) worden bij het toevoegen automatisch ingevuld zodra de benodigde invoer bekend is, zonder aparte stap. Het veld toont de waarde vóór het opslaan; de gebruiker kan een andere waarde invoeren. Na het opslaan wijzigt de waarde niet meer vanzelf (veldstatus `voorstel_overgenomen`). | M | P, B-3, v2 §3.3/§3.6, besluit 1.8 |
| FR-024 | Elk automatisch ingevuld veld (ook lijstvelden zoals `Server_pool` en `Cluster_members`) kan handmatig worden overschreven, zonder uitzondering. Het invoerveld toont de automatische waarde, ook bij een vrij tekstveld (`AD_domain`); leegmaken betekent automatisch. OS, Omgeving en Tier van een VM zijn alleen bij het toevoegen te kiezen (FR-040); bij een database geldt dat voor de naam (FR-048). LB_VIP_naam, Type_LB, Tier, Omgeving en Beheer van een loadbalancer zijn niet te overschrijven (FR-047). | M | P, v2 §1.4, besluiten 1.13 en 1.32 |
| FR-025 | Per afgeleid veld wordt de veldstatus bijgehouden: `automatisch`, `overschreven` (handmatig), `voorstel_overgenomen`, met de afgeleide waarde op het moment van overschrijven, tijdstip en gebruiker (entiteit `veldstatus`, §6.4). | M | P |
| FR-026 | Een overschreven veld wordt nooit automatisch aangepast. Verschilt de actuele afgeleide waarde van de afgeleide waarde op het moment van overschrijven, dan toont de UI (en de volledigheidscontrole als waarschuwing VR-015) "De afgeleide waarde zou nu {x} zijn". | M | P, v2 §1.4 |
| FR-027 | Een overschrijving kan per veld worden teruggedraaid ("Terugzetten naar afgeleide waarde"); het veld krijgt dan de actuele afgeleide waarde en status `automatisch`. Niet voor velden van een VM, database of loadbalancer die vastliggen (FR-040, FR-047, FR-048). | M | P, v2 §1.4, besluit 1.13 |
| FR-028 | Herberekening van afgeleide waarden gebeurt volgens §7.1: bij elke wijziging van invoer binnen het product, met de regelset van het product. | M | P, A-13 |
| FR-029 | Er is een actie "Afgeleide waarden herberekenen" per product die eerst het verschil toont en na bevestiging alleen niet-overschreven velden bijwerkt. | S | A-13 |
| FR-030 | Afgeleide objecten (Loadbalancer, AG, InnoDB Cluster, Kubernetes-record, endpointregels per omgeving) worden automatisch aangemaakt als hun aanmaakvoorwaarde waar wordt, en automatisch verwijderd als die onwaar wordt, tenzij het object handmatige gegevens bevat (een Live-veld, een overschrijving of een handmatig veld); dan blijft het staan met waarschuwing VR-018. Een afgeleid object wordt herkend aan zijn interne afleidingssleutel (AR-9), niet aan zijn (overschrijfbare) velden. | M | v2 §3.5, A-08, A-09, Q-13 |

### 5.3 Infrastructuurobjecten (E3)

| ID | Requirement | Prio | Herkomst |
|-|-|-|-|
| FR-040 | VM: velden volgens v2 §3.3 en §6.3.2. Een VM wordt eenmalig vastgelegd (`Server_naam` globaal uniek) en kan aan 1..n producten gekoppeld zijn. Na het opslaan liggen Server_naam, OS, rol, Tier en Omgeving vast; Tenant, AD_domain, Tier_block_storage, OS_versie, Beheer en VLAN blijven te wijzigen. Een vast veld dat nog leeg is, mag nog worden ingevuld. Het toevoegformulier meldt dit vóór het opslaan. | M | v2 §3.3, P, besluit 1.13 |
| FR-041 | Bij het toevoegen van een VM kiest de gebruiker OS, Tier en omgeving (standaard die van het tabblad), elk één keer op het formulier; de rol (alias) volgt uit de Tier en is geen invoerveld (DR-006) en het platform (`MS` of `LX`) volgt uit het OS (RD-10). De gebruiker vult het volgnummer zelf in; de applicatie stelt daarmee `Server_naam` samen en weigert een volgnummer dat niet vrij is (DR-005). Is de naam van een VM van een ander product, dan biedt het formulier aan die VM te koppelen (FR-042). De gebruiker kan ook een vrije naam invoeren; die wordt gevalideerd (VR-004 t/m VR-007) en vult OS, Tier, Omgeving en Volgnummer in voor zover ze eruit volgen. | M | B-3, v2 NC-01 |
| FR-042 | "Bestaande VM koppelen": zoeken op `Server_naam` en een bestaande VM aan het product koppelen. Hetzelfde kan vanuit "VM toevoegen" zodra de ingevoerde naam van een bestaande VM van een ander product is. Hoort die VM al bij dit product, dan zegt het formulier dat. In beide gevallen verschijnt er geen foutmelding, ook niet na "Opslaan". Een gekoppelde VM houdt haar eigen omgeving; na het koppelen opent het tabblad van die omgeving. Ontkoppelen verwijdert de VM alleen als geen enkel product hem meer gebruikt en de gebruiker dat bevestigt. De knop heet "Verwijderen" als geen ander product de VM gebruikt en anders "Ontkoppelen"; het bevestigingsscherm noemt het gevolg en bij ontkoppelen de producten waarvoor de VM blijft bestaan. Staat er een database op de VM, of is zij de enige server van een cluster met een database, dan kan het niet en zegt het scherm welke database eerst een andere server nodig heeft. | M | P (veel-op-veel), besluit 1.9, 1.11, 1.26, 1.29 |
| FR-043 | Een VM hoort bij precies één omgeving (kolom `vm.omgeving`, O/T/A/P). Servers met omgevingsdeel `OTA` of `B` geven een waarschuwing (VR-020); de omgeving is dan de omgeving die de gebruiker kiest. | M | v2 §3.3, Q-01 |
| FR-044 | `DFW_tag` bestaat in het datamodel, wordt in invoerschermen niet getoond en in de ISK-weergave/PDF niet opgenomen; in het datamodeloverzicht (docs) gemarkeerd als "toekomstig". | M | B-11 |
| FR-045 | `IP` bestaat in het datamodel (State Live, Bron Zabbix), is in v1 alleen-lezen en leeg, en wordt in de tabel met VM's getoond als "—"; het formulier toont het niet. | M | P, v2 §3.3 |
| FR-046 | File Share: velden `File_Share` (globaal uniek) en `Omgeving` (meervoudig, O/T/A/P). Kan aan 1..n producten gekoppeld zijn; koppelen/ontkoppelen zoals FR-042. | M | v2 §3.4, A-07 |
| FR-047 | Loadbalancer: alleen in A en P; ontstaat automatisch per combinatie (omgeving ∈ {A,P}) × (tier ∈ {FE,BE}) waarvoor het product ≥ 1 VM met die tier in die omgeving heeft (DR-015). LB_VIP_naam, Type_LB, Tier, Omgeving en Beheer liggen vast: het wijzigformulier toont ze als tekst. LB_VIP, Server_poort en Server_pool zijn te wijzigen. | M | v2 §3.5, B-8, besluit 1.32 |
| FR-048 | Database: per product per omgeving 0..n records, velden volgens v2 §3.6. Toevoegen maakt de database altijd in alle vier de omgevingen aan. Het formulier heeft per omgeving een veld voor de server(s): één Database_server (keuzerondjes), of bij een cluster de Cluster_members (aankruisvakjes) (DR-024, DR-029). Het toont alleen servers waar de database op mag staan (VR-011). Zonder server in elke omgeving wordt opslaan geweigerd. Een naam die van de conventie afwijkt, is per omgeving in te vullen. Na het opslaan liggen Database_naam, Omgeving, Database_rol, Database_suffix en RDBMS vast; RDBMS_versie, RDBMS_licentie, Beheer en de servers blijven per omgeving te wijzigen. Het toevoegformulier meldt dit vóór het opslaan. Verwijderen geldt voor alle vier de omgevingen. | M | v2 §3.6, B-9, besluit 1.21, 1.26 |
| FR-049 | In O en T, en voor `Database_rol` = Rapportage in alle omgevingen, verwijst een database naar precies één `Database_server` (VR-011). In A en P verwijst een OLTP-database naar precies één cluster (DR-025) en heeft geen `Database_server`. | M | B-9, v2 §3.6 |
| FR-050 | Per MSSQL OLTP-database in A of P bestaat precies één AG (DR-025); per product per omgeving ∈ {A,P} met ≥ 1 MySQL OLTP-database bestaat precies één InnoDB Cluster. De applicatie maakt nooit AG's of InnoDB Clusters aan in O/T of voor Rapportage-databases. Ontstaat zo'n situatie door een handmatige overschrijving (bijv. Omgeving van een AG overschreven naar T), dan is dat toegestaan en volgt waarschuwing VR-012 (AR-10). | M | B-9, v2 §3.7/§3.8, Q-13 |
| FR-051 | Kubernetes: per product per omgeving 0..1 Kubernetes-record, automatisch aanwezig voor elke omgeving waarvoor via `Kubernetes_cluster_OTA` (O, T, A) of `Kubernetes_cluster_P` (P) een cluster is gekozen (DR-031). | M | v2 §3.9, B-7 |
| FR-052 | Portaal/API: velden volgens v2 §3.10. Endpoints worden per omgeving vastgelegd in een onderliggende tabel met precies vier regels (O, T, A, P). | M | v2 §3.10, B-5 |
| FR-053 | Bij `Type` ∈ {RestAPI, SoapService} en bij een backend-context wordt `Endpoint_FE` niet afgeleid (leeg). De invoerder mag het veld wel handmatig vullen; dat geeft waarschuwing VR-024. | M | B-5, v2 NC-02, besluit 1.4 |
| FR-054 | Bij een backend-context (RD-05, "Alleen backend" = Ja) hoort `Type` RestAPI of SoapService te zijn; een ander Type mag, maar geeft waarschuwing VR-008; `Endpoint_extern_koppelvlak` is één waarde op portaal/API-niveau (DR-014). Bij overige contexten is `Endpoint_extern_koppelvlak` per omgeving (DR-013). | M | B-5, B-6, v2 RD-05 |
| FR-055 | `Authenticatiemiddel` is een meervoudige selectie uit RD-09; `JWT_authenticatie` een enkele selectie Ja/Nee. | M | v2 §3.10 |
| FR-056 | Afhankelijke keuzelijsten passen zich in de UI direct aan zonder volledige paginaherlaad: Tier na een getypte Server_naam, `OS_versie` na `OS`, `RDBMS_versie` en `RDBMS_licentie` na `RDBMS`, `Tenant_AP` na `Kavel`. `OS_versie` toont alleen versies van het OS (het overschreven OS, anders het OS uit Server_naam); een gekozen versie die niet meer past, vervalt in het formulier. Alleen een al opgeslagen versie van een ander OS blijft zichtbaar, met waarschuwing VR-025. Zolang het OS onbekend is, staan alle versies in de lijst, met hun OS erbij. `RDBMS_versie` en `RDBMS_licentie` tonen op dezelfde manier alleen waarden van het gekozen RDBMS, `Database_server` en `Cluster_members` alleen servers waar de database op mag staan (VR-011, besluit 1.23), en `Server_pool` alleen VM's met de Tier en Omgeving van de loadbalancer (DR-019, besluit 1.31). Een knop om het formulier bij te werken is er alleen als vangnet en is alleen zichtbaar als JavaScript uitstaat (§9.1). | M | P, besluiten 1.6 en 1.9 |
| FR-057 | Bij hosting op Kubernetes gelden dezelfde `Endpoint_FE`/`Endpoint_BE` als bij VM's; de applicatie maakt geen onderscheid in endpointafleiding. | M | B-5 |

### 5.4 Validatie en volledigheid (E4)

| ID | Requirement | Prio | Herkomst |
|-|-|-|-|
| FR-060 | Bevindingen hebben één van drie niveaus: **Fout** (opslaan geweigerd; alleen voor een leeg verplicht veld, een Tier die niet bij de rol past en invoer die technisch niet op te slaan is, AR-10), **Onvolledig** (een opgeslagen object mist een gegeven; definitief publiceren geblokkeerd), **Waarschuwing** (niets geblokkeerd; bij definitief publiceren expliciet bevestigen). | M | P, A-16 |
| FR-061 | Alle validatieregels VR-001 t/m VR-025 (§7.3) worden geïmplementeerd met het daar genoemde niveau en de daar genoemde meldingstekst. | M | B-3, B-5, B-9, v2 |
| FR-062 | Het tabblad "Volledigheid" toont alle bevindingen van het product gegroepeerd per niveau en per onderdeel, elk met een link naar het betreffende veld. | M | P |
| FR-063 | De verplichte velden zijn: Productnaam, Product_code, Kavel, Tenant_AP; per VM: Server_naam, Tier, Omgeving, Beheer, OS, OS_versie, Tenant, AD_domain; per database: Database_naam, Database_rol, RDBMS, RDBMS_versie, plus Database_server of Cluster volgens FR-049; per portaal/API: Naam, Context, Type. Stelt de gebruiker de Server_naam samen, dan ook Volgnummer. Opslaan lukt pas als elk verplicht veld een waarde heeft: ingevuld, gekozen of automatisch. Het formulier geeft na een geweigerde opslag elk leeg verplicht veld een rode rand en noemt het in de melding; de rand verdwijnt zodra het veld een waarde heeft. Een al opgeslagen object zonder verplichte waarde houdt niveau Onvolledig. `Tenant_AP` = "geen" is een bewuste keuze en telt als ingevuld. Een invoerveld dat leeg mag blijven (N of — in §6.3), heeft "(optioneel)" achter de veldnaam; bij Database_suffix vervalt dat zodra het verplicht is (VR-009). | M | v2 (Verplicht), A-16, besluiten 1.10, 1.15, 1.19, 1.20 en 1.27 |
| FR-064 | Een lege State of Bron blokkeert niets en wordt niet als ontbrekend gemeld. | M | B-1 |
| FR-065 | Placeholders (bijv. `URL_API_Server` met `is_placeholder`) geven waarschuwing VR-014, nooit een blokkade. | M | B-7, A-30 |

### 5.5 ISK-weergave, versiebeheer en PDF (E5)

| ID | Requirement | Prio | Herkomst |
|-|-|-|-|
| FR-070 | De ISK-weergave toont de werkversie per onderdeel (hoofdstukindeling §10.1), met per veld de markeringen Desired/Live, placeholder, conventie-afwijking. | M | P |
| FR-071 | Publiceren maakt een ISK-versie: versienummer volgens §10.3, status Concept of Definitief, datum/tijd, auteur, verplichte wijzigingsomschrijving (1–500 tekens), JSON-snapshot van de volledige werkversie inclusief veldstatussen, bevindingen en regelsetversies, en de gegenereerde PDF. | M | P |
| FR-072 | Een ISK-versie is onveranderlijk: geen enkele functie (ook niet voor beheerders) wijzigt snapshot, metadata of PDF van een gepubliceerde versie. Alleen het verwijderen van het hele product (FR-100) verwijdert zijn versies. | M | P |
| FR-073 | De PDF van een gepubliceerde versie wordt bij publicatie gegenereerd en opgeslagen; opnieuw opvragen levert exact hetzelfde bestand (A-22). | M | P |
| FR-074 | Definitief publiceren kan alleen als er geen bevindingen van niveau Fout of Onvolledig zijn, en na expliciete bevestiging van het aantal waarschuwingen. | M | P |
| FR-075 | De versiegeschiedenis per product toont versie, status, datum, auteur en omschrijving, met download van de PDF en een link naar de snapshotweergave. | M | P |
| FR-076 | Twee versies (of een versie en de werkversie) zijn te vergelijken; de diff toont per onderdeel toegevoegde, verwijderde en gewijzigde objecten en velden (§10.5). | S | P |
| FR-077 | Er is een "Voorbeeld-PDF" van de werkversie met watermerk "CONCEPT – NIET GEPUBLICEERD"; deze wordt niet opgeslagen. | S | A-23 |
| FR-078 | PDF-inhoud en -opmaak volgens §10.2. | M | P |

### 5.6 Beheer van conventies en referentiedata (E6)

| ID | Requirement | Prio | Herkomst |
|-|-|-|-|
| FR-080 | Er is een beheerscherm voor elke naamgevingsconventie (NC-01 t/m NC-09), elke naamgevende koppeltabel (KT-01 t/m KT-04) en elke referentielijst uit §8.1. Beheerders kunnen wijzigen; overige rollen alleen lezen. | M | P |
| FR-081 | Een conventie bestaat uit één of meer varianten (bijv. per omgeving, met/zonder suffix, per context) met elk een sjabloon met placeholders uit §8.3, plus een instelling voor hoofd-/kleine letters (`lower`, `upper`, `ongewijzigd`). | M | P |
| FR-082 | Bij opslaan controleert de applicatie dat elk sjabloon alleen bekende placeholders gebruikt (placeholdercatalogus §8.3, per conventie beperkt tot de toegestane set), accolades in balans zijn, en elke verplichte variant aanwezig is. | M | P |
| FR-083 | Vóór opslaan toont de applicatie een voorbeeld: een gekozen bestaand product en alle afgeleide waarden die de nieuwe versie zou opleveren, naast de waarden volgens de huidige versie. | M | P |
| FR-084 | Opslaan maakt een nieuwe versie (versienummer +1) met auteur, tijdstip en verplichte toelichting; eerdere versies blijven onveranderd bewaard. Er is per conventie precies één actieve versie (de nieuwste). | M | P |
| FR-085 | Nieuwe producten krijgen bij aanmaak de actieve versie van elke NC en KT (regelset). Bestaande producten, en objecten die later aan een bestaand product worden toegevoegd, gebruiken de versie uit de regelset van dat product. | M | P |
| FR-086 | De validatieregel voor `Server_naam` is beheerbaar: toegestane platforms, toegestane omgevingsletters, omgevingsletters buiten de ISK met waarschuwing, naampatronen buiten de ISK met waarschuwing (beginwaarde: DEVO, Q-14), lengte volgnummer, en een lijst uitzonderingen (naam, reguliere expressie, toelichting; beginwaarde: leeg). De regel wordt geversioneerd als NC-01. | M | B-3, P, Q-14 |
| FR-087 | Nieuwe conventievarianten kunnen worden toegevoegd, bijv. een eigen sjabloon voor `Endpoint_extern_koppelvlak` bij een nieuwe context. | M | P, B-6 |
| FR-088 | Referentiewaarden kunnen worden toegevoegd, gewijzigd en gedeactiveerd. Verwijderen kan alleen als de waarde nergens (ook niet in snapshots) wordt gebruikt; anders alleen deactiveren. | M | P |
| FR-089 | Gedeactiveerde waarden verschijnen niet in keuzelijsten, maar blijven zichtbaar (met markering "gedeactiveerd") bij bestaande objecten en in oude versies. | M | P |
| FR-090 | Wijzigingen in niet-naamgevende referentiedata (bijv. nieuwe OS-versie, nieuwe tenant) zijn direct beschikbaar in keuzelijsten van alle producten en wijzigen geen bestaande waarden; uitzondering `URL_API_Server` (DR-032, A-14). | M | P, A-13, A-14 |
| FR-091 | Waarden met `systeemwaarde` = waar (bijv. omgevingen O/T/A/P, Database_rol OLTP/Rapportage, Type Portaal/RestAPI/SoapService) hebben een vaste code waarop de logica steunt; alleen het label is wijzigbaar, deactiveren en verwijderen kan niet. | M | A-31 |
| FR-092 | Elke wijziging in conventies en referentiedata komt in de audit trail met wie, wanneer, oude en nieuwe waarde. Per conventie is een versiegeschiedenis te zien met het aantal producten per versie. | M | P |
| FR-093 | De applicatie wordt geleverd met alle beginwaarden uit §8 als seed. Het seedscript is idempotent en raakt bestaande gewijzigde waarden niet aan. | M | P |
| FR-094 | Een beheerder kan voor één product de regelset expliciet bijwerken naar de actuele versie van één of meer NC/KT's, met een voorbeeld van alle wijzigingen vooraf, een verplichte toelichting en een auditrecord. Standaard gebeurt dit nooit. | S | A-38 |

### 5.7 Product verwijderen (E7)

| ID | Requirement | Prio | Herkomst |
|-|-|-|-|
| FR-100 | Een beheerder kan elk product verwijderen ("Product verwijderen" op de productpagina). Verwijderd worden, in één transactie: het product, de ISK, alle ISK-versies met snapshots en PDF's, de regelsetvastlegging, alle veldstatussen, databases, AG's (met leden), InnoDB Clusters (met leden), loadbalancers (met Server_pool), Kubernetes-records, portalen/API's (met endpoints en authenticatiemiddelen) en de koppelingen met VM's en File Shares. | M | Besluit 1.2, A-19 |
| FR-101 | Vóór het verwijderen toont de applicatie een overzicht met aantallen per soort gegeven, de ISK-versies die verdwijnen, de VM's en File Shares die worden verwijderd, en de VM's en File Shares die blijven bestaan omdat een ander product ze gebruikt (met dat product erbij). Het noemt ook de databases van andere producten die hun Database_server verliezen. Verwijderen gebeurt pas na het typen van de Product_code. | M | Besluit 1.2, 1.26 |
| FR-102 | Een VM of File Share wordt na het ontkoppelen alleen verwijderd als geen enkel ander product hem nog gebruikt. Wordt hij nog door een ander product gebruikt, dan verdwijnt alleen de koppeling. | M | Besluit 1.2 |
| FR-103 | Blijft een VM na ontkoppelen of verwijderen van een product bestaan, dan draait de herberekening (AR-1) voor die VM, zodat Tenant en AD_domain passen bij de producten die er nog op draaien. | M | A-06, besluit 1.12 |
| FR-104 | Verwijderen raakt nooit referentiedata, conventies, gebruikers, de audit trail of gegevens van andere producten (behalve de herberekening uit FR-103). Een integratietest vergelijkt de tellingen en inhoud van die tabellen vóór en na het verwijderen. | M | Besluit 1.2, A-21 |
| FR-105 | Het verwijderen wordt in de audit trail vastgelegd als één record (actie `verwijderen`, entiteittype `product`) met wie, wanneer, Product_code, Productnaam en de aantallen uit FR-101. Eerdere auditregels van het product blijven bewaard. | M | A-21 |

### 5.8 Zoeken, filteren en gedeelde resources (E8)

| ID | Requirement | Prio | Herkomst |
|-|-|-|-|
| FR-120 | Productlijst met vrije zoekterm (Productnaam, Product_code; hoofdletterongevoelig, deeltekst) en filters kavel, tenant (`Tenant_AP` of `Tenant_OT`), omgeving (product heeft ≥ 1 object in die omgeving). Filters zijn combineerbaar en staan in de URL (deelbaar). | M | P |
| FR-121 | Globale zoekfunctie op objectnamen: `Server_naam`, `Database_naam`, `AG_naam`, `AG_listener_naam`, `LB_VIP_naam`, `Namespace`, endpoints, `File_Share`; resultaat toont object en product(en). | S | P |
| FR-122 | Overzicht "Gedeelde resources": alle VM's en File Shares die aan ≥ 2 producten gekoppeld zijn, met de producten. Op elke VM/File Share-detailpagina staan alle gekoppelde producten. | M | P |
| FR-123 | Bij een gedeelde VM tonen het VM-detail (S-08) en het overzicht gedeelde resources (S-07) de Tenant en het AD_domain van de VM en de kavel en tenant van elk gekoppeld product. Delen tussen producten van verschillende kavels is toegestaan; staan de producten in verschillende tenants, dan volgt waarschuwing VR-019. | M | A-06, Q-07, besluit 1.12 |

### 5.9 Gebruikers, rollen en audit (E9)

| ID | Requirement | Prio | Herkomst |
|-|-|-|-|
| FR-130 | Authenticatie via Windows-integratie (IIS Windows Authentication, ADR-005, §12.1, §14.7); de applicatie vertrouwt de gebruikersnaam alleen uit de header die de reverse proxy zet en alleen op verzoeken van het geconfigureerde proxyadres. De beschikbaarheid van IIS met Windows Authentication is een installatierandvoorwaarde, geen ISK-vraagstuk (Q-09). | M | P, Q-09 |
| FR-131 | Een ontwikkelmodus (`auth.mode = "dev"`) met gebruikerskeuze zonder wachtwoord bestaat alleen voor lokaal ontwikkelen; de applicatie weigert te starten met `dev` als `app.env = "production"`. | M | A-17 |
| FR-132 | Rollen Lezer, Invoerder, Beheerder volgens §2.2; beheerders kennen rollen toe in een gebruikersbeheerscherm; de eerste beheerder wordt via de CLI aangemaakt (`uv run isk create-user`). | M | P, A-18 |
| FR-133 | Elke autorisatiecontrole gebeurt server-side per route/actie; de UI verbergt bovendien knoppen waarvoor de gebruiker geen rechten heeft. | M | NFR |
| FR-134 | De audit trail legt elke wijziging vast: tijdstip (UTC opgeslagen, lokaal getoond), gebruiker, actie (`aanmaken`, `wijzigen` of `verwijderen`), automatisch (ja/nee), entiteittype, entiteit-ID en leesbare naam, product (indien van toepassing), veld, oude waarde, nieuwe waarde. Wat er precies gebeurde, blijkt uit entiteittype en veld: publiceren is het aanmaken van een `isk_versie`, koppelen en ontkoppelen is het aanmaken en verwijderen van een koppeling product↔VM of product↔File Share, overschrijven en terugzetten zijn wijzigingen van een veld (inclusief zijn veldstatus), importeren is het aanmaken van een product. Audit-records zijn niet wijzigbaar of verwijderbaar via de applicatie. | M | P, besluit 1.4 |
| FR-135 | De audit trail is filterbaar op product, gebruiker, periode, entiteittype en handmatig/automatisch, en exporteerbaar als CSV. | S | P |
| FR-136 | Automatische herberekeningen worden in de audit trail vastgelegd als actie `wijzigen` (of `aanmaken`/`verwijderen` voor afgeleide objecten) met automatisch = ja, op naam van de gebruiker die de oorzaak-wijziging deed en met dezelfde `correlatie_id` als die wijziging. | M | P, besluit 1.4 |

### 5.10 Import, export en uitbreidingspunten (E10)

| ID | Requirement | Prio | Herkomst |
|-|-|-|-|
| FR-140 | Export van een product (werkversie) als JSON volgens het schema in §16.2 (met `schema_versie`). | M | P |
| FR-141 | Import van een product-JSON: eerst validatie en samenvatting (droog draaien), daarna aanmaken na bevestiging. In v1 alleen aanmaken van nieuwe producten; bestaande Product_code geeft een fout. Het geïmporteerde product krijgt de actuele regelset; overschrijvingen en veldstatussen worden overgenomen. | M | P |
| FR-142 | Export van alle referentiedata, KT's en conventies (alle versies) als één JSON-bestand. | M | P |
| FR-143 | Import van referentiedata/conventies (beheerder): toont per lijst toevoegingen, wijzigingen en deactiveringen; conventie- en KT-wijzigingen worden als nieuwe versie opgeslagen. Niets wordt verwijderd. | S | P |
| FR-144 | De importlaag is opgezet volgens het uitbreidingspunt in §16.1 (`ProductImportSource`), zodat een PSA-CSV- of Sparx EA-importer later alleen een nieuwe implementatie vereist. | M | P |
| FR-145 | Live-gegevens worden opgehaald via het uitbreidingspunt `LiveDataProvider` (§16.1); in v1 bestaan alleen de interface en een "geen bron"-implementatie. | M | P |
| FR-146 | Per veldwaarde wordt de herkomst van de waarde vastgelegd (`waarde_bron`: `handmatig`, `afgeleid`, `import:<bron>`, `live:<bron>`), zodat latere koppelingen zichtbaar zijn. | S | P |
| FR-147 | Geautomatiseerde PSA/Sparx EA-import, Zabbix-, KPN- en vSphere-koppeling. | W | P |


---

## 6. Datamodel

### 6.1 Uitgangspunten

- Alle kolommen uit `ISK_data_v2.md` §3 komen terug als veld (zie de traceerbaarheidsmatrix, §19). Technische veldnamen zijn de v2-namen in kleine letters (`lb_vip_naam`).
- **Gematerialiseerde afgeleide waarden.** Afgeleide waarden worden opgeslagen in de kolom van het veld zelf (de "effectieve waarde"). Of die waarde afgeleid of overschreven is, staat in `veldstatus` (§6.4). Zo leest elke query en elke snapshot gewoon de kolom (ADR-006).
- **Omgeving** is een vaste set systeemwaarden O, T, A, P (A-31). In de database staat de code (`O`, `T`, `A`, `P`).
- **Referenties naar referentiedata** zijn vreemde sleutels naar de referentietabellen (§8), zodat gedeactiveerde waarden zichtbaar blijven bij bestaande objecten.
- **Gedeelde objecten** (VM, File Share) hebben een eigen tabel en een koppeltabel naar Product.
- Alle tabellen hebben een technische sleutel `id` (integer), `aangemaakt_op`, `gewijzigd_op` en `gewijzigd_door`, tenzij anders vermeld. Deze standaardkolommen staan niet in de veldtabellen hieronder.

### 6.2 ER-diagram

```mermaid
erDiagram
    KAVEL ||--o{ PRODUCT : "bevat"
    KAVEL }o--o{ TENANT : "kavel_tenant"
    TENANT ||--o{ PRODUCT : "Tenant_AP"
    TENANT |o--o{ PRODUCT : "Tenant_OT"
    KUBERNETES_CLUSTER |o--o{ PRODUCT : "Kubernetes_cluster_OTA / _P"
    PRODUCT ||--|| ISK : "heeft precies een"
    ISK ||--o{ ISK_VERSIE : "heeft versies"
    ISK_VERSIE ||--|| ISK_VERSIE_PDF : "pdf"
    PRODUCT ||--|{ PRODUCT_REGELVERSIE : "regelset"
    NAAMGEVINGSREGEL ||--|{ NAAMGEVINGSREGEL_VERSIE : "versies"
    NAAMGEVINGSREGEL_VERSIE ||--o{ PRODUCT_REGELVERSIE : "gebruikt door"
    PRODUCT }o--o{ VM : "product_vm"
    PRODUCT }o--o{ FILE_SHARE : "product_file_share"
    FILE_SHARE ||--|{ FILE_SHARE_OMGEVING : "Omgeving"
    PRODUCT ||--o{ LOADBALANCER : "A/P, FE/BE"
    LOADBALANCER }o--o{ VM : "Server_pool"
    PRODUCT ||--o{ DATABASE : "per omgeving 0..n"
    DATABASE }o--o| VM : "Database_server (O/T, Rapportage)"
    DATABASE ||--o| AVAILABILITY_GROUP : "A/P, OLTP, MSSQL: 1 per AG"
    INNODB_CLUSTER |o--o{ DATABASE : "A/P, OLTP, MySQL"
    PRODUCT ||--o{ AVAILABILITY_GROUP : "heeft"
    PRODUCT ||--o{ INNODB_CLUSTER : "max 1 per A/P"
    AVAILABILITY_GROUP }o--o{ VM : "Cluster_members"
    INNODB_CLUSTER }o--o{ VM : "Cluster_members"
    PRODUCT ||--o{ KUBERNETES_DEPLOYMENT : "per omgeving 0..1"
    KUBERNETES_CLUSTER ||--o{ KUBERNETES_DEPLOYMENT : "Kubernetes_cluster"
    PRODUCT ||--o{ PORTAAL_API : "bestaat uit"
    CONTEXT ||--o{ PORTAAL_API : "Context"
    PORTAAL_API ||--|{ PORTAAL_API_OMGEVING : "endpoints O/T/A/P"
    PORTAAL_API }o--o{ AUTHENTICATIEMIDDEL : "Authenticatiemiddel"
```

Ondersteunende tabellen zonder relatie in het diagram: `veldstatus` (§6.4), `audit_log`, `gebruiker` (§6.5) en de overige referentietabellen (§8).

### 6.3 Veldtabellen per entiteit

Kolommen: **Veld** (v2-naam; technische naam = kleine letters), **Type**, **Verpl.** (J = altijd verplicht, D = verplicht bij het opslaan door de gebruiker (FR-063); in de database mag het veld leeg zijn, N = optioneel, — = niet van toepassing omdat het veld wordt afgeleid), **State** (D/L/leeg), **Bron** (v2), **Invoer** (Automatisch / Voorstel / Selectie / Handmatig / Systeem), **Validatie**, **Afleiding**. Alle Automatisch- en Voorstel-velden zijn overschrijfbaar (FR-024, Q-13), behalve de velden die vastliggen (FR-040, FR-047, FR-048). Afgeleide objecten hebben daarnaast een interne `afleidingssleutel` (AR-9), die niet zichtbaar en niet overschrijfbaar is.

#### 6.3.1 Product (v2 §3.2) — tabel `product`

| Veld | Type | Verpl. | State | Bron | Invoer | Validatie | Afleiding |
|-|-|-|-|-|-|-|-|
| Productnaam | tekst(200) | J | D | PSA | Handmatig | niet leeg na trimmen | — |
| Product_code | tekst(15), uniek | J | D | PSA | Handmatig | VR-001 | DR-001 (normalisatie) |
| Kavel | FK `kavel` | J | D | PSA | Selectie (enkel) | VR-002 | — |
| Tenant_AP | FK `tenant`, null | D | D | PSA | Automatisch; anders selectie (enkel) of "geen" | VR-003 | DR-002 |
| Tenant_OT | FK `tenant`, null | — | D | — | Automatisch | — | DR-003 |
| Kubernetes_cluster_OTA | FK `kubernetes_cluster`, null | N | D | PSA | Selectie (enkel) | cluster bedient O, T en A | — |
| Kubernetes_cluster_P | FK `kubernetes_cluster`, null | N | D | PSA | Selectie (enkel) | cluster bedient P | — |
| versie_teller | integer | J | — | — | Systeem | optimistic locking | — |
| aangemaakt_door | FK `gebruiker` | J | — | — | Systeem | — | — |

#### 6.3.2 ISK en ISK-versie — tabellen `isk`, `isk_versie`, `isk_versie_pdf`

`isk` (1-op-1 met product; `product_id` uniek en NOT NULL):

| Veld | Type | Verpl. | Invoer | Toelichting |
|-|-|-|-|-|
| product_id | FK `product`, uniek | J | Systeem | |
| laatste_hoofdversie | integer | J | Systeem | start 0 |
| laatste_subversie | integer | J | Systeem | start 0 |

`isk_versie`:

| Veld | Type | Verpl. | Invoer | Toelichting |
|-|-|-|-|-|
| isk_id | FK `isk` | J | Systeem | |
| versienummer | tekst(10) | J | Systeem | `{hoofd}.{sub}`, §10.3; uniek per ISK |
| status | enum Concept/Definitief | J | Selectie | |
| gepubliceerd_op | datumtijd (UTC) | J | Systeem | |
| auteur | FK `gebruiker` | J | Systeem | |
| omschrijving | tekst(500) | J | Handmatig | wijzigingsomschrijving |
| snapshot_json | tekst (JSON) | J | Systeem | volledige werkversie, §10.4 |
| snapshot_schema_versie | integer | J | Systeem | |
| regelset_json | tekst (JSON) | J | Systeem | NC/KT-versies waarmee de versie is gemaakt |
| bevindingen_json | tekst (JSON) | J | Systeem | bevindingen op het moment van publicatie |
| bevestigde_waarschuwingen | integer | J | Systeem | aantal bevestigde waarschuwingen |

`isk_versie_pdf`: `isk_versie_id` (uniek), `inhoud` (BLOB), `bestandsnaam`, `sha256`, `grootte_bytes`. Een aparte tabel, zodat lijsten niet onnodig BLOBs laden.

#### 6.3.3 Regelset — tabellen `naamgevingsregel`, `naamgevingsregel_versie`, `product_regelversie`

| Tabel | Veld | Type | Toelichting |
|-|-|-|-|
| naamgevingsregel | code | tekst, uniek | `NC-01` … `NC-09`, `KT-01` … `KT-04` |
| | soort | enum `conventie`/`koppeltabel` | |
| | omschrijving | tekst | |
| naamgevingsregel_versie | naamgevingsregel_id | FK | |
| | versie | integer | 1, 2, …; uniek per regel |
| | definitie_json | JSON | sjablonen, varianten en hoofdletterinstelling, of tabelrijen (§8.2, §8.4) |
| | toelichting | tekst | verplicht vanaf versie 2 |
| | aangemaakt_door, aangemaakt_op | | |
| product_regelversie | product_id, naamgevingsregel_id | samen PK | precies één rij per product per regel |
| | naamgevingsregel_versie_id | FK | |

Versies zijn onveranderlijk: geen UPDATE of DELETE (afgedwongen in de repository-laag en getest). De `product_regelversie`-rijen van een product worden meeverwijderd als het product wordt verwijderd (FR-100); de conventieversies zelf blijven altijd bestaan.

#### 6.3.4 VM (v2 §3.3) — tabellen `vm`, `product_vm`

| Veld | Type | Verpl. | State | Bron | Invoer | Validatie | Afleiding |
|-|-|-|-|-|-|-|-|
| Server_naam | tekst(30), globaal uniek, hoofdletters | J | D | PSA | Voorstel | VR-004, VR-007, VR-020 | DR-005 (voorstel) |
| Tier | FK `tier` | D | D | — | Automatisch | VR-005 | DR-006 |
| Omgeving | code O/T/A/P (precies één) | J | D | — | Automatisch | VR-004 | DR-007 |
| Tenant | FK `tenant` | D | D | — | Automatisch | — | DR-004 |
| Beheer | FK keuzelijst `beheer` | D | D | PSA | Selectie (enkel), geen standaardwaarde | — | — (Q-10) |
| VLAN | tekst(100) | N | D | PSA | Handmatig | — | — |
| IP | tekst(45) | N | L | Zabbix | Automatisch (on hold; in v1 alleen-lezen en leeg) | IPv4/IPv6 indien gevuld | — (FR-045) |
| OS | FK `os` | D | D | PSA | Automatisch | VR-006 | DR-008 |
| OS_versie | FK `os_versie` | D | D | PSA | Selectie (enkel), alleen versies van het OS (FR-056) | VR-025 | — |
| AD_domain | tekst(255) | D | D | — | Automatisch | — | DR-009 |
| Tier_block_storage | FK keuzelijst `tier_block_storage` | J | D | — | Automatisch | — | DR-010 |
| DFW_tag | tekst(100) | N | D | — | — (toekomstig, verborgen) | — | geen (B-11) |
| platform | FK `platform`, null | — | — | — | Systeem (uit Server_naam) | — | DR-007 |
| alias | tekst(3), null | — | — | — | Systeem (uit Server_naam) | — | DR-007 |

`product_vm`: (`product_id`, `vm_id`) PK, `gekoppeld_op`, `gekoppeld_door`.

#### 6.3.5 NAS / File Share (v2 §3.4) — tabellen `file_share`, `file_share_omgeving`, `product_file_share`

| Veld | Type | Verpl. | State | Bron | Invoer | Validatie | Afleiding |
|-|-|-|-|-|-|-|-|
| File_Share | tekst(260), globaal uniek | J | D | — | Handmatig | niet leeg; uniek (hoofdletterongevoelig) | — |
| Omgeving | via `file_share_omgeving` (1..4) | J | D | — | Selectie (meervoudig) | ≥ 1 omgeving | — |

`product_file_share`: (`product_id`, `file_share_id`) PK.

#### 6.3.6 Loadbalancer (v2 §3.5) — tabellen `loadbalancer`, `loadbalancer_server`

Uniek op (`product_id`, `afleidingssleutel`), bijv. `LB:P:FE` (AR-9).

| Veld | Type | Verpl. | State | Bron | Invoer | Validatie | Afleiding |
|-|-|-|-|-|-|-|-|
| LB_VIP_naam | tekst(100), kleine letters | J | D | — | Automatisch, ligt vast (FR-047) | — | DR-015 |
| LB_VIP | tekst(45) | N | L | KPN | Handmatig | IPv4/IPv6 | — |
| Type_LB | FK keuzelijst `type_lb` | J | D | — | Automatisch, ligt vast (FR-047) | — | DR-017 |
| Tier | FK `tier` | J | D | — | Automatisch, ligt vast (FR-047) | FE of BE | DR-016 |
| Omgeving | code O/T/A/P | J | D | — | Automatisch, ligt vast (FR-047) | A of P | DR-016 |
| afleidingssleutel | tekst(50) | J | — | — | Systeem | niet zichtbaar, niet overschrijfbaar | DR-015 |
| Beheer | FK keuzelijst `beheer` | J | D | — | Automatisch, ligt vast (FR-047) | — | DR-018 |
| Server_pool | via `loadbalancer_server` (lijst VM) | D | D | — | Automatisch; keuze alleen uit passende VM's (FR-056) | VR-017 | DR-019 |
| Server_poort | FK keuzelijst `server_poort` | J | D | — | Automatisch | ∈ {80, 443} | DR-018 |
| product_id | FK | J | — | — | Systeem | | |

#### 6.3.7 Database (v2 §3.6) — tabel `database`

Uniek op (`product_id`, `omgeving`, `database_naam`).

| Veld | Type | Verpl. | State | Bron | Invoer | Validatie | Afleiding |
|-|-|-|-|-|-|-|-|
| Database_suffix | tekst(20), hoofdletters | N | D | DBA | Handmatig, optioneel; verplicht bij een tweede OLTP-database (VR-009) | VR-009 | — |
| Database_naam | tekst(128), hoofdletters | D | D | DBA | Automatisch | VR-010, VR-023 | DR-020 |
| Database_rol | FK keuzelijst `database_rol` | J | D | PSA | Selectie (enkel) | — | — |
| Omgeving | code O/T/A/P | J | D | — | Automatisch | VR-021 | DR-021 |
| reeks | geheel getal | J | — | — | Systeem | niet zichtbaar; gelijk voor dezelfde database in O, T, A en P, uniek binnen het product | FR-048 |
| Beheer | FK keuzelijst `beheer` | J | D | PSA | Automatisch | — | DR-022 |
| RDBMS | FK `rdbms` | J | D | PSA | Selectie (enkel) | — | — |
| RDBMS_versie | FK `rdbms_versie` | D | D | PSA | Selectie (enkel), alleen versies van het RDBMS (FR-056) | versie hoort bij RDBMS | — |
| RDBMS_licentie | FK `rdbms_licentie` | J | D | PSA | Automatisch; keuze alleen uit licenties van het RDBMS (FR-056) | licentie hoort bij RDBMS | DR-023 |
| Database_server | FK `vm`, null | voorwaardelijk (FR-049) | D | — | Voorstel | VR-011 | DR-024 |
| Cluster | AG via `availability_group.database_id`, of FK `innodb_cluster_id` | voorwaardelijk (FR-049) | D | — | Automatisch | VR-012 | DR-025 |
| product_id | FK | J | — | — | Systeem | | |

Het veld "Cluster" toont in UI en PDF het `AG_naam` of de weergavenaam van het InnoDB Cluster (A-39).

#### 6.3.8 Always-On Availability Group (v2 §3.7) — tabellen `availability_group`, `ag_cluster_member`

Wordt door de applicatie alleen in A en P aangemaakt (DR-025); `database_id` uniek (één database per AG, B-9); uniek op (`product_id`, `afleidingssleutel`), bijv. `AG:db=<database-id>` (AR-9).

| Veld | Type | Verpl. | State | Bron | Invoer | Validatie | Afleiding |
|-|-|-|-|-|-|-|-|
| AG_naam | tekst(128), hoofdletters | J | D | — | Automatisch | VR-023 | DR-026 |
| Omgeving | code O/T/A/P | J | D | — | Automatisch | O/T → W (VR-012) | DR-028 |
| Database | FK `database`, uniek | J | D | — | Automatisch | niet MSSQL/OLTP of andere omgeving → W (VR-012) | DR-028 |
| afleidingssleutel | tekst(50) | J | — | — | Systeem | niet zichtbaar, niet overschrijfbaar | DR-025 |
| Cluster_members | via `ag_cluster_member` (lijst VM) | D | D | — | Automatisch | VR-013 | DR-029 |
| AG_listener_naam | tekst(128), hoofdletters | J | D | — | Automatisch | VR-023 | DR-027 |
| AG_listener_VIP | tekst(45) | N | L | — | Handmatig | IPv4/IPv6 | — |
| AG_listener_poort | integer | J | D | — | Automatisch | 1–65535 | DR-028 |
| product_id | FK | J | — | — | Systeem | | |

#### 6.3.9 MySQL InnoDB Cluster (v2 §3.8) — tabellen `innodb_cluster`, `innodb_cluster_member`

Uniek op (`product_id`, `afleidingssleutel`), bijv. `INNODB:A` (AR-9). Wordt door de applicatie alleen in A en P aangemaakt.

| Veld | Type | Verpl. | State | Bron | Invoer | Validatie | Afleiding |
|-|-|-|-|-|-|-|-|
| Omgeving | code O/T/A/P | J | D | — | Automatisch | O/T → W (VR-012) | DR-030 |
| Databases | omgekeerde relatie `database.innodb_cluster_id` | J | D | — | Automatisch | niet MySQL/OLTP of andere omgeving → W (VR-012) | DR-030 |
| Cluster_members | via `innodb_cluster_member` (lijst VM) | D | D | — | Automatisch | VR-013 | DR-029 |
| afleidingssleutel | tekst(50) | J | — | — | Systeem | niet zichtbaar, niet overschrijfbaar | DR-025 |
| product_id | FK | J | — | — | Systeem | | |

#### 6.3.10 Kubernetes (v2 §3.9) — tabel `kubernetes_deployment`

Uniek op (`product_id`, `afleidingssleutel`), bijv. `K8S:O` (AR-9).

| Veld | Type | Verpl. | State | Bron | Invoer | Validatie | Afleiding |
|-|-|-|-|-|-|-|-|
| Kubernetes_cluster | FK `kubernetes_cluster` | J | D | Product | Automatisch | cluster bedient de omgeving niet → W | DR-031 |
| URL_API_Server | tekst(255) | J | D | — | Automatisch | URL; placeholder → VR-014 | DR-032 |
| Omgeving | code O/T/A/P | J | D | — | Automatisch | twee records met dezelfde omgeving → W | DR-031 |
| afleidingssleutel | tekst(50) | J | — | — | Systeem | niet zichtbaar, niet overschrijfbaar | DR-031 |
| Namespace | tekst(63), hoofdletters | J | D | — | Automatisch | VR-023 | DR-033 |
| Kubernetes_manifests | tekst(500) | N | — | CBT | Handmatig | URL die begint met `https://`, naar de versioned source code repository inclusief het pad waar de Kubernetes-YAML-bestanden, Helm-charts of Kustomize-bestanden staan | — (A-09, Q-04) |
| product_id | FK | J | — | — | Systeem | | |

#### 6.3.11 Portaal / API (v2 §3.10) — tabellen `portaal_api`, `portaal_api_omgeving`, `portaal_api_authenticatiemiddel`

`portaal_api`:

| Veld | Type | Verpl. | State | Bron | Invoer | Validatie | Afleiding |
|-|-|-|-|-|-|-|-|
| Naam | tekst(200), uniek per product | J | D | PSA | Handmatig | niet leeg | — |
| Context | FK `context` | J | D | PSA | Selectie (enkel) | — | — |
| Type | FK keuzelijst `portaal_type` | J | D | PSA | Selectie (enkel) | VR-008 | — |
| Endpoint_extern_koppelvlak (backend-context) | tekst(255), kleine letters, null | — | D | Koppelvlak | Automatisch | alleen gevuld bij een backend-context | DR-014 |
| Poort_extern_koppelvlak | integer | N | L | Koppelvlak | Handmatig | 1–65535 | — |
| JWT_authenticatie | FK keuzelijst `ja_nee` | N | — | Koppelvlak | Selectie (enkel) | — | — |
| Authenticatiemiddel | via `portaal_api_authenticatiemiddel` (lijst RD-09) | N | — | Koppelvlak | Selectie (meervoudig) | VR-022 | — |
| product_id | FK | J | — | — | Systeem | | |

`portaal_api_omgeving` (precies vier rijen per portaal/API, uniek op (`portaal_api_id`, `omgeving`)):

| Veld | Type | Verpl. | State | Bron | Invoer | Validatie | Afleiding |
|-|-|-|-|-|-|-|-|
| Omgeving | code O/T/A/P | J | — | — | Systeem | — | — |
| Endpoint_FE | tekst(255), kleine letters, null | — | D | — | Automatisch | handmatig gevuld bij RestAPI/SoapService of backend-context → W (VR-024, FR-053) | DR-011 |
| Endpoint_BE | tekst(255), kleine letters | — | D | — | Automatisch | — | DR-012 |
| Endpoint_extern_koppelvlak (standaard) | tekst(255), kleine letters, null | — | D | Koppelvlak | Automatisch | alleen gevuld bij een niet-backend-context | DR-013 |

### 6.4 Veldstatus en herkomst — tabel `veldstatus`

Eén rij per (entiteit, veld) dat afleidbaar is of een voorstel kent. Ontbreekt de rij, dan geldt status `automatisch`.

| Veld | Type | Toelichting |
|-|-|-|
| entiteit_type | tekst | bijv. `portaal_api_omgeving` |
| entiteit_id | integer | |
| veldnaam | tekst | bijv. `endpoint_be` |
| status | enum `automatisch`, `overschreven`, `voorstel_overgenomen` | |
| afgeleide_waarde | tekst (JSON voor lijsten) | laatst berekende afgeleide waarde; ook bij een overschrijving actueel gehouden |
| afgeleide_waarde_bij_overschrijving | tekst (JSON), null | basis voor de melding van FR-026 |
| waarde_bron | tekst | `afgeleid`, `handmatig`, `import:<bron>`, `live:<bron>` (FR-146) |
| gewijzigd_op, gewijzigd_door | | |

Uniek op (`entiteit_type`, `entiteit_id`, `veldnaam`). Bij het verwijderen van een entiteit worden haar rijen meeverwijderd (service-laag; getest).

### 6.5 Overige tabellen

| Tabel | Velden | Toelichting |
|-|-|-|
| `gebruiker` | `gebruikersnaam` (uniek, bijv. `DOMEIN\naam`, hoofdletterongevoelig), `weergavenaam`, `rol` (Lezer/Invoerder/Beheerder), `actief`, `laatst_gezien_op` | A-17, A-18 |
| `audit_log` | `tijdstip` (UTC), `gebruiker_id`, `actie` (`aanmaken`/`wijzigen`/`verwijderen`), `automatisch` (boolean: door de applicatie afgeleid), `entiteit_type`, `entiteit_id`, `entiteit_label`, `product_id` (null), `product_code` (tekst; blijft na verwijderen), `veld`, `oude_waarde`, `nieuwe_waarde`, `correlatie_id` (groepeert één gebruikershandeling) | FR-134; geen FK-cascade: records blijven na verwijderen van een product bestaan (A-21) |
| Referentietabellen | zie §8.1 | |

**Verwijderen van een product (FR-100).** De service-laag verwijdert in één transactie, in deze volgorde: veldstatussen van alle productobjecten → clusterleden en Server_pool-koppelingen → AG's, InnoDB Clusters, loadbalancers, Kubernetes-records → databases → endpoints, authenticatiemiddelen en portalen/API's → `isk_versie_pdf`, `isk_versie`, `isk` → `product_regelversie` → koppelingen `product_vm` en `product_file_share` → VM's en File Shares zonder resterende koppeling (FR-102), herberekening van de VM's die blijven (FR-103) → `product`. Daarna volgt de auditregel (FR-105). De databaseschema's gebruiken `ON DELETE CASCADE` alleen voor zuivere onderdelen van het product, nooit op `vm`, `file_share` of `audit_log`.

---

## 7. Afleidingsregels

### 7.1 Algemene regels voor afleiden, herberekenen en overschrijven

**AR-1 Moment van afleiden.** Na elke geslaagde wijziging van invoer binnen een product (het product zelf, een VM, database, portaal/API, enz.) voert de service-laag in dezelfde transactie `herbereken(product)` uit:

1. laad de regelset van het product (gepinde NC- en KT-versies) en de actuele niet-naamgevende referentiedata;
2. bereken met de domeinmodule (zuivere functies) alle afgeleide objecten en waarden;
3. maak afgeleide objecten aan of verwijder ze volgens FR-030, gematcht op hun afleidingssleutel (AR-9);
4. per afgeleid veld: status `automatisch` → kolom := afgeleide waarde; status `overschreven` → kolom blijft staan, `afgeleide_waarde` wordt bijgewerkt (basis voor VR-015);
5. schrijf auditregels met automatisch = ja voor gewijzigde kolommen en aangemaakte of verwijderde afgeleide objecten (FR-136).

Gedeelde VM's: wijzigt product X, of wordt het gekoppeld of ontkoppeld, dan worden Tenant en AD_domain van elke VM van X herberekend uit alle producten op die VM (A-06, DR-004).

**AR-2 Wat wordt herberekend bij welke wijziging.**

| Wijziging | Herberekend |
|-|-|
| Product_code | Alle endpoints, LB_VIP_naam, Database_naam, AG_naam, AG_listener_naam, Namespace, Endpoint_extern_koppelvlak (DR-011 t/m 015, 020, 026, 027, 033) |
| Kavel | Tenant_AP-voorselectie, Tenant_OT, Tenant van VM's, AD_domain, endpoints, Server_naam-voorstel (DR-002 t/m 005, 009, 011, 012) |
| Tenant_AP | Tenant_OT, Tenant van VM's, Type_LB (DR-003, 004, 017) |
| Kubernetes_cluster_OTA/_P | Kubernetes-records, URL_API_Server, Namespace (DR-031 t/m 033) |
| VM toegevoegd, gewijzigd, gekoppeld of ontkoppeld | Tier, Omgeving, OS, Tenant, AD_domain van die VM; loadbalancers en Server_pool; Cluster_members; Database_server-voorstellen (DR-004, 006 t/m 010, 015, 019, 024, 029) |
| Database toegevoegd, gewijzigd of verwijderd | Database_naam, Omgeving, Beheer, RDBMS_licentie, clusters met hun namen en leden (DR-020 t/m 030) |
| Portaal/API toegevoegd of gewijzigd | Endpoints en extern koppelvlak (DR-011 t/m 014) |
| URL in RD-03 gewijzigd door beheerder | URL_API_Server van alle niet-overschreven Kubernetes-records (DR-032, A-14) |
| Overige referentiedata gewijzigd | Niets automatisch; de actie "Herberekenen" (FR-029) is beschikbaar |
| Nieuwe NC/KT-versie door beheerder | Niets bij bestaande producten (FR-085) |

**AR-3 Overschrijven.** Wijzigt een gebruiker een afgeleid veld, dan krijgt het status `overschreven` en wordt `afgeleide_waarde_bij_overschrijving` gelijk aan de huidige afgeleide waarde. Is de ingevoerde waarde toevallig gelijk aan de afgeleide waarde, dan blijft de status toch `overschreven` (bewuste keuze; terugzetten is een aparte actie).

**AR-4 Terugzetten.** Status wordt `automatisch`, de kolom krijgt de actuele afgeleide waarde, en `afgeleide_waarde_bij_overschrijving` wordt leeg.

**AR-5 Melding gewijzigde afleiding.** Is de status `overschreven` en verschilt `afgeleide_waarde` van `afgeleide_waarde_bij_overschrijving`, dan geldt waarschuwing VR-015.

**AR-6 Ontbrekende invoer.** Kan een DR niet worden uitgevoerd omdat invoer ontbreekt, dan wordt een `automatisch` veld leeg (null) en toont de UI "Wacht op: {veld(en)}". Een `overschreven` veld blijft ongemoeid.

**AR-7 Hoofdlettergebruik.** Elke naamgevende DR past na het invullen van het sjabloon de hoofdletterinstelling van de conventie toe (FR-081). Beginwaarden: kleine letters voor NC-02, NC-03, NC-04 en NC-08; hoofdletters voor NC-01, NC-05, NC-06, NC-07, NC-09 en de korte AD-domeincode.

**AR-8 Domeinmodule.** Elke DR is een zuivere functie in `isk.domain` zonder afhankelijkheid van Flask of SQLAlchemy, met het DR-ID in de docstring (§13).

**AR-9 Afleidingssleutel (Q-13).** Elk afgeleid object (loadbalancer, AG, InnoDB Cluster, Kubernetes-record) krijgt bij aanmaken een interne, niet-zichtbare `afleidingssleutel` die de aanmaakvoorwaarde vastlegt: `LB:{omgeving}:{tier}`, `AG:db={database-id}`, `INNODB:{omgeving}`, `K8S:{omgeving}`. De herberekening (AR-1, FR-030) koppelt objecten op deze sleutel, niet op hun velden. Daardoor kan ook de Omgeving of Database van een cluster worden overschreven zonder dat de applicatie het object kwijtraakt of dubbel aanmaakt. De sleutel zelf is geen ISK-gegeven en verschijnt niet in UI of PDF.

**AR-10 Handmatige invoer gaat voor regels (Q-13, besluiten 1.4 en 1.5).** Handmatig moet alles ingevuld kunnen worden, zonder restricties; dat geldt voor alle invoer. Elk automatisch afgeleid veld en elk voorstel is overschrijfbaar, zonder uitzondering. Wijkt handmatige invoer (een overschrijving of een handmatig veld) af van een conventie of regel, dan is dat een bewuste keuze van de invoerder. Een handmatige waarde moet alleen technisch op te slaan zijn. Twee uitzonderingen (besluit 1.15): een verplicht veld moet een waarde hebben (FR-063) en de Tier moet bij de rol horen (VR-005). Schendt de handmatige waarde een naamgevings-, afleidings- of structuurregel (bijv. een AG in Test), dan wordt opslaan niet geweigerd: er volgt een waarschuwing. Afhankelijke afleidingen gebruiken de effectieve (dus ook de overschreven) waarde als invoer. Keuzelijsten tonen eerst de waarden die volgens de regels passen en daarna de overige, met een toelichting. Uitzondering: `OS_versie` toont alleen versies van het OS; wie een andere wil, overschrijft eerst het OS. Hetzelfde geldt voor `RDBMS_versie` en `RDBMS_licentie` bij het RDBMS (FR-056, besluit 1.6), en voor `Database_server` en `Cluster_members`: een server waar de database niet op mag staan, wordt niet getoond en geweigerd (VR-011, besluit 1.23). Ook `Server_pool` toont en accepteert alleen VM's die passen bij de Tier en Omgeving van de loadbalancer (DR-019, besluit 1.31). Wat een VM of database bepaalt, ligt na het opslaan vast en is dan niet meer te overschrijven (FR-040, FR-048, besluiten 1.13 en 1.26). Van een loadbalancer zijn alleen LB_VIP, Server_poort en Server_pool te wijzigen (FR-047, besluit 1.32). Fouten (niveau F) gelden verder alleen voor invoer die technisch niet op te slaan is:
- uniekheid (`Product_code`, `Server_naam`, `File_Share`, `Database_naam` binnen product en omgeving (VR-010), Database_suffix per OLTP-database met hetzelfde RDBMS (VR-009), één database per AG);
- een verwijzing naar iets dat niet bestaat of is gedeactiveerd: een waarde in een keuzelijst moet in de referentiedata staan (een beheerder kan haar toevoegen), en een database verwijst naar een cluster van hetzelfde product;
- lege sleutelvelden: Productnaam, Product_code, Kavel, Server_naam, File_Share en minstens één omgeving bij een File Share;
- tekst die langer is dan het veld (§6);
- een Product_code die niet in een webadres past: met een `/`, of gelijk aan `.`, `..` of `nieuw` (VR-001).

### 7.2 Afleidingsregels

Voorbeelden gaan uit van product `ada`, kavel Algemeen, `Tenant_AP` 10000083 VGA, tenzij anders vermeld.

#### DR-001 Product_code normaliseren
- **Invoer:** ingevoerde Product_code.
- **Uitvoer:** de invoer zonder voor- en naloopspaties, in kleine letters.
- **Voorbeeld:** `CISZa ` → `cisza`.
- **Ontbrekende invoer:** fout "Product_code is verplicht".
- **Overschrijving:** n.v.t. (normalisatie van invoer).
- **Herkomst:** v2 §3.2, B-5.

#### DR-002 Tenant_AP voorselecteren
- **Invoer:** Kavel; koppeltabel kavel↔tenant (alleen actieve tenants met soort ≠ O&T).
- **Uitvoer:** heeft de kavel precies één tenant, dan is dat `Tenant_AP` (status `automatisch`), ook na een kavelwissel. Bij meerdere tenants blijft `Tenant_AP` leeg en moet de gebruiker kiezen (FR-063).
- **Voorbeeld:** kavel OLAV → `Tenant_AP` = 10000141 OLAV. Kavel Actieve Donorregister → leeg (keuze tussen VGA en VWS).
- **Ontbrekende invoer:** geen kavel → leeg.
- **Overschrijving:** de gebruiker kiest een andere tenant; hoort die niet bij de kavel, dan waarschuwing VR-003; status `overschreven`. "Geen" wordt opgeslagen als leeg veld met status `overschreven`. Kiest de gebruiker de tenant die ook automatisch volgt, dan blijft de status `automatisch`. Bij een kavelwissel geldt FR-009.
- **Herkomst:** A-03 (uitwerking van "automatisch gaat voor handmatig"), B-10.

#### DR-003 Tenant_OT afleiden
- **Invoer:** `Tenant_AP` en de soort van die tenant (RD-02); de O&T-tenant (de enige actieve tenant met soort O&T).
- **Uitvoer:** soort Landingzone → `Tenant_OT` = de O&T-tenant (10000067). Soort Greenfield → `Tenant_OT` = `Tenant_AP`.
- **Voorbeelden:** 10000083 VGA → 10000067 O/T. 10000111 RAAC DAF 2022/DEZI → 10000111. 10000141 OLAV → 10000141.
- **Ontbrekende invoer:** `Tenant_AP` leeg → `Tenant_OT` leeg. `Tenant_AP` = "geen" → `Tenant_OT` = "geen".
- **Overschrijving:** toegestaan (selectie uit alle actieve tenants, of "geen"); daarna geen automatische aanpassing, wel de melding van VR-015 als `Tenant_AP` wijzigt.
- **Herkomst:** v2 §3.2, B-10.

#### DR-004 Tenant van een VM
- **Invoer:** Omgeving van de VM; `Tenant_AP` en `Tenant_OT` van alle producten op de VM.
- **Uitvoer:** omgeving O of T → `Tenant_OT`; A of P → `Tenant_AP`.
- **Voorbeeld:** `MS-WEBT-A01` bij `ada` → 10000067 O/T; `MS-WEBP-A01` → 10000083 VGA.
- **Ontbrekende invoer:** omgeving of producttenant onbekend → leeg.
- **Overschrijving:** toegestaan. 
- **Gedeelde VM:** een VM staat in precies één tenant, dus alle producten erop leveren dezelfde tenant op; een product zonder tenant telt niet mee. Verschillen ze toch, dan houdt de VM de tenant die zij had zolang minstens één product die oplevert (anders die van het langst gekoppelde product), met waarschuwing VR-019. De VM verhuist pas als alle producten de nieuwe tenant hebben.
- **Herkomst:** v2 §3.3, B-10, A-06, Q-07.

#### DR-005 Server_naam samenstellen
- **Invoer:** OS (keuze, anders uit de al ingevoerde naam), waaruit het platform volgt (het eerste platform in RD-10 met dat OS: Windows → `MS`, Ubuntu → `LX`), alias (uit de gekozen Tier, RD-06, DR-006), omgeving (keuze, anders uit de al ingevoerde naam, anders het tabblad waarin de VM wordt toegevoegd), volgnummer (handmatig), kavel-letter van de kavel van het product (KT-01), bestaande Server_namen; NC-01 uit de regelset.
- **Uitvoer:** `{PLATFORM}-{ALIAS}{OMGEVING}-{KAVEL}{VOLGNUMMER}` in hoofdletters, waarbij VOLGNUMMER het ingevoerde nummer is, aangevuld met voorloopnullen (`1` → `01`). Het nummer is vrij als de samengestelde naam nog niet bestaat, bij welk product dan ook; anders wordt opslaan geweigerd. Het formulier legt dat uit zonder foutmelding: is het een VM van een ander product, dan biedt het aan haar te koppelen; hoort zij al bij dit product, dan zegt het dat (FR-042, besluit 1.29). In beide gevallen noemt het het eerstvolgende vrije nummer. Alleen bij het toevoegen; daarna ligt de naam vast (FR-040).
- **Voorbeelden:** Windows, APP, P, Algemeen (A), 1 → `MS-APPP-A01`. Bestaat `MS-APPP-A01` al → geweigerd, met 02 als eerstvolgende vrije nummer. Ubuntu, DBS, A, ZorgTSP (UZI) (U), 01 → `LX-DBSA-U01`.
- **Ontbrekende invoer:** OS, Tier of volgnummer ontbreekt → geen naam, met de melding "Wacht op: …"; ontbreekt alleen het volgnummer, dan worden Tier, Tenant, AD_domain en de andere velden al wel ingevuld. Een volgnummer dat geen getal van 01 t/m 99 is → geweigerd. OS zonder platform in RD-10 → geen naam, met de melding "OS {os} heeft geen platform in de referentiedata". Kavel zonder kavel-letter → geen naam, met de melding "Kavel heeft geen kavel-letter".
- **Overschrijving:** de gebruiker mag een andere naam invoeren; VR-004 t/m VR-007 en VR-020 gelden. Volgnummer toont dan het nummer uit die naam (leeg als de naam niet ontleedbaar is) en is alleen-lezen; na het leegmaken van de naam is het weer te wijzigen (besluit 1.17). Status `overschreven`; een samengestelde naam krijgt `voorstel_overgenomen`. Een gekozen OS of Omgeving die ook uit de naam volgt, is geen overschrijving en blijft `automatisch`; een veld dat al overschreven was, blijft dat (AR-3).
- **Herkomst:** B-3, v2 §3.3, NC-01, besluiten 1.7 en 1.8.

#### DR-006 Tier uit Server_naam
- **Invoer:** ALIAS-deel van `Server_naam` (ontleed volgens NC-01); RD-06 (alias → Tier).
- **Uitvoer:** de Tier bij de alias.
- **Voorbeelden:** `MS-WEBP-A01` → FE; `MS-APPA-A01` → BE; `LX-DBSP-K01` → DB; `MS-DBET-A01` → Reporting; `MS-BATP-A01` → Batch.
- **Ontbrekende invoer:** naam niet ontleedbaar, of alias niet in RD-06 (bijv. een nieuwe alias die nog niet in RD-06 staat) → Tier leeg + waarschuwing VR-005; de gebruiker kiest de Tier handmatig (status `overschreven`).
- **Omgekeerd:** bij een nieuwe VM kiest de gebruiker de Tier en volgt de rol voor DR-005 daaruit: FE → WEB, BE → APP, DB → DBS, Reporting → DBE, Batch → BAT. Rol is geen invoerveld (besluit 1.16). Een getypte Server_naam met een bekende rol bepaalt de Tier. Een Tier zonder rol in RD-06 geeft geen naam, met de melding "Tier {tier} heeft geen rol in de referentiedata".
- **Overschrijving:** alleen als RD-06 geen Tier bij de rol heeft; anders weigert VR-005 een afwijkende Tier.
- **Herkomst:** B-3, v2 §3.3, RD-06.

#### DR-007 Omgeving (en platform, alias) uit Server_naam
- **Invoer:** `Server_naam`.
- **Uitvoer:** OMGEVING-deel `O` → Ontwikkel, `T` → Test, `A` → Acceptatie, `P` → Productie. Daarnaast worden de systeemvelden `platform` en `alias` gevuld.
- **Voorbeelden:** `MS-APPP-A01` → P; `MS-WEBT-A01` → T; `MS-WEBO-A01` → O.
- **Ontbrekende invoer:** omgevingsdeel niet herkenbaar (afwijkende naam) → de op het formulier gekozen omgeving geldt, standaard die van het tabblad waarin de VM werd toegevoegd (status `overschreven`) + waarschuwing VR-004.
- **Overschrijving:** toegestaan; wijkt de gekozen omgeving af van de letter in de naam, dan waarschuwing VR-004.
- **Herkomst:** B-3, v2 §3.3. `B`, `OTA` en DEVO-namen geven waarschuwing VR-020; levert de naam geen omgeving op (`MS-APPB-A01`, `MS-DEVO-001`), dan geldt de gekozen omgeving; een VM heeft precies één omgeving (Q-01: volg v2).

#### DR-008 OS uit platform
- **Invoer:** PLATFORM-deel van `Server_naam`; platformlijst (platform → OS).
- **Uitvoer:** `MS` → Windows, `LX` → Ubuntu. Een onbekend platform of een platform zonder OS-koppeling → leeg (A-05).
- **Voorbeeld:** `LX-DBSA-K01` → Ubuntu.
- **Ontbrekende invoer:** leeg; de gebruiker kiest het OS handmatig.
- **Overschrijving:** toegestaan; past het OS dan niet bij het platform, dan waarschuwing VR-006.
- **Herkomst:** v2 §3.3 (Q-02: volg v2; de controle uit B-3 geldt alleen na overschrijven, VR-006).

#### DR-009 Domein en AD_domain
- **Invoer:** kavel van elk product op de VM (verschillen de domeinen, dan geldt dezelfde regel als bij DR-004), omgeving van de VM of het object; KT-02 (kavel → domeingroep) en KT-03 (domeingroep + omgeving → domein) uit de regelset.
- **Uitvoer:** `domein(kavel, omgeving)` = het FQDN uit KT-03. `AD_domain` = dat FQDN (besluit 1.18). Voor O en T van Landingzone-producten telt de kavel van het product, niet kavel O&T (B-10).
- **Voorbeelden:** Algemeen + A → `msa.mhscibg.nl`. Algemeen + O → `mso.mhsrijk.nl`. ZorgTSP (UZI) + T → `uzit.mhscibg.nl`. OLAV + P → `msp.mhscibg.nl` (correctie op de template, B-4).
- **Ontbrekende invoer:** geen domein in KT-03 voor de combinatie → leeg + bevinding Onvolledig "Geen domein voor kavel {k} en omgeving {o}".
- **Overschrijving:** toegestaan.
- **Herkomst:** B-4, v2 RD-04.

#### DR-010 Tier_block_storage
- **Invoer:** de standaardwaarde van keuzelijst `tier_block_storage`.
- **Uitvoer:** `Tier1`.
- **Voorbeeld:** nieuwe VM → Tier1.
- **Ontbrekende invoer:** n.v.t.
- **Overschrijving:** Tier2 of Tier3 kiezen.
- **Herkomst:** v2 §3.3.

#### DR-011 Endpoint_FE
- **Invoer:** Product_code, endpoint-segment van de context (KT-04), Type, het kenmerk "alleen backend" van de context, omgeving, domein (DR-009 met de kavel van het product); NC-02 uit de regelset.
- **Uitvoer:** alleen als Type = Portaal en de context geen backend-context is: O/T → `{product_code}-web-{context}-dev.{domein}`, A/P → `{product_code}-web-{context}.{domein}`, in kleine letters. Anders leeg.
- **Voorbeeld (ada, Klant):** O `ada-web-klant-dev.mso.mhsrijk.nl`; T `ada-web-klant-dev.mst.mhsrijk.nl`; A `ada-web-klant.msa.mhscibg.nl`; P `ada-web-klant.msp.mhscibg.nl`. UZI-product `zts`, context Beheer, A → `zts-web-beheer.uzia.mhscibg.nl`.
- **Ontbrekende invoer:** domein of context ontbreekt → leeg + "Wacht op".
- **Overschrijving:** toegestaan. Bij RestAPI/SoapService en backend-contexten wordt niets afgeleid; handmatig invullen mag en geeft waarschuwing VR-024 (FR-053).
- **Herkomst:** B-5, v2 NC-02. De template-fouten (verkeerd domein in A, ontbrekend `-dev`, conceptformule in de kolommen L t/m Z) worden niet overgenomen.

#### DR-012 Endpoint_BE
- **Invoer:** Product_code, endpoint-segment (KT-04), omgeving, domein; NC-03.
- **Uitvoer:** `{product_code}-app-{context}.{domein}` in kleine letters, voor alle vier de omgevingen, alle Types en alle contexten.
- **Voorbeelden:** ada/Klant/P → `ada-app-klant.msp.mhscibg.nl`; ada/Systeem Zoek/P → `ada-app-systeemzoek.msp.mhscibg.nl`; ada/Ketenpartner/O → `ada-app-ketenpartner.mso.mhsrijk.nl`.
- **Ontbrekende invoer:** zoals DR-011.
- **Overschrijving:** toegestaan.
- **Herkomst:** B-5, v2 NC-03.

#### DR-013 Endpoint_extern_koppelvlak (standaardcontexten)
- **Invoer:** Product_code, endpoint-segment (KT-04), omgeving; context is geen backend-context; NC-08 (standaardvarianten per omgeving, eventueel een contextvariant).
- **Uitvoer:** O `ontwikkel.{context}.{product_code}.cibg.nl`; T `test.{context}.{product_code}.cibg.nl`; A `acceptatie.{context}.{product_code}.cibg.nl`; P `{context}.{product_code}.cibg.nl`; kleine letters. Heeft NC-08 een contextspecifieke variant voor deze context (FR-087), dan gaat die voor.
- **Voorbeeld (ada, Beheer):** `ontwikkel.beheer.ada.cibg.nl`, `test.beheer.ada.cibg.nl`, `acceptatie.beheer.ada.cibg.nl`, `beheer.ada.cibg.nl`. Ketenpartner, P → `ketenpartner.ada.cibg.nl`.
- **Ontbrekende invoer:** context of Product_code ontbreekt → leeg.
- **Overschrijving:** toegestaan, per omgeving.
- **Herkomst:** B-6, v2 NC-08.

#### DR-014 Endpoint_extern_koppelvlak (backend-contexten)
- **Invoer:** Product_code; context is een backend-context; NC-08 (contextvarianten).
- **Uitvoer:** één waarde op portaal/API-niveau: Systeem Zoek → `api.{product_code}.nl/zoeken`; Levering → `api.{product_code}.nl/data`; Verwerking → `api.{product_code}.nl/leveren`; kleine letters. De velden per omgeving blijven leeg.
- **Voorbeelden:** ada → `api.ada.nl/zoeken`, `api.ada.nl/data`, `api.ada.nl/leveren`. Levering → `/data` en Verwerking → `/leveren` zijn bewust zo vastgesteld en mogen niet worden "gecorrigeerd".
- **Ontbrekende invoer:** leeg.
- **Overschrijving:** toegestaan.
- **Herkomst:** B-6, v2 RD-05, NC-08.

#### DR-015 Loadbalancer aanmaken en LB_VIP_naam
- **Invoer:** VM's gekoppeld aan het product, met hun Tier en Omgeving; Product_code; NC-04.
- **Uitvoer:** voor elke combinatie omgeving ∈ {A, P} en tier ∈ {FE, BE} waarvoor ≥ 1 gekoppelde VM bestaat, één loadbalancer met `LB_VIP_naam` = `{product_code}-{acceptatie|productie}-{fe|be}` (kleine letters). Geen loadbalancer in O en T, en geen voor Tier DB, Reporting of Batch. Verdwijnt de laatste VM, dan geldt FR-030.
- **Voorbeeld:** ada met `MS-WEBP-A01`, `MS-WEBP-A02` en `MS-APPP-A01` → `ada-productie-fe` en `ada-productie-be`. `MS-WEBT-A01` levert niets op.
- **Ontbrekende invoer:** geen VM's → geen loadbalancers.
- **Overschrijving:** niet mogelijk; de naam ligt vast (FR-047, besluit 1.32). Een nieuwe Product_code werkt wel door.
- **Herkomst:** v2 §3.5, B-8, NC-04. Hosting op Kubernetes leidt niet tot loadbalancers: het Kubernetes-cluster heeft daarvoor een Ingress- of Gateway-resource, die niet in de ISK wordt vastgelegd (Q-05).

#### DR-016 Tier en Omgeving van een loadbalancer
- **Invoer:** `LB_VIP_naam`.
- **Uitvoer:** laatste deel `fe` → FE, `be` → BE; deel `acceptatie` → A, `productie` → P. De ontleding gebruikt het omgekeerde NC-04-sjabloon uit de regelset.
- **Voorbeeld:** `ada-acceptatie-be` → Tier BE, Omgeving A.
- **Ontbrekende invoer:** naam niet ontleedbaar → Tier en Omgeving houden de waarden waarmee de loadbalancer is aangemaakt (DR-015).
- **Overschrijving:** niet mogelijk; Tier en Omgeving liggen vast (FR-047, besluit 1.32).
- **Herkomst:** v2 §3.5, B-2.

#### DR-017 Type_LB
- **Invoer:** `Tenant_AP` van het product en de soort van die tenant; keuzelijst `type_lb`, waarin elke Edge-waarde aan een tenant is gekoppeld.
- **Uitvoer:** `Tenant_AP` = 10000111 → "Edge tenant DEZI(10000111)"; `Tenant_AP` = 10000141 → "Edge tenant OLAV(10000141)"; anders "F5". Technisch: Greenfield-tenant → de `type_lb`-waarde die aan die tenant is gekoppeld; overige tenants → de waarde met code `F5`.
- **Voorbeelden:** VGA → F5; RAAC DAF 2022/DEZI → Edge tenant DEZI(10000111); OLAV → Edge tenant OLAV(10000141).
- **Ontbrekende invoer:** `Tenant_AP` leeg → leeg. Greenfield-tenant zonder gekoppelde Edge-waarde → leeg + bevinding Onvolledig.
- **Overschrijving:** niet mogelijk; Type_LB ligt vast (FR-047, besluit 1.32) en volgt Tenant_AP.
- **Herkomst:** B-8, v2 §3.5.

#### DR-018 Beheer en Server_poort van een loadbalancer
- **Invoer:** standaardwaarden.
- **Uitvoer:** Beheer = Managed; Server_poort = 443.
- **Voorbeeld:** nieuwe loadbalancer → Managed, 443.
- **Overschrijving:** Server_poort 80 kiezen. Beheer ligt vast (FR-047, besluit 1.32).
- **Herkomst:** v2 §3.5.

#### DR-019 Server_pool
- **Invoer:** Tier en Omgeving van de loadbalancer; VM's gekoppeld aan het product.
- **Uitvoer:** alle gekoppelde VM's met dezelfde Tier en Omgeving, gesorteerd op Server_naam.
- **Voorbeeld:** `ada-productie-fe` → [`MS-WEBP-A01`, `MS-WEBP-A02`].
- **Ontbrekende invoer:** geen passende VM's → lege lijst + VR-017 (meestal verdwijnt de loadbalancer dan, FR-030).
- **Overschrijving:** de gebruiker stelt de lijst zelf samen uit VM's van het product met dezelfde Tier en Omgeving. Een VM die niet past, wordt niet getoond en geweigerd (besluit 1.31); status `overschreven`; nieuwe VM's worden dan niet meer automatisch toegevoegd (melding VR-015).
- **Herkomst:** v2 §3.5.

#### DR-020 Database_naam
- **Invoer:** Product_code, Database_rol, Database_suffix, omgeving van het record; NC-05.
- **Uitvoer:** OLTP: zonder suffix `{PRODUCT_CODE}_{OMG}`, met suffix `{PRODUCT_CODE}_{SUFFIX}_{OMG}`. Rapportage: zonder suffix `{PRODUCT_CODE}_REPORTING_{OMG}`, met suffix `{PRODUCT_CODE}_REPORTING_{SUFFIX}_{OMG}` (besluit 1.24). Met OMG: O → `DEV`, T → `TST`, A → `ACC`, P → `PRD`; hoofdletters.
- **Voorbeelden:** ada, P → `ADA_PRD`; ada, OLTP met suffix REPORT, T → `ADA_REPORT_TST`; ada, Rapportage, P → `ADA_REPORTING_PRD`; ada, Rapportage met suffix LOG, A → `ADA_REPORTING_LOG_ACC`.
- **Ontbrekende invoer:** Product_code ontbreekt → leeg.
- **Overschrijving:** toegestaan bij het toevoegen, per omgeving; daarna ligt de naam vast (FR-048). Afwijking van NC-05 → waarschuwing VR-023; uniekheid (VR-010, Fout) blijft gelden.
- **Herkomst:** B-9, v2 NC-05.

#### DR-021 Omgeving van een database
- **Invoer:** de omgeving waarin het record is aangemaakt; het laatste deel van `Database_naam`.
- **Uitvoer:** bij aanmaken krijgt elke omgeving een eigen record (A-11). Wordt `Database_naam` overschreven en eindigt die op `_DEV`, `_TST`, `_ACC` of `_PRD`, dan volgt Omgeving uit dat deel (`DEV` → O, `TST` → T, `ACC` → A, `PRD` → P), mits dat dezelfde omgeving is; anders waarschuwing VR-021.
- **Voorbeeld:** overschreven naam `ADA_LEGACY_ACC` in A → A (geen bevinding). `ADA_OUD` → omgeving blijft A + VR-021.
- **Ontbrekende invoer:** zie voorbeeld.
- **Overschrijving:** niet mogelijk; de omgeving ligt vast (FR-048, besluit 1.26).
- **Herkomst:** v2 §3.6, B-9, A-11.

#### DR-022 Beheer van een database
- **Invoer:** standaardwaarde.
- **Uitvoer:** Unmanaged.
- **Overschrijving:** Managed kiezen.
- **Herkomst:** v2 §3.6.

#### DR-023 RDBMS_licentie
- **Invoer:** RDBMS; RD-08 (licenties per RDBMS, met standaardlicentie).
- **Uitvoer:** de standaardlicentie bij het RDBMS: MSSQL → Standard; MySQL → Standaard.
- **Voorbeeld:** RDBMS MySQL → Standaard.
- **Ontbrekende invoer:** RDBMS leeg → leeg.
- **Overschrijving:** een andere licentie uit RD-08 voor dat RDBMS. Voor MSSQL met een andere licentie dan Standard verschijnt de waarschuwing "MSSQL gebruikt altijd Standard; de regel één database per AG blijft gelden".
- **Herkomst:** B-9, v2 §3.6.

#### DR-024 Database_server-voorstel
- **Invoer:** omgeving en Database_rol van de database, RDBMS, VM's gekoppeld aan het product.
- **Uitvoer:** van toepassing als omgeving ∈ {O, T} of Database_rol = Rapportage. Kandidaten: VM's van het product in dezelfde omgeving, met OS passend bij het RDBMS (MSSQL → Windows, MySQL → Ubuntu) en alias `DBS` (OLTP) of `DBE` (Rapportage). Precies één kandidaat → die VM wordt automatisch ingevuld (FR-023). Meerdere → keuzelijst met de kandidaten, zonder voorselectie. Geen → geen voorstel; een nieuwe database is dan niet op te slaan zolang er geen server is gekozen (besluit 1.21), een opgeslagen database krijgt een bevinding Onvolledig.
- **Voorbeelden:** `ADA_TST` (MSSQL, OLTP) met VM `MS-DBST-A01` → voorstel `MS-DBST-A01`. `ADA_REPORTING_PRD` (MSSQL, Rapportage) met VM `MS-DBEP-A01` → voorstel `MS-DBEP-A01`.
- **Overschrijving:** de gebruiker kiest een andere VM die past op omgeving, OS en alias. Bij het wijzigen mag dat ook een VM van een ander product zijn (waarschuwing VR-011). Een VM die niet past, wordt niet getoond (besluit 1.23).
- **Herkomst:** B-9, v2 §3.6.

#### DR-025 Cluster van een database (en aanmaak van AG en InnoDB Cluster)
- **Invoer:** omgeving, Database_rol en RDBMS van elke database van het product.
- **Uitvoer:**
  - MSSQL + OLTP + omgeving ∈ {A, P} → precies één eigen AG met `Database` = deze database; `Cluster` = die AG.
  - MySQL + OLTP + omgeving ∈ {A, P} → het InnoDB Cluster van het product in die omgeving (aangemaakt als het nog niet bestaat); `Cluster` = dat cluster.
  - Anders → geen cluster (Database_server geldt, DR-024).
  - Een AG zonder database of een InnoDB Cluster zonder databases wordt verwijderd volgens FR-030.
- **Voorbeelden:** `ADA_PRD` (MSSQL, OLTP) → AG `ADA_AG` in P. `KVL_ACC` en `KVL_LOG_ACC` (MySQL, OLTP) → één InnoDB Cluster in A met beide databases. `ADA_REPORTING_PRD` (Rapportage) → geen cluster.
- **Overschrijving:** toegestaan (Q-13): de gebruiker kiest elk cluster (AG of InnoDB Cluster) van hetzelfde product. Een cluster in een andere omgeving, van het verkeerde type of voor een Rapportage-database geeft waarschuwing VR-012. `Cluster` leegmaken kan ook en geeft de bevinding Onvolledig "OLTP-database in A/P zonder cluster". Een cluster van een ander product kiezen kan niet (formeel ongeldig: clusters horen bij één product).
- **Herkomst:** B-9, v2 §3.6 t/m §3.8.

#### DR-026 AG_naam
- **Invoer:** Product_code; Database_suffix van de database van de AG; NC-06.
- **Uitvoer:** zonder suffix `{PRODUCT_CODE}_AG`, met suffix `{PRODUCT_CODE}_{SUFFIX}_AG`; hoofdletters.
- **Voorbeelden:** `ADA_AG`, `ADA_REPORT_AG`. A en P hebben dezelfde AG_naam; het zijn verschillende records in verschillende omgevingen.
- **Overschrijving:** toegestaan; afwijking → waarschuwing VR-023.
- **Herkomst:** B-9, v2 NC-06.

#### DR-027 AG_listener_naam
- **Invoer:** Product_code, Database_suffix, omgeving van de AG; NC-07.
- **Uitvoer:** A → `{PRODUCT_CODE}[_{SUFFIX}]_AGLA`; P → `{PRODUCT_CODE}[_{SUFFIX}]_AGLP`; hoofdletters.
- **Voorbeelden:** `ADA_AGLA`, `ADA_AGLP`, `ADA_REPORT_AGLP`.
- **Overschrijving:** toegestaan; afwijking → waarschuwing VR-023.
- **Herkomst:** B-9, v2 NC-07.

#### DR-028 Omgeving, Database en AG_listener_poort van een AG
- **Invoer:** de database waarvoor de AG is aangemaakt; standaardpoort (referentiedata, beginwaarde 1433).
- **Uitvoer:** Omgeving = omgeving van de database; Database = die database; AG_listener_poort = 1433.
- **Overschrijving:** alle drie toegestaan (Q-13). De AG blijft via haar afleidingssleutel (AR-9) gekoppeld aan de database waarvoor ze is aangemaakt; verdwijnt die database of de aanmaakvoorwaarde, dan geldt FR-030. Een overschreven Omgeving (O/T) of een Database die niet MSSQL/OLTP is of in een andere omgeving staat, geeft waarschuwing VR-012. Een niet-overschreven `AG_listener_naam` volgt de effectieve Omgeving (geen NC-07-variant voor O/T → leeg + bevinding Onvolledig).
- **Herkomst:** v2 §3.7.

> **Alles overschrijfbaar (Q-13, A-37).** Ook de velden die bepalen om welk object het gaat (Omgeving en Database van een AG, Omgeving en Databases van een InnoDB Cluster en Omgeving van een Kubernetes-record) zijn overschrijfbaar. De Omgeving van een database ligt vast (DR-021, FR-048), net als Omgeving en Tier van een loadbalancer (DR-016, FR-047). De identiteit van een afgeleid object ligt vast in de interne afleidingssleutel (AR-9); regelschendingen door overschrijven geven een waarschuwing (AR-10).

#### DR-029 Cluster_members (AG en InnoDB Cluster)
- **Invoer:** omgeving van het cluster; VM's gekoppeld aan het product, met Tier, OS en Omgeving.
- **Uitvoer:** AG: alle VM's van het product met `DBS` in de Server_naam, OS = Windows en dezelfde omgeving. InnoDB Cluster: idem met OS = Ubuntu. Gesorteerd op Server_naam. Alle AG's van een product in één omgeving krijgen dezelfde leden.
- **Voorbeelden:** `ADA_AG` (P) met `MS-DBSP-A01` en `MS-DBSP-A02` → beide. InnoDB Cluster (A) van `kvl` met `LX-DBSA-K01` t/m `LX-DBSA-K03` → alle drie.
- **Ontbrekende invoer:** geen passende VM's → lege lijst + VR-013.
- **Overschrijving:** de gebruiker stelt de lijst zelf samen (uit diezelfde passende VM's), ook al bij het toevoegen van een database; status `overschreven`. Een InnoDB Cluster wordt gedeeld: de keuze geldt dan voor alle databases erin.
- **Herkomst:** B-9, v2 §3.7, §3.8.

#### DR-030 Omgeving en Databases van een InnoDB Cluster
- **Invoer:** MySQL OLTP-databases van het product per omgeving ∈ {A, P}.
- **Uitvoer:** Omgeving = die omgeving; Databases = alle MySQL OLTP-databases van het product in die omgeving.
- **Voorbeeld:** `KVL_ACC` en `KVL_LOG_ACC` → InnoDB Cluster A met [`KVL_ACC`, `KVL_LOG_ACC`].
- **Overschrijving:** toegestaan (Q-13). Omgeving: zie DR-028 (analoog). Databases: de gebruiker stelt de lijst zelf samen uit databases van het product; dit wordt opgeslagen als overschrijving van het veld `Cluster` van elke toegevoegde of verwijderde database (één gegeven, twee weergaven). Niet-MySQL/OLTP-databases of databases uit een andere omgeving geven waarschuwing VR-012.
- **Herkomst:** v2 §3.8.

#### DR-031 Kubernetes-records en Kubernetes_cluster
- **Invoer:** `Kubernetes_cluster_OTA` en `Kubernetes_cluster_P` van het product.
- **Uitvoer:** `_OTA` gevuld → records voor O, T en A met `Kubernetes_cluster` = `_OTA`; `_P` gevuld → een record voor P met `Kubernetes_cluster` = `_P`. Omgeving = de omgeving van het record.
- **Voorbeeld:** MCP OTA + MCP Prod → 4 records; alleen MCP Prod → 1 record (P).
- **Ontbrekende invoer:** beide leeg → geen records (bestaande records: FR-030).
- **Overschrijving:** `Kubernetes_cluster` en Omgeving zijn per record overschrijfbaar (Q-13). Het record blijft via zijn afleidingssleutel (AR-9) gekoppeld; Namespace en URL_API_Server volgen de effectieve waarden. Een cluster dat de omgeving niet bedient, of twee records met dezelfde omgeving, geeft een waarschuwing.
- **Herkomst:** v2 §3.9, B-7.

#### DR-032 URL_API_Server
- **Invoer:** `Kubernetes_cluster` van het record; RD-03 (`url_api_server`, `is_placeholder`).
- **Uitvoer:** de URL van het cluster. Is die een placeholder, dan krijgt de waarde de markering "nog niet bekend" (VR-014). Wijzigt een beheerder de URL in RD-03, dan worden alle niet-overschreven records direct bijgewerkt (A-14).
- **Voorbeeld:** MCP OTA → `https://mcp-ota.placeholder.invalid:6443` (placeholder); MCP Prod → `https://mcp-prod.placeholder.invalid:6443` (placeholder).
- **Overschrijving:** toegestaan.
- **Herkomst:** B-7, v2 §3.9, RD-03.

#### DR-033 Namespace
- **Invoer:** Product_code, omgeving van het record; NC-09.
- **Uitvoer:** `NS-{PRODUCT_CODE}-{O|T|A|P}`, hoofdletters.
- **Voorbeelden:** `NS-ADA-O`, `NS-ADA-P`.
- **Overschrijving:** toegestaan; afwijking → waarschuwing VR-023.
- **Herkomst:** v2 NC-09.

### 7.3 Validatieregels

Niveaus: **F** = Fout (technisch niet op te slaan), **O** = Onvolledig (blokkeert definitief publiceren), **W** = Waarschuwing.

**Principe (besluit 1.5).** Handmatig moet alles ingevuld kunnen worden. Een validatieregel blokkeert handmatige invoer nooit omdat die afwijkt van een conventie of regel; dat geeft een waarschuwing. Niveau F is beperkt tot lege verplichte velden (VR-016), een Tier die niet bij de rol past (VR-005) en invoer die technisch niet op te slaan is (AR-10).

| ID | Regel | Niveau | Melding | Herkomst |
|-|-|-|-|-|
| VR-001 | Product_code (na DR-001) voldoet aan `^[a-z][a-z0-9]{1,14}$` (W). Hij is gevuld, uniek, maximaal 15 tekens en bruikbaar in een webadres (F). | W / F | "Product_code wijkt af van het formaat: 2 tot 15 tekens, beginnend met een letter, met alleen letters en cijfers." / "Product_code `{x}` is al in gebruik." / "Product_code `{x}` is niet bruikbaar in een webadres." | v2, A-02 |
| VR-002 | Kavel is een actieve productkavel (W). Kavel is gevuld en bestaat (F). | W / F | "Kavel {k} is geen productkavel." / "Kavel {k} bestaat niet." | B-4, B-10 |
| VR-003 | Tenant_AP is gekoppeld aan de kavel van het product en is niet van soort O&T (W). De tenant bestaat (F). | W / F | "Tenant {t} hoort niet bij kavel {k}." / "Tenant {t} bestaat niet." | B-10 |
| VR-004 | Server_naam voldoet aan de NC-01-validatieregel uit de regelset: standaardpatroon `^(MS\|LX)-([A-Z]{3})(O\|T\|A\|P)-([A-Z])(\d{2})$` of een uitzondering uit de validatieregel (beginwaarde: geen). Een afwijkende naam is toegestaan. Ook: omgevingsletter in de naam ≠ gekozen omgeving. | W | "Server_naam {n} wijkt af van de servernaamconventie (bijv. MS-APPP-A01)." / "Omgevingsletter {x} in de naam past niet bij omgeving {o}." | B-3, NC-01 |
| VR-005 | De alias in Server_naam heeft een Tier-koppeling in RD-06, en de Tier van de VM is die van de alias. | F bij een nieuwe VM met een afwijkende Tier; W bij een opgeslagen VM of een alias zonder Tier | "Alias {a} heeft geen Tier-koppeling; kies de Tier handmatig." of "Tier {t} past niet bij rol {a}; daar hoort {x} bij." | B-3, besluit 1.15 |
| VR-006 | OS past bij het platform (`MS` ↔ Windows, `LX` ↔ Ubuntu). | W | "Platform {p} past niet bij OS {os}." | B-3 |
| VR-007 | De kavel-letter in Server_naam is gelijk aan de kavel-letter van de kavel van minstens één product op de VM (KT-01). | W | "Kavel-letter {x} past niet bij kavel {k} (verwacht {y})." | B-3, RD-01 |
| VR-008 | Bij een backend-context is Type RestAPI of SoapService. | W | "Context {c} wordt normaal alleen door een backend geïmplementeerd (RestAPI of SoapService)." | B-5, besluit 1.4 |
| VR-009 | Database_suffix voldoet aan `^[A-Z0-9]{1,20}$` (invoer wordt naar hoofdletters genormaliseerd). Bij het toevoegen heeft elke OLTP-database met hetzelfde RDBMS binnen het product een eigen suffix; één ervan mag zonder (besluit 1.27). | W; F als het suffix, of het ontbreken ervan, al in gebruik is | "Database_suffix bevat bij voorkeur alleen letters en cijfers (maximaal 20)." / "Er is al een OLTP-database zonder Database_suffix. Vul een Database_suffix in." | B-9, A-12, besluit 1.4, 1.27 |
| VR-010 | Database_naam is uniek binnen product en omgeving. | F | "Database_naam {n} bestaat al in {omgeving}." | B-9, besluit 1.4 |
| VR-011 | Database_server is een VM van het product, in dezelfde omgeving, met een OS passend bij het RDBMS en alias DBS (OLTP) of DBE (Rapportage). | F bij het kiezen van een server met een andere omgeving, OS of alias; W bij een ander product of een opgeslagen server | "Server {s} hoort niet bij dit product." / "Server {s} staat in {omgeving x}, de database in {omgeving y}." / "Server {s} past niet bij {RDBMS}/{rol} (verwacht alias {a} en OS {os})." | B-9, AR-10 |
| VR-012 | Clusters staan alleen in A en P; clusters alleen voor OLTP; MSSQL alleen in een AG, MySQL alleen in een InnoDB Cluster; een database hoort bij een cluster in dezelfde omgeving. Voor loadbalancers is geen controle nodig: hun Tier en Omgeving liggen vast (FR-047). De applicatie schendt dit zelf nooit; een schending kan alleen ontstaan door overschrijven. | W | "{object}: {regel} (handmatig overschreven)." bijv. "AG ADA_AG staat in Test; clusters horen alleen in Acceptatie en Productie (handmatig overschreven)." | B-9, B-8, AR-10 |
| VR-013 | Een cluster heeft ten minste 2 Cluster_members. | W bij 1 lid, O bij 0 leden | "Cluster {c} heeft {n} databaseserver(s); hoge beschikbaarheid vraagt er minstens 2." | A-10 |
| VR-014 | De waarde is een placeholder (RD-03 `is_placeholder`). | W | "URL_API_Server is nog niet bekend (placeholder)." | B-7 |
| VR-015 | Een overschreven waarde, terwijl de afgeleide waarde sinds de overschrijving is veranderd. | W | "De afgeleide waarde zou nu {x} zijn (overschreven waarde: {y})." | P |
| VR-016 | De verplichte velden (FR-063) zijn gevuld. | F bij opslaan; O bij al opgeslagen gegevens | "{veld} is verplicht." of "{veld} ontbreekt." | v2, A-16, besluit 1.15 |
| VR-017 | Een loadbalancer heeft een lege Server_pool. | W | "Loadbalancer {n} heeft geen servers in de pool." | v2 §3.5 |
| VR-018 | Een afgeleid object waarvan de aanmaakvoorwaarde niet meer geldt, maar dat handmatige gegevens bevat. | W | "{object} is volgens de regels niet meer van toepassing, maar bevat handmatige gegevens. Verwijder het of laat het bewust staan." | FR-030 |
| VR-019 | Een VM en alle producten erop staan in dezelfde tenant: voor een VM in O of T de Tenant_OT van elk product, voor A en P de Tenant_AP. Een product zonder tenant telt niet mee. | W | "De VM staat in tenant {tenant}, maar product {product} in {tenant}, …. Een VM en de producten erop horen in dezelfde tenant." | Q-07, besluit 1.12, 1.13 |
| VR-020 | Het omgevingsdeel van Server_naam staat in de lijst omgevingen buiten de ISK van de NC-01-validatieregel (beginwaarden `B` en `OTA`), of de naam valt onder een naampatroon buiten de ISK (beginwaarde DEVO: `^MS-DEVO-(\d{3}\|U\d{2})$`). De VM wordt opgeslagen (besluit 1.5). | W | `B`: "Servers in het beheerdomein (omgevingsletter B) vallen buiten de ISK." `OTA`: "Servers met omgevingsdeel OTA horen normaal niet bij een product." DEVO: "DEVO-machines (ontwikkelwerkplekken) horen niet in een ISK." | B-3, v2 §3.3, Q-01, Q-10, Q-14 |
| VR-021 | Een overschreven Database_naam eindigt niet op `_DEV`, `_TST`, `_ACC` of `_PRD`, of het einde past niet bij de omgeving van de database. | W | "Database_naam {n}: de omgeving is niet uit de naam af te leiden of past niet bij {omgeving}." | v2 §3.6 |
| VR-022 | Authenticatiemiddel "Geen" wordt niet gecombineerd met andere authenticatiemiddelen. | W | "'Geen' is gekozen samen met andere authenticatiemiddelen." | A-40, besluit 1.4 |
| VR-023 | Een overschreven gegenereerde naam (Database_naam, AG_naam, AG_listener_naam, Namespace) wijkt af van de conventie in de regelset. | W | "{veld} {n} wijkt af van {NC-xx} (verwacht {v})." | P, besluit 1.4 (voorheen VR-010b) |
| VR-024 | Endpoint_FE is handmatig gevuld bij Type RestAPI/SoapService of bij een backend-context. | W | "Endpoint_FE is ingevuld, terwijl {Type/context} normaal geen frontend heeft." | B-5, besluit 1.4 |
| VR-025 | OS_versie hoort bij het OS van de VM (RD-07). | W | "OS_versie {v} hoort niet bij OS {os}." | v2 §3.3, besluit 1.5 |


---

## 8. Referentiedata en koppeltabellen

Alle keuzelijsten en koppeltabellen staan in de database en worden geseed met de onderstaande beginwaarden (FR-093). Er zijn twee soorten:

- **Referentielijsten (§8.1)**: niet-naamgevend. Wijzigingen gelden direct voor alle producten in keuzelijsten en veranderen geen bestaande waarden (FR-090). Elke waarde heeft minimaal `code` (stabiel, door logica gebruikt), `label` (weergave), `volgorde`, `actief`, en waar nodig `systeemwaarde` (FR-091).
- **Naamgevende koppeltabellen (§8.2, KT-xx)** en **naamgevingsconventies (§8.3, NC-xx)**: geversioneerd en per product vastgelegd in de regelset (FR-085).

RD-01 t/m RD-09 komen uit `ISK_data_v2.md` §4. RD-10 t/m RD-12 zijn aanvullingen van dit PRD (A-31), nodig om "alle keuzelijsten als referentiedata" waar te maken; hun waarden komen uit v2 §3 (kolom Waarden) en B-3.

### 8.1 Referentielijsten

#### RD-01 Kavels (tabel `kavel`)

| code | label | productkavel | actief |
|-|-|-|-|
| ALGEMEEN | Algemeen | ja | ja |
| ADR | Actieve Donorregister | ja | ja |
| ZORRO | Zorro | ja | ja |
| KOPPELVLAK | Koppelvlak | ja | ja |
| SBVZ | SBVZ | ja | ja |
| VIR | VIR | ja | ja |
| NCPEH | NCPeH | ja | ja |
| UZI | ZorgTSP (UZI) | ja | ja |
| OLAV | OLAV | ja | ja |
| OT | O&T | **nee** (alleen O en T van Landingzone-producten) | ja |

Kavel-letter en domeingroep staan in KT-01 en KT-02. Niet opgenomen (vervallen): DMS, LMA, PAM, DPMS, MCP, Beheer, Shared (B-4).

#### RD-02 Tenants (tabel `tenant`) en koppeltabel kavel ↔ tenant (`kavel_tenant`)

| tenant_id | naam | soort | beheer | kavel(s) |
|-|-|-|-|-|
| 10000083 | VGA | Landingzone | Managed | Algemeen, Zorro, Actieve Donorregister |
| 10000087 | VWS | Landingzone | Managed | Actieve Donorregister |
| 10000081 | Koppelvlak | Landingzone | Managed | Koppelvlak |
| 10000082 | SBVZ | Landingzone | Managed | SBVZ |
| 10000088 | VIR | Landingzone | Managed | VIR |
| 10000086 | NCPeH | Landingzone | Managed | NCPeH |
| 10000111 | RAAC DAF 2022/DEZI | Greenfield | Managed | ZorgTSP (UZI) |
| 10000141 | OLAV | Greenfield | Unmanaged | OLAV |
| 10000067 | O/T | O&T (nooit gekozen, altijd afgeleid) | Unmanaged | O&T |

Niet opgenomen: 10000163 LMA/SIEM, 10000044 MCP-OTA, 10000045 MCP-Prod, 10000046 Postgress Cluster DMS, 10000084 RAAC DAF 2019, 10000085 UZI-O (B-10). Tenant-ID OLAV is **10000141** (niet 10000041). De tabel is uitbreidbaar met een latere vSphere-clusterkoppeling (§16).

Domeinregel: er is precies één actieve tenant met soort O&T (anders is DR-003 niet uitvoerbaar; het beheerscherm dwingt dit af).

#### RD-03 Kubernetes-clusters (tabel `kubernetes_cluster`)

| code | naam | omgevingen | url_api_server | is_placeholder |
|-|-|-|-|-|
| MCP_OTA | MCP OTA | O, T, A | `https://mcp-ota.placeholder.invalid:6443` | ja |
| MCP_PROD | MCP Prod | P | `https://mcp-prod.placeholder.invalid:6443` | ja |

#### RD-05 Contexten (tabel `context`)

| code | label | alleen_backend |
|-|-|-|
| BEHEER | Beheer | nee |
| BEHANDEL | Behandel | nee |
| KETENPARTNER | Ketenpartner | nee |
| KLANT | Klant | nee |
| ZOEK | Zoek | nee |
| SYSTEEM | Systeem | nee |
| KCC | KCC | nee |
| SYSTEEMZOEK | Systeem Zoek | ja |
| LEVERING | Levering | ja |
| VERWERKING | Verwerking | ja |

Endpoint-segment: KT-04. Sjabloon extern koppelvlak: NC-08. (De context "Keten" uit het oorspronkelijke bestand heet "Ketenpartner", B-5.)

#### RD-06 Serverrollen (tabel `serverrol`)

| alias | rol | tier |
|-|-|-|
| WEB | Webserver | FE |
| APP | Applicatieserver | BE |
| DBS | Databaseserver | DB |
| DBE | Database Extended (DWH/SSIS/Reporting) | Reporting |
| BAT | Batch | Batch (komt zelden voor) |

Rol en Tier zijn 1-op-1: een rol heeft hoogstens één Tier en een Tier hoort bij hoogstens één rol (besluit 1.15). Het beheerscherm (S-11) bewaakt dit.

`DBC`, `DBW`, `DBR` en `REP` worden niet opgenomen (B-3).

#### RD-07 Besturingssystemen (tabellen `os`, `os_versie`)

| OS | Versies |
|-|-|
| Windows | 2019, 2022, 2025 |
| Ubuntu | 22.04 LTS, 24.04 LTS |

#### RD-08 RDBMS (tabellen `rdbms`, `rdbms_versie`, `rdbms_licentie`)

| code | RDBMS | Versies | Licenties (standaard vet) | OS databaseserver | Clustertype A/P OLTP |
|-|-|-|-|-|-|
| MSSQL | MSSQL | 2019, 2022, 2025 | **Standard** | Windows | AG (één database per AG) |
| MYSQL | MySQL | 8.4 LTS, 9.7 LTS | **Standaard** | Ubuntu | InnoDB Cluster (alle MySQL OLTP-databases) |

De kolommen "OS databaseserver" en "Clustertype" zijn systeemwaarden die de logica van DR-024, DR-025 en DR-029 sturen (B-9).

#### RD-09 Authenticatiemiddelen (tabel `authenticatiemiddel`)

Geen, ADFS, Big Login, minvws login, Email login, DigiD, DigiD machtiging, DigiD voor bedrijven, eHerkenning, eIDAS, UZI pas, Totp, Entra ID (cibg.nl), Dezi login. ("Geen" is een systeemwaarde, VR-022.)

#### RD-10 Platforms (tabel `platform`) — aanvulling PRD (B-3)

| code | omschrijving | OS (DR-008) |
|-|-|-|
| MS | Microsoft | Windows |
| LX | Linux | Ubuntu |

Loadbalancers, virtual appliances, namespaces en pods zijn geen VM's en staan daarom niet in deze tabel (besluit 1.5). Voegt een beheerder een platform zonder OS-koppeling toe, dan wordt er geen Server_naam mee samengesteld (DR-005).

#### RD-11 Tiers (tabel `tier`) — aanvulling PRD (v2 §3.3)

| code | label | loadbalancer mogelijk |
|-|-|-|
| FE | FE | ja |
| BE | BE | ja |
| DB | DB | nee |
| REPORTING | Reporting | nee |
| BATCH | Batch | nee |

#### RD-12 Eenvoudige keuzelijsten (tabel `keuzelijst_waarde`, kolom `lijst`) — aanvulling PRD

| lijst | waarden (code → label) | standaard | systeemwaarde | Herkomst |
|-|-|-|-|-|
| `omgeving` | O → Ontwikkel, T → Test, A → Acceptatie, P → Productie | — | alle | v2 §2 |
| `beheer` | MANAGED → Managed, UNMANAGED → Unmanaged | — | alle | v2 §3.3 |
| `database_rol` | OLTP → OLTP, RAPPORTAGE → Rapportage | — | alle | v2 §3.6 |
| `portaal_type` | PORTAAL → Portaal, RESTAPI → RestAPI, SOAPSERVICE → SoapService | — | alle | v2 §3.10 |
| `tier_block_storage` | TIER1 → Tier1, TIER2 → Tier2, TIER3 → Tier3 | TIER1 | nee | v2 §3.3 |
| `server_poort` | 80 → 80 (HTTP), 443 → 443 (HTTPS) | 443 | nee | v2 §3.5 |
| `type_lb` | F5 → F5; EDGE_DEZI → Edge tenant DEZI(10000111) (tenant 10000111); EDGE_OLAV → Edge tenant OLAV(10000141) (tenant 10000141) | F5 | F5 | B-8 |
| `ja_nee` | JA → Ja, NEE → Nee | — | alle | v2 §3.10 |
| `ag_listener_poort` | 1433 → 1433 | 1433 | nee | v2 §3.7 |

### 8.2 Naamgevende koppeltabellen (geversioneerd)

#### KT-01 Kavel → kavel-letter (NC-01)

| Kavel | Letter |
|-|-|
| Algemeen | A |
| Actieve Donorregister | A |
| Zorro | A |
| Koppelvlak | K |
| SBVZ | C |
| VIR | V |
| NCPeH | N |
| ZorgTSP (UZI) | U |
| OLAV | O |
| O&T | — |

Overige letters uit de servernaamconventie (`S`, `B`, `D`, `E`, `X`, `Q`) horen niet bij een productkavel en staan niet in KT-01. Een servernaam met zo'n letter geeft VR-007.

#### KT-02 Kavel → domeingroep

| Kavel | Domeingroep |
|-|-|
| Algemeen, Actieve Donorregister, Zorro, Koppelvlak, SBVZ, VIR, NCPeH, OLAV | Standaard |
| ZorgTSP (UZI) | UZI |
| O&T | Standaard (alleen O en T) |

#### KT-03 Domeingroep + omgeving → domein

| Domeingroep | O | T | A | P |
|-|-|-|-|-|
| Standaard | mso.mhsrijk.nl | mst.mhsrijk.nl | msa.mhscibg.nl | msp.mhscibg.nl |
| UZI | uzio.mhscibg.nl | uzit.mhscibg.nl | uzia.mhscibg.nl | uzip.mhscibg.nl |

De template-domeinen `oalo/oalt/oala/oalp.mhscibg.nl` voor OLAV zijn fout en worden niet opgenomen (B-4).

#### KT-04 Context → endpoint-segment

| Context | Segment |
|-|-|
| Beheer | beheer |
| Behandel | behandel |
| Ketenpartner | ketenpartner |
| Klant | klant |
| Zoek | zoek |
| Systeem | systeem |
| KCC | kcc |
| Systeem Zoek | systeemzoek |
| Levering | levering |
| Verwerking | verwerking |

Bij een nieuwe context in RD-05 zonder rij in de KT-04-versie van een product toont de UI de bevinding Onvolledig "Geen endpoint-segment voor context {c} in de regelset van dit product" (A-38: een beheerder kan dit oplossen via "Regelset van product bijwerken", zie FR-094 in §5.6).

### 8.3 Naamgevingsconventies (geversioneerd)

#### 8.3.1 Sjabloontaal

- Een sjabloon is tekst met placeholders tussen accolades: `{product_code}`. Placeholdernamen zijn hoofdletterongevoelig (`{PRODUCT_CODE}` = `{product_code}`).
- Na invullen past de engine de hoofdletterinstelling van de conventie toe op het hele resultaat: `lower`, `upper` of `ongewijzigd`.
- Een conventie heeft één of meer **varianten**. Een variant kan gelden voor een deelverzameling omgevingen, voor "met/zonder suffix", voor een specifieke context of (alleen NC-05) voor één Database_rol. De engine kiest de meest specifieke passende variant (context of Database_rol > omgeving > algemeen).
- Een conventie kan een **omgevingswaarden**-tabel hebben die bepaalt wat `{omgeving}` oplevert (bijv. NC-05: O → `DEV`; NC-04: A → `acceptatie`).
- De engine kan uit een sjabloon een reguliere expressie met benoemde groepen maken; die wordt gebruikt voor ontleden (DR-007, DR-016, DR-021) en voor conformiteitscontrole (VR-023).

#### 8.3.2 Placeholdercatalogus

| Placeholder | Waarde | Toegestaan in |
|-|-|-|
| `{product_code}` | Product_code | NC-02 t/m NC-09 |
| `{context}` | endpoint-segment (KT-04) | NC-02, NC-03, NC-08 |
| `{domein}` | FQDN (KT-02 + KT-03) | NC-02, NC-03 |
| `{omgeving}` | waarde uit de omgevingswaarden-tabel van de conventie | NC-01, NC-04, NC-05, NC-07, NC-08, NC-09 |
| `{suffix}` | Database_suffix | NC-05, NC-06, NC-07 |
| `{tier}` | waarde uit de tierwaarden-tabel van de conventie (NC-04: FE → `fe`, BE → `be`) | NC-04 |
| `{platform}` | platformcode (RD-10) | NC-01 |
| `{alias}` | alias (RD-06) | NC-01 |
| `{kavel_letter}` | KT-01 | NC-01 |
| `{volgnummer}` | volgnummer met het ingestelde aantal cijfers | NC-01 |

#### 8.3.3 Beginwaarden (versie 1)

| ID | Veld | Varianten (sjabloon) | Omgevingswaarden | Letters |
|-|-|-|-|-|
| NC-01 | Server_naam | `{platform}-{alias}{omgeving}-{kavel_letter}{volgnummer}`. Validatie: platforms MS, LX (besluit 1.5); omgevingen O, T, A, P; met waarschuwing VR-020: `B` ("Servers in het beheerdomein (omgevingsletter B) vallen buiten de ISK."), `OTA` ("Servers met omgevingsdeel OTA horen normaal niet bij een product."); naampatroon "DEVO": `^MS-DEVO-(\d{3}\|U\d{2})$` ("DEVO-machines (ontwikkelwerkplekken) horen niet in een ISK.", Q-14); volgnummer 2 cijfers; uitzonderingen: geen | O→O, T→T, A→A, P→P | upper |
| NC-02 | Endpoint_FE | O, T: `{product_code}-web-{context}-dev.{domein}`; A, P: `{product_code}-web-{context}.{domein}` | — | lower |
| NC-03 | Endpoint_BE | `{product_code}-app-{context}.{domein}` | — | lower |
| NC-04 | LB_VIP_naam | `{product_code}-{omgeving}-{tier}` | A→acceptatie, P→productie; tier FE→fe, BE→be | lower |
| NC-05 | Database_naam | zonder suffix `{product_code}_{omgeving}`; met suffix `{product_code}_{suffix}_{omgeving}`; Rapportage zonder suffix `{product_code}_REPORTING_{omgeving}`; Rapportage met suffix `{product_code}_REPORTING_{suffix}_{omgeving}` | O→DEV, T→TST, A→ACC, P→PRD | upper |
| NC-06 | AG_naam | zonder suffix `{product_code}_AG`; met suffix `{product_code}_{suffix}_AG` | — | upper |
| NC-07 | AG_listener_naam | zonder suffix `{product_code}_AGL{omgeving}`; met suffix `{product_code}_{suffix}_AGL{omgeving}` | A→A, P→P | upper |
| NC-08 | Endpoint_extern_koppelvlak | Per omgeving (standaard): O `ontwikkel.{context}.{product_code}.cibg.nl`; T `test.{context}.{product_code}.cibg.nl`; A `acceptatie.{context}.{product_code}.cibg.nl`; P `{context}.{product_code}.cibg.nl`. Contextvarianten (één endpoint, niet per omgeving): Systeem Zoek `api.{product_code}.nl/zoeken`; Levering `api.{product_code}.nl/data`; Verwerking `api.{product_code}.nl/leveren` | — | lower |
| NC-09 | Namespace | `NS-{product_code}-{omgeving}` | O→O, T→T, A→A, P→P | upper |

Voorbeeld van een opgeslagen definitie (NC-02, versie 1):

```json
{
  "hoofdletters": "lower",
  "varianten": [
    {"omgevingen": ["O", "T"], "sjabloon": "{product_code}-web-{context}-dev.{domein}"},
    {"omgevingen": ["A", "P"], "sjabloon": "{product_code}-web-{context}.{domein}"}
  ]
}
```

---

## 9. UI-schetsen en schermoverzicht

### 9.1 Algemene UI-principes

- Server-side gerenderde HTML-pagina's met HTMX voor gedeeltelijke updates (afhankelijke keuzelijsten, voorstellen, inline opslaan). Werkt zonder JavaScript-framework; basisfuncties werken ook zonder JavaScript (formulier-POST met volledige paginaherlaad).
- Vaste kopbalk: applicatienaam, zoekveld (FR-121), menu (Producten, Gedeelde resources, Beheer, Audit), gebruikersnaam + rol.
- Markeringen (legenda op elke ISK-pagina):

| Markering | Weergave (UI) | Weergave (PDF) |
|-|-|-|
| Desired | label "D" (grijs) | kolom State "D" |
| Live | label "L" (blauw) + cursieve waarde | kolom State "L" + grijze celachtergrond |
| State onbekend | geen label | lege State |
| Automatisch afgeleid | geen markering (besluit 1.15) | geen markering |
| Handmatig overschreven | geen markering; "Terugzetten" op het wijzigformulier (besluit 1.15) | `*` achter waarde, voetnoot "handmatig overschreven" |
| Placeholder | label "nog niet bekend" (geel) | tekst "(nog niet bekend)" achter waarde |
| Conventie-afwijking / waarschuwing | label "!" (geel) met meldingstekst | `(!)` achter waarde, melding in hoofdstuk Bevindingen |
| Gedeactiveerde referentiewaarde | doorgestreepte waarde + "(gedeactiveerd)" | "(gedeactiveerd)" achter waarde |

Markeringen gebruiken tekst of symbool naast kleur (NFR-040).

**Vormgeving (besluiten 1.14 en 1.16).** Invoervelden zijn even groot en staan op één lijn, ook binnen een kader; een kader is heel lichtgrijs. Minimaal en licht: witte achtergrond, dunne lijnen, afgeronde hoeken en één oranje accentkleur. Tekst, links en knoppen gebruiken donkeroranje wegens het contrast; het felle oranje is alleen versiering. Per scherm is er één gevulde hoofdknop; andere acties zijn wit met een rand. Definitief verwijderen is een rode knop; een knop die alleen naar het verwijderscherm leidt, is rood omrand. Tabellen hebben een lijn tussen de rijen en tussen de kolommen; brede tabellen schuiven binnen hun eigen kader. Een veld toont alleen zijn waarde en is leeg als die ontbreekt. Achter de naam van een invoerveld dat leeg mag blijven, staat "(optioneel)" (besluit 1.19). Een leeg verplicht veld of een geweigerde waarde krijgt een rode rand, met de reden als tekst bovenaan het formulier. Alle opmaak staat in `static/css/isk.css`.

### 9.2 Navigatie

```mermaid
flowchart LR
    Start[Productoverzicht S-01] --> Nieuw[Product aanmaken S-02]
    Start --> Detail[Product bewerken S-03]
    Detail --> Weergave[ISK-weergave S-04]
    Detail --> Publiceren[Versie publiceren S-05]
    Detail --> Versies[Versiegeschiedenis en diff S-06]
    Detail --> Verwijderen[Product verwijderen S-12]
    Start --> Gedeeld[Gedeelde resources S-07]
    Gedeeld --> VMDetail[VM / File Share detail S-08]
    Start --> Beheer[Beheer]
    Beheer --> Conv[Conventies S-09 / S-10]
    Beheer --> RD[Referentiedata S-11]
    Beheer --> Gebr[Gebruikers S-13]
    Beheer --> IE[Import / export S-14]
    Start --> Audit[Audit trail S-15]
```

### 9.3 Schermen

| ID | Scherm | Rol (lezen / wijzigen) | Belangrijkste inhoud en interacties |
|-|-|-|-|
| S-01 | Productoverzicht | Lezer / — | Tabel: Product_code, Productnaam, Kavel, laatste versie + status, aantal bevindingen per niveau. Zoekveld, filters kavel/tenant/omgeving (FR-120). Knop "Nieuw product" (Invoerder). Paginering per 50. |
| S-02 | Product aanmaken | — / Invoerder | Productnaam, Product_code (live genormaliseerd getoond), Kavel, Tenant_AP (afhankelijk), Kubernetes-clusters. |
| S-03 | Product bewerken (werkversie) | Lezer (alleen-lezen) / Invoerder | Kop: naam, code, laatste versie, knoppen "ISK-weergave", "Voorbeeld-PDF", "Publiceren", "Exporteren", "Herberekenen" en (alleen Beheerder) "Product verwijderen". Tabbladen: Algemeen · VM's · File Shares · Databases & clusters · Loadbalancers · Kubernetes · Portalen/API's · Volledigheid · Versies · Audit. Binnen VM's, Databases & clusters en Kubernetes: sub-tabbladen per omgeving O/T/A/P (besluit 1.28). Binnen Loadbalancers: sub-tabbladen A/P (besluit 1.30). VM's en Loadbalancers hebben een tabel per Tier (besluit 1.30); Databases & clusters heeft aparte tabellen voor OLTP- en Rapportage-databases (besluit 1.25). |
| S-04 | ISK-weergave | Lezer | Leesweergave in PDF-indeling (§10.1) met markeringen en legenda; ook voor gepubliceerde snapshots. |
| S-05 | Versie publiceren (dialoog) | Invoerder | Keuze Concept/Definitief, volgend versienummer (getoond), omschrijving, overzicht bevindingen, bevestigingsvinkje waarschuwingen (FR-074). |
| S-06 | Versiegeschiedenis en vergelijken | Lezer | Lijst versies (FR-075), twee selecteren → diff (§10.5). |
| S-07 | Gedeelde resources | Lezer | VM's en File Shares met ≥ 2 producten (FR-122). |
| S-08 | VM- / File Share-detail | Lezer / Invoerder | Alle velden, gekoppelde producten, gebruik in Server_pool, Cluster_members, Database_server. |
| S-09 | Conventies — overzicht | Lezer / Beheerder | Lijst NC-01 t/m NC-09 en KT-01 t/m KT-04: actieve versie, datum, auteur, aantal producten per versie. |
| S-10 | Conventie bewerken | Beheerder | Zie wireframe 9.4.3: varianten, hoofdletterinstelling, placeholderhulp, validatie, voorbeeld, toelichting, versiegeschiedenis. |
| S-11 | Referentiedata | Lezer / Beheerder | Per lijst (RD-01 t/m RD-12) een tabel met toevoegen, wijzigen, (de)activeren; gebruikstelling per waarde; verwijderen alleen bij gebruik 0. |
| S-12 | Product verwijderen (bevestiging) | Beheerder | Overzicht van wat wordt verwijderd en wat blijft (FR-101), invoerveld voor de Product_code, knop "Definitief verwijderen" (alleen actief bij juiste code). Zie wireframe 9.4.4. |
| S-13 | Gebruikers | Beheerder | Gebruikers, rol, actief, laatst gezien. |
| S-14 | Import / export | Invoerder (product) / Beheerder (referentiedata) | Upload JSON → droog-draai-resultaat → bevestigen. Download referentiedata-JSON. |
| S-15 | Audit trail | Lezer | Filters (FR-135), tabel, CSV-export. |

### 9.4 Wireframes

#### 9.4.1 S-01 Productoverzicht

```
+--------------------------------------------------------------------------------+
| ISK  [ Zoek server, database, endpoint...      ]   Producten  Gedeeld  Beheer   |
|                                                              s.devries (Invoerder)|
+--------------------------------------------------------------------------------+
| Producten                                                    [+ Nieuw product] |
| Zoek: [donor        ]  Kavel: [Alle v]  Tenant: [Alle v]  Omgeving: [Alle v]    |
|                                                                      [Filter]  |
|--------------------------------------------------------------------------------|
| Code    | Productnaam                              | Kavel    | Versie   | ! | X |
| ada     | Actieve Donor Administratie              | Algemeen | 1.0 Def. | 2 | 0 |
| tstada  | Test ADA                                 | Algemeen | 0.1 Con. | 3 | 0 |
| zts     | ZorgTSP Registratie                      | ZorgTSP  | —        | 1 | 4 |
+--------------------------------------------------------------------------------+
  ! = waarschuwingen, X = fouten/onvolledig
```

#### 9.4.2 S-03 Product bewerken, tabblad VM's, omgeving P

```
+--------------------------------------------------------------------------------+
| ada — Actieve Donor Administratie            Laatste versie: 0.3 (Concept)      |
| [ISK-weergave] [Voorbeeld-PDF] [Publiceren] [Exporteren] [Herberekenen]          |
| Algemeen | VM's | File Shares | Databases & clusters | Loadbalancers | ... |     |
|   O | T | A | [P]                                                               |
|--------------------------------------------------------------------------------|
| Tier FE                                                                        |
| Server_naam  D | OS      | OS_versie | AD_domain      | Tenant   | Gedeeld     |
| MS-WEBP-A01  D | Windows | 2022      | msp.mhscibg.nl | 10000083 |             |
| MS-WEBP-A02  D | Windows | 2022      | msp.mhscibg.nl | 10000083 |             |
| Tier DB                                                                        |
| Server_naam  D | OS      | OS_versie | AD_domain      | Tenant   | Gedeeld     |
| MS-DBSP-A01  D | Windows | 2022      | msp.mhscibg.nl | 10000083 | ada, dmo    |
| [+ VM toevoegen] [Bestaande VM koppelen]                                        |
|--------------------------------------------------------------------------------|
| VM toevoegen (P)                                                                 |
| OS: [Windows v]  Tier: [BE v]  Omgeving: [Productie v]                           |
| Volgnummer: [01]                                                                 |
| Server_naam: [MS-APPP-A01             ]   ✓ voldoet aan de conventie             |
| Tenant: [10000083 VGA v]  AD_domain: [msp.mhscibg.nl]                            |
| OS_versie: [2022 v]  Beheer: [Managed v]  VLAN: [        ]                       |
| Tier_block_storage: [Tier1 v]                     [Opslaan] [Annuleren]          |
| Server_naam, OS, Tier, Omgeving en Volgnummer liggen na het opslaan vast.        |
+--------------------------------------------------------------------------------+
```

#### 9.4.3 S-10 Conventie bewerken (NC-03 Endpoint_BE)

```
+--------------------------------------------------------------------------------+
| Beheer > Conventies > NC-03 Endpoint_BE           Actieve versie: 1 (seed)      |
|--------------------------------------------------------------------------------|
| Hoofdletters: (o) kleine letters ( ) hoofdletters ( ) ongewijzigd               |
| Varianten:                                                                       |
|  Geldt voor: [alle omgevingen v]  Sjabloon: [{product_code}-api-{context}.{domein}]|
|  [+ variant]                                                                     |
| Placeholders: {product_code} {context} {domein}       (klik om in te voegen)     |
| Controle: ✓ alleen bekende placeholders  ✓ alle omgevingen gedekt               |
|--------------------------------------------------------------------------------|
| Voorbeeld voor product: [ada v]                                                  |
| Portaal      | Omg | Huidig (v1)                    | Nieuw (v2)                  |
| Klant        | O   | ada-app-klant.mso.mhsrijk.nl   | ada-api-klant.mso.mhsrijk.nl|
| Klant        | P   | ada-app-klant.msp.mhscibg.nl   | ada-api-klant.msp.mhscibg.nl|
| Let op: de nieuwe versie geldt alleen voor producten die ná opslaan worden       |
| aangemaakt. Bestaande producten (37) houden versie 1.                            |
| Toelichting (verplicht): [Nieuwe API-naamgeving per 2027              ]          |
|                                           [Opslaan als versie 2] [Annuleren]     |
|--------------------------------------------------------------------------------|
| Versiegeschiedenis                                                               |
| v1 | 2026-12-21 | seed      | {product_code}-app-{context}.{domein} | 37 producten |
+--------------------------------------------------------------------------------+
```

#### 9.4.4 S-12 Product verwijderen (bevestiging)

```
+-----------------------------------------------------------------+
| Product verwijderen: tstada — Test ADA                            |
| Wordt verwijderd:                                                 |
|   ISK met 2 versies (incl. PDF's)                                 |
|   16 VM's (eigen VM's zonder ander product)                       |
|   8 databases, 2 AG's, 4 loadbalancers, 2 portalen/API's          |
| Blijft bestaan (ook gebruikt door een ander product):             |
|   MS-DBSA-A91, MS-DBSA-A92, MS-DBSP-A91, MS-DBSP-A92 (tstdel)     |
|   MS-DBSO-A91, MS-DBST-A91 (tstdel)                               |
|   \\test-fs01\gedeeld (tstdel)                                    |
| Andere producten, referentiedata, conventies en de audit trail    |
| worden niet gewijzigd.                                            |
| Typ de Product_code om te bevestigen: [tstada      ]              |
|                          [Definitief verwijderen] [Annuleren]     |
+-----------------------------------------------------------------+
```

---

## 10. ISK-weergave en PDF-specificatie

### 10.1 Indeling (weergave en PDF gelijk)

1. **Voorblad**: titel "Infrastamkaart", Productnaam, Product_code, kavel, versienummer, status (Concept/Definitief), publicatiedatum, auteur.
2. **Versiegeschiedenis**: tabel met alle gepubliceerde versies tot en met deze versie: versie, status, datum, auteur, omschrijving.
3. **Inhoudsopgave** met paginanummers.
4. **Legenda**: markeringen (§9.1), betekenis D/L/leeg, Bron-codes.
5. **Product**: alle productvelden, tenants per omgeving (O/T: Tenant_OT, A/P: Tenant_AP), Kubernetes-clusters.
6. **Servers (VM's)**: per omgeving een tabel: Server_naam, Tier, Tenant, Beheer, VLAN, IP, OS, OS_versie, AD_domain, Tier_block_storage, gedeeld met.
7. **File Shares**: File_Share, Omgeving(en), gedeeld met.
8. **Loadbalancers** (A en P): LB_VIP_naam, LB_VIP, Type_LB, Tier, Omgeving, Beheer, Server_pool, Server_poort.
9. **Databases**: per omgeving: Database_naam, Database_rol, RDBMS, RDBMS_versie, RDBMS_licentie, Beheer, Database_server of Cluster.
10. **Databaseclusters**: AG's (AG_naam, Omgeving, Database, Cluster_members, AG_listener_naam, AG_listener_VIP, AG_listener_poort) en InnoDB Clusters (weergavenaam, Omgeving, Databases, Cluster_members).
11. **Kubernetes**: per omgeving: Kubernetes_cluster, URL_API_Server, Namespace, Kubernetes_manifests.
12. **Portalen en API's**: per portaal/API: Naam, Context, Type, JWT_authenticatie, Authenticatiemiddel, Poort_extern_koppelvlak; tabel per omgeving met Endpoint_FE, Endpoint_BE, Endpoint_extern_koppelvlak (of één regel bij backend-context).
13. **Bevindingen**: openstaande waarschuwingen (en bij concept ook Onvolledig) op het moment van publicatie.
14. **Bijlage – Regelset**: per NC/KT de gebruikte versie.

Lege onderdelen tonen "Geen {onderdeel} vastgelegd." `DFW_tag` wordt niet getoond (B-11).

### 10.2 PDF-opmaak

| Aspect | Specificatie |
|-|-|
| Formaat | A4 liggend (A-24), marges 15 mm |
| Lettertype | Standaard PDF-lettertypen (Helvetica) via ReportLab; geen externe fonts nodig |
| Koptekst | "Infrastamkaart – {Productnaam} ({product_code})" links, status rechts |
| Voettekst | "Versie {x.y} – {status} – {datum dd-mm-jjjj}" links, "Pagina {n} van {m}" rechts |
| Watermerk voorbeeld | diagonaal, 60 pt, 20% grijs: "CONCEPT – NIET GEPUBLICEERD", elke pagina (FR-077) |
| Tabellen | kopregel herhaald bij paginaovergang; lange waarden worden afgebroken, niet afgekapt |
| Bestandsnaam | `ISK_{product_code}_v{x.y}_{concept|definitief}.pdf` |
| Metadata | PDF-titel, auteur (publicerende gebruiker), onderwerp "Infrastamkaart" |
| Determinisme | Bij gelijke snapshot en gelijke bibliotheekversie dezelfde inhoud (`invariant=1` in ReportLab), zodat PDF-tests stabiel zijn |

### 10.3 Versieschema

Overgenomen uit de Excel-template (versienummer + datum + omschrijving + auteur), met een vaste nummeringsregel (A-15):

| Situatie | Nieuw versienummer | Voorbeeld |
|-|-|-|
| Eerste publicatie, concept | 0.1 | 0.1 |
| Concept na concept | subversie + 1 | 0.3 → 0.4 |
| Definitief | hoofdversie + 1, subversie 0 | 0.4 → 1.0; 1.2 → 2.0 |
| Concept na definitief | subversie + 1 | 1.0 → 1.1 |

- Een nieuwe versie ontstaat **alleen** doordat een invoerder of beheerder bewust publiceert (S-05). Wijzigingen in de werkversie, herberekeningen of conventiewijzigingen maken nooit vanzelf een versie.
- Publiceren gebeurt in één transactie: nummer bepalen, snapshot maken, PDF genereren en opslaan. Mislukt de PDF-generatie, dan wordt niets gepubliceerd.
- Publiceren zonder wijziging sinds de vorige versie is toegestaan (bijv. concept → definitief), met dezelfde inhoud.

### 10.4 Snapshot

- `snapshot_json` bevat het volledige product-aggregaat zoals in de werkversie: alle velden (met labels van referentiewaarden, niet alleen ID's, zodat latere wijzigingen in referentiedata de snapshot niet beïnvloeden), veldstatussen, State per veld, Bron, en de lijst bevindingen.
- Het schema van de snapshot is gelijk aan het exportformaat (§16.2) plus versie-metadata, met `snapshot_schema_versie`. Oudere schemaversies blijven leesbaar (lezer per schemaversie).
- De ISK-weergave van een oude versie (S-04) wordt uit de snapshot gerenderd, niet uit de actuele gegevens. De PDF wordt nooit opnieuw gegenereerd maar uit `isk_versie_pdf` geleverd (FR-073).

### 10.5 Versievergelijking (diff)

- Vergelijkt twee snapshots (of een snapshot en de actuele werkversie).
- Objecten worden gematcht op natuurlijke sleutel: VM → Server_naam; File Share → File_Share; Loadbalancer → (Omgeving, Tier); Database → (Omgeving, Database_naam); AG → (Omgeving, Database_naam van de database); InnoDB → Omgeving; Kubernetes → Omgeving; Portaal/API → Naam; endpoints → (Naam, Omgeving).
- Uitvoer per onderdeel: toegevoegd, verwijderd, gewijzigd (veld: oud → nieuw), plus gewijzigde veldstatus (bijv. "nu handmatig overschreven").
- Implementatie in de domeinmodule (`isk.domain.diff`), zonder extra dependency.

---

## 11. Niet-functionele requirements

| ID | Categorie | Requirement (toetsbaar) | Herkomst |
|-|-|-|-|
| NFR-001 | Performance | Bij 500 producten en 25 gelijktijdige gebruikers (A-26) laadt S-01 (eerste pagina) in ≤ 1,0 s (95e percentiel, server-side tijd). | A-26 |
| NFR-002 | Performance | S-03 en S-04 voor een product met 60 VM's, 30 databases en 20 portalen/API's laden in ≤ 1,5 s (p95). | A-26 |
| NFR-003 | Performance | Opslaan van een wijziging inclusief herberekening (AR-1) voor hetzelfde product duurt ≤ 1,0 s (p95). | A-26 |
| NFR-004 | Performance | PDF-generatie van zo'n product duurt ≤ 10 s; PDF-download van een gepubliceerde versie ≤ 1 s. | A-26 |
| NFR-005 | Performance | "Product verwijderen" voor een product van de omvang uit NFR-002 met 20 gepubliceerde versies duurt ≤ 10 s, inclusief het overzicht vooraf (≤ 2 s). | A-26 |
| NFR-010 | Beveiliging | Alle verkeer van gebruikers loopt via HTTPS (IIS, TLS 1.2+). Waitress luistert alleen op `127.0.0.1`. | P |
| NFR-011 | Beveiliging | Elke wijzigende route vereist een geldig CSRF-token (Flask-WTF `CSRFProtect`); GET-routes wijzigen niets. | — |
| NFR-012 | Beveiliging | Autorisatie wordt server-side gecontroleerd per route (decorator per rol); er is een geautomatiseerde test die voor elke wijzigende route controleert dat een Lezer HTTP 403 krijgt. | FR-133 |
| NFR-013 | Beveiliging | Geen geheimen in code of git: `SECRET_KEY` en eventuele andere geheimen komen uit omgevingsvariabelen; de applicatie weigert te starten zonder `SECRET_KEY` in productie. | P |
| NFR-014 | Beveiliging | Alle uitvoer wordt HTML-ge-escaped (Jinja2-autoescape aan); SQL alleen via SQLAlchemy met parameters; JSON-import wordt gevalideerd tegen een schema (pydantic) en heeft een maximale grootte van 10 MB. | — |
| NFR-015 | Beveiliging | De header met de gebruikersnaam wordt alleen geaccepteerd als het verzoek van het geconfigureerde proxyadres komt (standaard `127.0.0.1`); anders HTTP 403. | FR-130 |
| NFR-016 | Beveiliging | HTTP-beveiligingsheaders: `Content-Security-Policy` (alleen eigen bronnen), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`. | — |
| NFR-020 | Beschikbaarheid | De applicatie draait als Windows-service die automatisch start na reboot en na een crash binnen 60 s herstart (NSSM). Doel: beschikbaar tijdens kantooruren (ma–vr 07:00–19:00), geen hoge-beschikbaarheidseis. | P, A-26 |
| NFR-021 | Gelijktijdigheid | SQLite in WAL-modus met `busy_timeout` = 5000 ms en `foreign_keys = ON`. Optimistic locking per product (`versie_teller`): een gelijktijdige wijziging leidt tot een duidelijke melding, nooit tot stil overschrijven. | P, A-29 |
| NFR-022 | Gelijktijdigheid | Eén applicatieproces (Waitress, 8 threads). Schrijftransacties zijn kort (geen netwerk- of PDF-werk binnen een open schrijftransactie, behalve publiceren, dat ≤ 10 s mag duren). | ADR-009 |
| NFR-030 | Back-up | Dagelijkse online back-up van het SQLite-bestand via de SQLite-backup-API (`uv run isk backup`), gepland met Windows Taakplanner; bewaartermijn 30 dagen (instelbaar) (A-33). Back-ups bevatten ook alle PDF's (BLOB's). | P |
| NFR-031 | Herstel | Herstelprocedure gedocumenteerd in `docs/beheer.md`; hersteltest: `uv run isk restore <bestand>` op een testomgeving levert een werkende applicatie met dezelfde aantallen producten en versies (integratietest). RPO ≤ 24 uur, RTO ≤ 1 uur. | P |
| NFR-032 | Back-up | `uv run isk backup` controleert na afloop de back-up met `PRAGMA integrity_check` en logt het resultaat; bij fout exitcode ≠ 0. | — |
| NFR-033 | Integriteit | Bij het starten controleert de applicatie of de databasemigraties actueel zijn en weigert te starten met een duidelijke melding als dat niet zo is. | — |
| NFR-035 | Logging | Applicatielog (Python `logging`) naar een roterend bestand (10 MB × 10), niveau instelbaar (standaard INFO), met tijdstip, niveau, request-ID, gebruiker, route en duur. Geen persoonsgegevens behalve de gebruikersnaam; geen request-bodies. | P |
| NFR-036 | Logging | Onverwachte fouten worden met stacktrace gelogd; de gebruiker ziet een Nederlandse foutpagina met het request-ID. | — |
| NFR-040 | Toegankelijkheid | Voldoet aan WCAG 2.1 niveau AA (overheidsstandaard): toetsenbordbediening van alle functies, zichtbare focus, labels bij alle invoervelden, contrast ≥ 4,5:1, informatie nooit alleen via kleur. Getoetst met een geautomatiseerde axe-scan (of gelijkwaardig) op S-01, S-03, S-10 zonder kritieke bevindingen, plus handmatige toetsenbordtest. | P |
| NFR-041 | Taal | Alle UI-teksten, meldingen, PDF's en documentatie zijn in het Nederlands, zonder codes uit dit PRD (zoals DR-003) in de zichtbare tekst; datums `dd-mm-jjjj`, tijden 24-uurs, tijdzone Europe/Amsterdam (opslag in UTC) (A-34, A-42). | P |
| NFR-042 | Browsers | Werkt in de actuele versies van Microsoft Edge en Google Chrome (A-27). | A-27 |
| NFR-043 | Gebruik | De applicatie heeft geen internettoegang nodig tijdens gebruik: alle CSS/JS (incl. HTMX) wordt lokaal meegeleverd (A-28). | A-28 |
| NFR-050 | Onderhoudbaarheid | Lagenscheiding volgens §12.3; de domeinmodule (`isk.domain`) importeert niets uit `flask`, `sqlalchemy`, `isk.web`, `isk.persistence` of `isk.pdf`. Gecontroleerd met een test die de imports van `isk.domain` controleert. | P |
| NFR-051 | Onderhoudbaarheid | Ruff (lint + format) zonder bevindingen; configuratie in `pyproject.toml`. | P |
| NFR-052 | Onderhoudbaarheid | mypy zonder fouten op `src/isk/domain` en `src/isk/services` in `strict`-modus; overige modules zonder fouten in standaardmodus. Alle functies hebben type hints. | P |
| NFR-053 | Onderhoudbaarheid | Testdekking (regeldekking) ≥ 90% voor `isk.domain` en ≥ 75% totaal, gemeten met `pytest --cov`. | P |
| NFR-054 | Onderhoudbaarheid | Elke DR- en NC-implementatie heeft een docstring met het ID en minstens één positieve en één negatieve unit test die naar het ID verwijzen (`test_dr011_...`). Een test controleert dat elk DR-ID uit dit PRD in de code voorkomt. | P |
| NFR-055 | Onderhoudbaarheid | Geen "magische" waarden: waarden uit §8 staan niet in de code, behalve de stabiele `code`-sleutels van systeemwaarden (A-31) die als constanten/enums in één module (`isk.domain.codes`) staan. | P |
| NFR-056 | Onderhoudbaarheid | Functies ≤ 40 regels en cyclomatische complexiteit ≤ 10 (Ruff `C901`, `PLR0915`); uitzonderingen expliciet met `# noqa` en reden. | P |
| NFR-060 | Documentatie | `README.md`, `docs/architectuur.md`, `docs/datamodel.md`, `docs/beheer.md`, `docs/adr/*.md`, `CHANGELOG.md` en `CLAUDE.md` bestaan en zijn bij elke fasestap bijgewerkt (§13.6). | P |
| NFR-061 | Documentatie | Elke module, klasse en publieke functie heeft een Nederlandse docstring (Google-stijl: Args/Returns/Raises). Gecontroleerd met Ruff-regels `D1xx` (pydocstyle). | P |
| NFR-070 | Installatie | Een schone installatie op Windows Server 2022 volgens §14 lukt binnen 60 minuten, zonder pip of handmatige venv. | P |
| NFR-071 | Reproduceerbaarheid | `uv sync --frozen` op basis van `uv.lock` levert exact dezelfde packageversies op; CI/lokale controle draait `uv lock --check`. | P |

---

## 12. Technische architectuur en stackkeuzes

### 12.1 Stackkeuzes

#### Webframework en frontend — besluit: **Flask 3 + Jinja2 + HTMX** (ADR-001)

| Optie | Voordelen | Nadelen |
|-|-|-|
| **Flask + Jinja2 + HTMX** (gekozen) | Klein, stabiel, zeer bekend; server-side rendering past bij formulierzware CRUD-app; HTMX geeft dynamiek (afhankelijke lijsten, voorstellen) zonder JS-build; geen Node.js op de server nodig. | Minder "batteries included": auth, forms en admin zelf samenstellen. |
| FastAPI + SPA (React/Vue) | Sterke API-typing; rijke UI. | Twee codebases, Node-build, meer complexiteit voor een interne CRUD-app; lastiger overdraagbaar. |
| Django | Ingebouwde admin, ORM, migraties, auth. | Zwaarder; eigen ORM-conventies; admin past slecht bij geversioneerde conventies en afgeleide velden; het domeinmodel wordt sterk aan Django gekoppeld. |

Motivatie: eenvoud en overdraagbaarheid wegen het zwaarst; de domeinlogica staat los van het framework.

#### ORM en migraties — besluit: **SQLAlchemy 2 + Alembic** (ADR-002)

De de-facto standaard in Python; ondersteunt SQLite goed, inclusief `render_as_batch` voor schemawijzigingen in SQLite. Alternatief Peewee/SQLModel: kleiner ecosysteem resp. minder volwassen migraties.

#### PDF-bibliotheek — besluit: **ReportLab (open-source toolkit, Platypus)** (ADR-003)

| Optie | Windows Server 2022 | Opmaakmogelijkheden | Oordeel |
|-|-|-|-|
| **ReportLab** (gekozen) | Wheels voor Windows; geen native systeemafhankelijkheden | Volledige controle: kop-/voettekst, paginanummers "n van m", inhoudsopgave, watermerk, herhaalde tabelkoppen, liggend A4 | Betrouwbaar en deterministisch; opmaak in Python-code i.p.v. HTML/CSS |
| xhtml2pdf | Pure Python (bouwt op ReportLab) | Beperkte CSS; tabellen en paginering minder voorspelbaar | Minder controle, zelfde basis |
| WeasyPrint | Vereist GTK/Pango (native), lastig op Windows Server | Uitstekende CSS | Afgewezen wegens native afhankelijkheden |
| Headless browser (Playwright/Chromium) | Vereist browserdownload (~150 MB) en sandbox-/serviceaccountproblemen als Windows-service | HTML = PDF | Afgewezen: zware runtime-afhankelijkheid, minder robuust als service |

#### Hosting — besluit: **Waitress + NSSM + IIS als reverse proxy** (ADR-004)

| Onderdeel | Keuze | Motivatie |
|-|-|-|
| WSGI-server | **Waitress** | Pure Python, productierijp op Windows (Gunicorn werkt niet op Windows); Flask is WSGI, dus geen ASGI nodig. |
| Windows-service | **NSSM** (via Chocolatey) | Draait `uv run` als service met automatische herstart en logrotatie van stdout/stderr. |
| Reverse proxy | **IIS met URL Rewrite + ARR** | TLS-terminatie met het servercertificaat, Windows Authentication (Kerberos/NTLM), doorgeven van de gebruikersnaam aan de applicatie. |

#### Authenticatie — besluit: **Windows Authentication in IIS, rollen in de applicatie** (ADR-005)

IIS authenticeert de gebruiker (Windows Authentication). Een URL Rewrite-regel zet de servervariabele `LOGON_USER` in de request-header `X-ISK-Remote-User` (eventuele door de client meegestuurde header met die naam wordt eerst verwijderd). Waitress luistert alleen op `127.0.0.1`; de applicatie leest de header alleen van de vertrouwde proxy (NFR-015). Rollen worden in de applicatie beheerd (A-18), zodat geen LDAP-koppeling nodig is. Of IIS met Windows Authentication op de doelserver beschikbaar is, is voor de ISK niet relevant (Q-09): het is een randvoorwaarde voor de installatie (§14.7) die de beheerder van de server invult.

#### Overige besluiten

| ADR | Onderwerp | Besluit |
|-|-|-|
| ADR-006 | Afgeleide waarden | Materialiseren in kolommen + `veldstatus`-tabel; herberekenen in de service-laag (§7.1). |
| ADR-007 | Versiebeheer conventies | Onveranderlijke versies per NC/KT; regelset per product vastgelegd bij aanmaken. |
| ADR-008 | Snapshots en PDF | Snapshot als JSON in `isk_versie`, PDF als BLOB in `isk_versie_pdf` (één bestand om te back-uppen, atomaire publicatie) (A-22). |
| ADR-009 | SQLite en gelijktijdigheid | WAL, `busy_timeout`, één proces, korte transacties, optimistic locking. Bij > 50 gelijktijdige schrijvers of meerdere servers: overstap naar PostgreSQL (SQLAlchemy maakt dit beperkt ingrijpend). |
| ADR-010 | Configuratie | TOML-configuratiebestand (`tomllib`, standaardbibliotheek) + omgevingsvariabelen voor geheimen; geen extra dependency. |

### 12.2 SQLite: back-up, herstel en gelijktijdig gebruik

- **Gelijktijdig gebruik.** SQLite staat veel gelijktijdige lezers en één schrijver tegelijk toe. Met WAL blokkeren lezers schrijvers niet. Bij de verwachte belasting (≤ 25 gelijktijdige gebruikers, vooral lezen, schrijftransacties ≤ 1 s) is dat ruim voldoende. Een schrijver die moet wachten, wacht tot 5 s (`busy_timeout`) en krijgt daarna een nette melding "Probeer het opnieuw". Het databasebestand staat op een lokale schijf (nooit op een netwerkshare: SQLite-locking is daar onbetrouwbaar).
- **Lost updates** worden voorkomen met optimistic locking per product (`versie_teller`, NFR-021).
- **Back-up.** `uv run isk backup` gebruikt `sqlite3.Connection.backup()` (consistente online kopie, ook tijdens gebruik), schrijft naar `{backup_dir}/isk-JJJJMMDD-HHMMSS.sqlite`, controleert de integriteit en ruimt back-ups ouder dan de bewaartermijn op. Gepland via Taakplanner (§14.8). Kopiëren van het bestandssysteem tijdens gebruik is **niet** toegestaan (WAL-bestanden).
- **Herstel.** Service stoppen → `uv run isk restore <back-upbestand>` (controleert integriteit, maakt eerst een kopie van de huidige database, vervangt het bestand, verwijdert `-wal`/`-shm`) → `uv run isk db upgrade` → service starten.

### 12.3 Lagen en verzoekafhandeling

```mermaid
flowchart TB
    Browser[Browser Edge/Chrome] -->|HTTPS + Windows Auth| IIS[IIS: TLS, Windows Auth, URL Rewrite/ARR]
    IIS -->|HTTP 127.0.0.1 + X-ISK-Remote-User| Waitress[Waitress WSGI]
    Waitress --> Web[isk.web: Flask blueprints, forms, templates, auth]
    Web --> Services[isk.services: use cases, transacties, autorisatie, audit]
    Services --> Domain[isk.domain: DR's, conventie-engine, validatie, diff, snapshot]
    Services --> Persistence[isk.persistence: SQLAlchemy-modellen, repositories, Alembic, seed]
    Services --> PDF[isk.pdf: ReportLab-rendering]
    Services --> Integrations[isk.integrations: import- en live-bronnen - interfaces]
    Persistence --> DB[(SQLite-bestand)]
    PDF --> Domain
```

**Verzoekafhandeling (voorbeeld: portaal/API opslaan).**
1. IIS authenticeert de gebruiker en stuurt het verzoek door met `X-ISK-Remote-User`.
2. `isk.web` bepaalt de gebruiker en rol, valideert het CSRF-token en het formulier (vorm/typen), en roept `PortaalApiService.opslaan(...)` aan.
3. De service opent een transactie, controleert de rol en `versie_teller`, laadt het product-aggregaat via repositories en zet het om naar domeinobjecten (dataclasses).
4. De domeinmodule valideert (VR-xxx) en berekent afgeleide waarden (`herbereken`), puur in het geheugen.
5. De service schrijft de wijzigingen, veldstatussen en auditregels weg, verhoogt `versie_teller` en commit.
6. `isk.web` rendert het (gedeeltelijke) HTML-antwoord met bevindingen; bij HTMX alleen het gewijzigde fragment.

### 12.4 Mappenstructuur

```
isk/
├── pyproject.toml            # metadata, dependencies, ruff/mypy/pytest-config, scripts
├── uv.lock                   # vastgepinde versies (in git)
├── .python-version           # 3.13
├── README.md
├── CHANGELOG.md
├── CLAUDE.md                 # ontwikkelrichtlijnen (uit §13)
├── config.example.toml       # voorbeeldconfiguratie, zonder geheimen
├── alembic.ini
├── deploy/
│   ├── install-service.ps1   # NSSM-service-installatie
│   ├── web.config            # IIS reverse proxy + header-regel
│   └── register-backup-task.ps1
├── docs/
│   ├── PRD.md  ISK_data_v2.md  architectuur.md  datamodel.md  beheer.md
│   └── adr/ 0001-webframework.md … 0010-configuratie.md
├── src/isk/
│   ├── __init__.py
│   ├── cli.py                # `isk` CLI: serve, db upgrade, seed, backup, restore, create-user
│   ├── config.py             # laden/valideren van TOML + omgevingsvariabelen
│   ├── domain/               # GEEN Flask/SQLAlchemy-imports
│   │   ├── codes.py          # stabiele codes van systeemwaarden (Omgeving, Tier, ...)
│   │   ├── model.py          # dataclasses van het product-aggregaat
│   │   ├── refdata.py        # dataclasses voor referentiedata en regelset
│   │   ├── conventions/      # template.py (engine), server_name.py (NC-01), registry.py
│   │   ├── derivation/       # tenant.py, vm.py, endpoints.py, loadbalancer.py, database.py, cluster.py, kubernetes.py, recalc.py
│   │   ├── validation/       # rules.py (VR-xxx), findings.py (niveaus)
│   │   ├── overrides.py      # veldstatus-logica (AR-3 t/m AR-6)
│   │   ├── snapshot.py       # opbouw snapshot
│   │   ├── diff.py           # versievergelijking
│   │   └── versioning.py     # versienummerregels (§10.3)
│   ├── persistence/
│   │   ├── db.py             # engine, sessie, SQLite-pragma's
│   │   ├── models/           # SQLAlchemy-modellen per entiteit
│   │   ├── repositories/     # laden/opslaan aggregaten, mappers domein <-> ORM
│   │   ├── migrations/       # Alembic env + versions/ (beschrijvende namen)
│   │   └── seed/             # seed-data (JSON) + seeder
│   ├── services/             # product_service, vm_service, database_service, portal_service,
│   │                         # publish_service, convention_service, refdata_service,
│   │                         # product_deletion_service, import_export_service, audit_service, user_service
│   ├── integrations/
│   │   ├── ports.py          # ProductImportSource, LiveDataProvider (Protocols)
│   │   ├── json_import.py    # v1-implementatie eigen JSON-formaat
│   │   └── null_live.py      # "geen bron"-implementatie
│   ├── pdf/
│   │   ├── builder.py        # documentopbouw (hoofdstukken)
│   │   ├── styles.py         # opmaak, kop-/voettekst, watermerk
│   │   └── tables.py
│   └── web/
│       ├── app.py            # create_app()
│       ├── auth.py           # gebruiker uit header/dev-modus, rol-decorators
│       ├── blueprints/       # products, vms, databases, portals, versions, admin, audit, io
│       ├── forms/
│       ├── templates/        # Jinja2 (base, partials voor HTMX)
│       └── static/           # css/, vendor/htmx-<versie>.min.js
└── tests/
    ├── unit/domain/          # DR-, NC-, VR-tests
    ├── integration/          # services + SQLite (tijdelijke database), routes via Flask test client
    ├── pdf/                  # PDF-inhoudstests
    └── fixtures/             # testscenario's (§15.5), voorbeeld-JSON
```

### 12.5 Dependencies

Versies worden vastgelegd in `uv.lock` (actuele stabiele versie op het moment van `uv add`).

| Package | Soort | Motivatie |
|-|-|-|
| `flask` | runtime | Webframework (ADR-001). |
| `flask-wtf` | runtime | Formulierafhandeling en CSRF-bescherming (NFR-011). |
| `sqlalchemy` | runtime | ORM (ADR-002). |
| `alembic` | runtime | Databasemigraties; ook in productie nodig voor `isk db upgrade`. |
| `reportlab` | runtime | PDF-generatie (ADR-003). |
| `waitress` | runtime | WSGI-server op Windows (ADR-004). |
| `pydantic` | runtime | Schema-validatie van JSON-import/-export en snapshots (NFR-014). |
| `pytest` | dev | Testframework. |
| `pytest-cov` | dev | Dekkingsmeting (NFR-053). |
| `ruff` | dev | Linter en formatter (NFR-051). |
| `mypy` | dev | Typecontrole (NFR-052). |
| `pypdf` | dev | Tekst uit PDF's halen in PDF-tests (§15.3). |

Geen andere runtime-dependencies zonder ADR. HTMX wordt als één bestand in `static/vendor/` meegeleverd (geen npm) (A-28). `click` komt mee met Flask en wordt voor de CLI gebruikt.


---

## 13. Ontwikkelrichtlijnen

Dit hoofdstuk is geschreven als basis voor `CLAUDE.md`. Claude Code neemt het in stap 0.1 (bijna) letterlijk over en houdt het daarna bij.

### 13.1 Commando's

| Doel | Commando |
|-|-|
| Python installeren | `uv python install` (versie uit `.python-version`) |
| Omgeving bijwerken | `uv sync` (ontwikkeling) / `uv sync --frozen --no-dev` (productie) |
| Dependency toevoegen | `uv add <package>` / `uv add --dev <package>` (plus motivatie in §12.5 en eventueel een ADR) |
| Applicatie lokaal starten | `uv run isk serve --dev` |
| Tests | `uv run pytest` |
| Tests met dekking | `uv run pytest --cov=isk --cov-report=term-missing` |
| Lint | `uv run ruff check .` |
| Formatteren | `uv run ruff format .` (controle: `uv run ruff format --check .`) |
| Typecontrole | `uv run mypy` |
| Migratie maken | `uv run alembic revision --autogenerate -m "<beschrijvende_naam>"` |
| Migraties uitvoeren | `uv run isk db upgrade` |
| Seed | `uv run isk seed` |
| Testscenario's laden (alleen in tests) | via pytest-fixtures uit `tests/fixtures/` (§15.5); niet beschikbaar in de applicatie |

**Verboden:** `pip`, `python -m venv`, handmatig geactiveerde virtualenvs, globale Python-installaties, geheimen in code of git, `--no-verify`.

### 13.2 Structuur

1. Houd de lagen uit §12.3 strikt gescheiden. Afhankelijkheden lopen alleen naar beneden: `web → services → (domain, persistence, pdf, integrations)`; `persistence`, `pdf` en `integrations` mogen `domain` gebruiken; `domain` gebruikt niets van de andere lagen (NFR-050).
2. Alle afleidingsregels, conventies, validaties, versienummering, snapshot en diff staan in `isk.domain` als zuivere functies of onveranderlijke dataclasses (`@dataclass(frozen=True)`). Ze krijgen referentiedata en regelset als parameters mee, nooit via globale toestand of database.
3. Transacties, autorisatie en audit staan alleen in `isk.services`. Routes bevatten geen bedrijfslogica: parsen, service aanroepen, renderen.
4. SQLAlchemy-modellen bevatten geen bedrijfslogica; repositories zetten ORM-objecten om naar domeinobjecten en terug.
5. Eén verantwoordelijkheid per functie; maximaal ongeveer 40 regels (NFR-056). Geen gedupliceerde logica: één implementatie per DR/VR, aangeroepen vanuit UI en import.
6. Geen dode code, uitgecommentarieerde code of ongebruikte imports.
7. Geen magische waarden: referentiedata en conventies komen uit de database; stabiele codes van systeemwaarden staan als `StrEnum` in `isk.domain.codes` (NFR-055). Instellingen staan in `config.toml` of omgevingsvariabelen.

### 13.3 Stijl en naamgeving

- PEP 8, afgedwongen door Ruff (regelsets o.a. `E`, `F`, `W`, `I`, `N`, `UP`, `B`, `C4`, `SIM`, `D`, `C901`, `PL`); regellengte 100; configuratie in `pyproject.toml`.
- Type hints overal; `from __future__ import annotations` niet nodig op 3.13. mypy strict voor `domain` en `services`.
- **Identifiers in het Engels**, behalve domeinbegrippen. Velden uit `ISK_data_v2.md` heten in code exact zoals in v2, in kleine letters: `product_code`, `tenant_ap`, `lb_vip_naam`, `server_pool`, `cluster_members`. Domeinbegrippen die geen v2-veld zijn mogen Nederlands blijven waar dat duidelijker is (`kavel`, `omgeving`, `regelset`, `veldstatus`), consequent toegepast.
- Klassen `PascalCase`, functies en variabelen `snake_case`, constanten `UPPER_SNAKE_CASE`.
- DR-functies heten `derive_<veld>` (bijv. `derive_endpoint_fe`), validaties `check_<onderwerp>` (bijv. `check_server_name`).
- Tabellen in de database: enkelvoud, kleine letters, Nederlands zoals §6 (`product`, `vm`, `portaal_api_omgeving`).

### 13.4 Docstrings en commentaar

- Elke module, klasse en publieke functie heeft een **Nederlandse** docstring in Google-stijl met `Args:`, `Returns:` en `Raises:` (NFR-061).
- Functies die een regel implementeren, noemen het ID op de eerste regel en verwijzen naar de bron, bijvoorbeeld:

  ```python
  def derive_endpoint_fe(
      product_code: str, segment: str, omgeving: Omgeving, domein: str,
      portal_type: PortalType, backend_only: bool, convention: ConventionVersion,
  ) -> str | None:
      """DR-011: leid Endpoint_FE af (NC-02, B-5).

      Args:
          product_code: Product_code in kleine letters.
          ...
      Returns:
          Het endpoint in kleine letters, of None bij RestAPI/SoapService of een backend-context.
      Raises:
          ConventionError: als de conventie geen variant voor de omgeving heeft.
      """
  ```
- Commentaar legt uit **waarom**, niet wat: bijvoorbeeld `# B-6: Levering → /data is bewust zo vastgesteld; niet "corrigeren".`

### 13.5 Tests

- Pytest; testbestanden spiegelen de modulestructuur. Testnamen beschrijven het gedrag en bevatten het ID: `test_dr011_portaal_in_ontwikkel_krijgt_dev_achtervoegsel`, `test_vr020_omgevingsletter_b_geeft_waarschuwing`.
- Elke DR, NC en VR heeft minstens één positieve en één negatieve test (NFR-054); gebruik `pytest.mark.parametrize` voor tabellen met voorbeelden uit dit PRD.
- Integratietests gebruiken een tijdelijke SQLite-database per test (fixture), met migraties + seed.
- Geen tests die afhankelijk zijn van volgorde, tijdstip (gebruik een vaste klok-fixture) of netwerk.
- Alle tests, Ruff (check + format --check) en mypy slagen voordat een stap klaar is.

### 13.6 Projectdocumentatie

| Bestand | Inhoud | Bijwerken |
|-|-|-|
| `README.md` | Doel, vereisten, installatie (dev), starten, tests, een test-ISK maken en verwijderen, rondleiding mappenstructuur | Bij elke stap waarin iets daarvan verandert |
| `docs/architectuur.md` | Lagen, Mermaid-diagram, verzoekafhandeling, uitbreidingspunten | Bij architectuurwijziging |
| `docs/datamodel.md` | Datamodel zoals gebouwd (ER-diagram, tabellen), verschillen t.o.v. PRD gemotiveerd | Bij elke migratie |
| `docs/beheer.md` | Conventie/referentiedata wijzigen, gebruikers, back-up en herstel, updaten | Bij elke beheerrelevante wijziging |
| `docs/adr/NNNN-<onderwerp>.md` | Context, besluit, gevolgen, alternatieven (ADR-001 t/m ADR-010 + nieuwe) | Bij elk nieuw besluit |
| `CHANGELOG.md` | Per stap: toegevoegd/gewijzigd/opgelost, met FR/DR-ID's (Keep a Changelog-formaat) | Bij elke stap |
| `CLAUDE.md` | Dit hoofdstuk | Bij gewijzigde afspraken |

Migraties hebben een beschrijvende naam (`0003_voeg_veldstatus_toe.py`), nooit alleen een hash.

### 13.7 Definition of Done per stap

Een stap uit §17 is klaar als:

1. alle requirements van de stap zijn gebouwd en aantoonbaar (acceptatiecriteria als test of als handmatige teststap in de CHANGELOG-entry);
2. `uv run pytest` slaagt en de dekkingsdrempels (NFR-053) worden gehaald;
3. `uv run ruff check .`, `uv run ruff format --check .` en `uv run mypy` geven geen fouten;
4. nieuwe of gewijzigde DR/NC/VR-implementaties hebben ID-docstrings en tests met positieve en negatieve voorbeelden;
5. schemawijzigingen zitten in een Alembic-migratie met beschrijvende naam, en `docs/datamodel.md` is bijgewerkt;
6. `CHANGELOG.md`, `README.md` (indien relevant), `docs/*` en ADR's zijn bijgewerkt;
7. de applicatie start met `uv run isk serve --dev`, en een handmatig aangemaakte test-ISK met de gegevens van die stap is in te voeren en (vanaf stap 1.3) weer te verwijderen zonder fouten;
8. er is één commit (of een kleine reeks) per stap met een Nederlandse, beschrijvende commitboodschap die de stap-ID noemt (bijv. `Stap 1.4: VM's en File Shares`).

---

## 14. Installatie en deployment op Windows Server 2022

Alle commando's in een PowerShell-venster als Administrator, tenzij anders vermeld. Paden zijn voorbeelden; leg de gekozen paden vast in `docs/beheer.md`.

### 14.1 Voorbereiding

1. Server: Windows Server 2022, ≥ 2 vCPU, 4 GB RAM, 20 GB vrije schijfruimte op een **lokale** schijf (bijv. `D:`), domeinlid, DNS-naam (bijv. `isk.<intern domein>`) en een TLS-certificaat voor die naam.
2. Serviceaccount: een (bij voorkeur group managed) serviceaccount `svc-isk` met "Log on as a service", schrijfrechten op `D:\isk\data`, `D:\isk\logs`, `D:\isk\uv` en de back-upmap, en leesrechten op `D:\isk\app`.
3. Mappen aanmaken:
   ```powershell
   New-Item -ItemType Directory -Force D:\isk\app, D:\isk\data, D:\isk\logs, D:\isk\uv\python, D:\isk\uv\cache, E:\backup\isk
   ```

### 14.2 Chocolatey en systeemcomponenten

```powershell
# Chocolatey (indien nog niet aanwezig) volgens de officiële installatie-instructie van chocolatey.org
choco install git -y
choco install uv -y          # als de Chocolatey-versie te oud is: officiële uv-installer gebruiken
choco install nssm -y
```

Python-installaties en uv-cache op een gedeelde locatie, zodat het serviceaccount erbij kan (machinebreed):

```powershell
[Environment]::SetEnvironmentVariable("UV_PYTHON_INSTALL_DIR", "D:\isk\uv\python", "Machine")
[Environment]::SetEnvironmentVariable("UV_CACHE_DIR", "D:\isk\uv\cache", "Machine")
# Nieuw PowerShell-venster openen zodat de variabelen gelden.
```

### 14.3 Applicatie installeren

```powershell
cd D:\isk
git clone <repository-url> app
cd D:\isk\app
uv python install            # installeert de versie uit .python-version
uv sync --frozen --no-dev   # maakt .venv op basis van uv.lock
```

### 14.4 Configuratie

`D:\isk\config.toml` (kopie van `config.example.toml`, zonder geheimen):

```toml
[app]
env = "production"

[server]
host = "127.0.0.1"
port = 8080
threads = 8

[database]
path = "D:/isk/data/isk.sqlite"

[auth]
mode = "header"                       # "dev" alleen voor ontwikkeling
header = "X-ISK-Remote-User"
trusted_proxies = ["127.0.0.1"]

[logging]
level = "INFO"
dir = "D:/isk/logs"

[backup]
dir = "E:/backup/isk"
retention_days = 30
```

Geheimen als omgevingsvariabele van de service (§14.6): `ISK_SECRET_KEY` (willekeurige string van ≥ 32 tekens, bijv. gegenereerd met `uv run python -c "import secrets; print(secrets.token_urlsafe(48))"`). Het pad naar de configuratie: `ISK_CONFIG=D:\isk\config.toml`.

### 14.5 Database initialiseren en eerste beheerder

```powershell
cd D:\isk\app
$env:ISK_CONFIG = "D:\isk\config.toml"
uv run --frozen --no-dev isk db upgrade
uv run --frozen --no-dev isk seed
uv run --frozen --no-dev isk create-user "DOMEIN\beheerder" --rol beheerder --naam "Naam Beheerder"
```

### 14.6 Windows-service met NSSM

Gebruik het echte pad van `uv.exe`, niet de Chocolatey-shim (een shim start een kindproces dat NSSM niet netjes stopt). Bepaal het pad met `Get-ChildItem C:\ProgramData\chocolatey\lib\uv -Recurse -Filter uv.exe`.

```powershell
$uv = "C:\ProgramData\chocolatey\lib\uv\tools\uv.exe"   # pad controleren
nssm install ISK $uv "run --frozen --no-dev isk serve"
nssm set ISK AppDirectory D:\isk\app
nssm set ISK AppEnvironmentExtra "ISK_CONFIG=D:\isk\config.toml" "ISK_SECRET_KEY=<geheim>" "UV_PYTHON_INSTALL_DIR=D:\isk\uv\python" "UV_CACHE_DIR=D:\isk\uv\cache"
nssm set ISK ObjectName "DOMEIN\svc-isk$" ""             # gMSA; bij gewoon account: wachtwoord opgeven
nssm set ISK Start SERVICE_AUTO_START
nssm set ISK AppExit Default Restart
nssm set ISK AppRestartDelay 5000
nssm set ISK AppStdout D:\isk\logs\service-stdout.log
nssm set ISK AppStderr D:\isk\logs\service-stderr.log
nssm set ISK AppRotateFiles 1
nssm set ISK AppRotateBytes 10485760
nssm start ISK
```

Controle: `Invoke-WebRequest http://127.0.0.1:8080/health` geeft `200` met `{"status": "ok", "database": "ok", "migraties": "actueel"}`. (`/health` is alleen vanaf `127.0.0.1` bereikbaar en vereist geen login.)

`deploy/install-service.ps1` bevat deze stappen als script met parameters.

### 14.7 IIS als reverse proxy met Windows Authentication

```powershell
Install-WindowsFeature Web-Server, Web-Windows-Auth, Web-Mgmt-Console
choco install urlrewrite -y
choco install iis-arr -y
# ARR-proxy aanzetten
Set-WebConfigurationProperty -PSPath 'MACHINE/WEBROOT/APPHOST' -Filter 'system.webServer/proxy' -Name 'enabled' -Value 'True'
# Servervariabele toestaan die de header zet
& "$env:windir\system32\inetsrv\appcmd.exe" set config -section:system.webServer/rewrite/allowedServerVariables /+"[name='HTTP_X_ISK_REMOTE_USER']" /commit:apphost
```

Daarna: site `ISK` aanmaken met fysiek pad `D:\isk\iis` (bevat alleen `web.config`), HTTPS-binding met het certificaat, Anonymous Authentication **uit**, Windows Authentication **aan**. `deploy/web.config`:

```xml
<configuration>
  <system.webServer>
    <rewrite>
      <rules>
        <rule name="ISK reverse proxy" stopProcessing="true">
          <match url="(.*)" />
          <serverVariables>
            <set name="HTTP_X_ISK_REMOTE_USER" value="{LOGON_USER}" />
          </serverVariables>
          <action type="Rewrite" url="http://127.0.0.1:8080/{R:1}" />
        </rule>
      </rules>
    </rewrite>
    <security>
      <requestFiltering>
        <requestLimits maxAllowedContentLength="10485760" />
      </requestFiltering>
    </security>
  </system.webServer>
</configuration>
```

De regel overschrijft altijd een door de client meegestuurde header met dezelfde naam. IIS met Windows Authentication is een randvoorwaarde voor de installatie (Q-09).

### 14.8 Back-up inplannen

```powershell
$action  = New-ScheduledTaskAction -Execute "C:\ProgramData\chocolatey\lib\uv\tools\uv.exe" -Argument "run --frozen --no-dev isk backup" -WorkingDirectory "D:\isk\app"
$trigger = New-ScheduledTaskTrigger -Daily -At 02:00
Register-ScheduledTask -TaskName "ISK back-up" -Action $action -Trigger $trigger -User "DOMEIN\svc-isk$" -LogonType Password
```

(Omgevingsvariabele `ISK_CONFIG` machinebreed zetten of in een wrapper-script; `deploy/register-backup-task.ps1` regelt dit.) Neem `E:\backup\isk` op in de reguliere serverback-up.

### 14.9 Updaten

```powershell
nssm stop ISK
uv run --frozen --no-dev isk backup
cd D:\isk\app; git pull                # of nieuwe release uitpakken
uv sync --frozen --no-dev
uv run --frozen --no-dev isk db upgrade
uv run --frozen --no-dev isk seed       # idempotent; voegt alleen nieuwe seedwaarden toe
nssm start ISK
```

---

## 15. Teststrategie

### 15.1 Unit tests (domein)

Zonder database of Flask. Minimaal:

**Servernaamvalidatie (NC-01, VR-004 t/m VR-007, VR-020, DR-005 t/m DR-008):**

| Invoer | Verwacht | Regel |
|-|-|-|
| `MS-APPP-A01` | geldig; platform MS, alias APP, Tier BE, Omgeving P, OS Windows, kavel-letter A | NC-01, DR-006/007/008 |
| `MS-WEBO-A01` | geldig; FE, O | NC-01 |
| `LX-DBSA-K01` | geldig; DB, A, Ubuntu | NC-01 |
| `MS-DBET-U01` | geldig; Reporting, T | NC-01 |
| `ms-appp-a01` | genormaliseerd tot `MS-APPP-A01`, geldig | A-04 |
| `MS-DEVO-001` | toegestaan met de DEVO-waarschuwing; omgeving uit tabblad | VR-020 |
| `MS-DEVO-U01` | toegestaan met de DEVO-waarschuwing; leest als rol `DEV` in omgeving O | VR-020 |
| `MS-WEBOTA-S01` | toegestaan met de OTA-waarschuwing; omgeving uit tabblad | VR-020 |
| `MS-APPB-A01` | toegestaan met de beheerdomein-waarschuwing; omgeving uit tabblad | VR-020 |
| `MS-APPP-A1` | toegestaan met waarschuwing (volgnummer 1 cijfer) | VR-004 |
| `XX-APPP-A01` | toegestaan met waarschuwing (onbekend platform); OS leeg | VR-004 |
| `LB-APPP-A01`, `VA-…`, `NS-…`, `PD-…` | toegestaan met waarschuwing (geen platform voor een VM); OS leeg | VR-004, NC-01 |
| `MS-APPX-A01` | toegestaan met waarschuwing (onbekende omgevingsletter); omgeving uit tabblad | VR-004, DR-007 |
| `MSAPPPA01` | toegestaan met waarschuwing (niet ontleedbaar) | VR-004 |
| `MS-XYZP-A01` | geldig patroon; Tier leeg + waarschuwing VR-005 | VR-005 |
| `MS-APPP-Z01` bij kavel Algemeen | waarschuwing kavel-letter (verwacht A) | VR-007 |
| `LX-APPP-A01` met OS overschreven naar Windows | waarschuwing platform/OS | VR-006 |
| Windows/APP/P/Algemeen, volgnummer 01, met bestaand `MS-APPP-A01` | geweigerd: volgnummer niet vrij, eerstvolgende is 02 | DR-005 |
| Windows/APP/P/Algemeen, volgnummer 2, met bestaand `MS-APPP-A01` | `MS-APPP-A02` | DR-005 |

**Afleidingsregels:** per DR-001 t/m DR-033 alle voorbeelden uit §7.2 als geparametriseerde test, plus het geval "ontbrekende invoer" en (waar van toepassing) "overschreven". Speciale aandacht:
- DR-011: `-dev` alleen bij FE in O/T; geen FE bij RestAPI/SoapService of backend-context; A gebruikt het A-domein (template-fout niet overnemen).
- DR-014: Levering → `/data`, Verwerking → `/leveren` (regressietest tegen "correctie").
- DR-003/DR-004: Landingzone vs. Greenfield; UZI-product heeft O/T in 10000111.
- DR-009: OLAV gebruikt standaarddomeinen, niet `oal*`.
- DR-020/026/027: met en zonder suffix; hoofdletters.
- DR-025: één AG per MSSQL OLTP-database; één InnoDB Cluster voor alle MySQL OLTP-databases; geen cluster voor Rapportage of O/T.

**Conventie-engine:** onbekende placeholder → fout; ongebalanceerde accolades → fout; ontbrekende variant voor een omgeving → fout; hoofdletterinstelling; variantkeuze (context > omgeving > algemeen); sjabloon → regex → ontleden (round trip).

**Overige domeinlogica:** overschrijven/terugzetten/melding (AR-3 t/m AR-6), versienummering (§10.3, alle overgangen), diff (toegevoegd/verwijderd/gewijzigd per objecttype), bevindingniveaus en de blokkade van definitief.

### 15.2 Integratietests

Met tijdelijke SQLite-database, migraties en seed, via services en de Flask-testclient:

- seed is idempotent (twee keer draaien → zelfde aantallen; gewijzigde waarde blijft gewijzigd);
- product aanmaken legt ISK en regelset vast; product zonder ISK is onmogelijk (constraint);
- conventiewijziging raakt bestaande producten niet, wel nieuwe (US-06.02), inclusief later toegevoegde objecten bij een bestaand product;
- deactiveren vs. verwijderen van referentiedata (US-06.03);
- RD-03-URL-wijziging werkt door naar niet-overschreven Kubernetes-records (DR-032);
- gedeelde VM: koppelen, ontkoppelen, herberekening bij verwijderen (FR-103), verschillende tenants (VR-019);
- optimistic locking geeft conflict (NFR-021);
- autorisatie: voor elke wijzigende route krijgt een Lezer 403 (NFR-012); "Product verwijderen" door een Lezer of Invoerder geeft 403;
- **product verwijderen**: na het verwijderen van D1 bestaan van D1 geen product, ISK, versies, PDF's, databases, clusters, LB's, Kubernetes-records, portalen, veldstatussen, regelset-rijen of eigen VM's/File Shares meer (FR-100); de met D2 gedeelde VM's en File Share bestaan nog bij D2, met ongewijzigde Server_pool, Cluster_members en Database_server bij D2 (FR-102, FR-103); tellingen en inhoud van de tabellen van D2–D4, referentiedata, conventies, gebruikers en audit zijn gelijk op de ene nieuwe auditregel na (FR-104, FR-105); een fout halverwege laat niets verwijderd achter (rollback);
- publiceren: versienummer, snapshot, PDF opgeslagen; PDF opnieuw downloaden is byte-gelijk (sha256) ook na wijziging van werkversie en conventie (US-05.03);
- definitief publiceren geweigerd bij Onvolledig; vereist bevestiging bij waarschuwingen;
- import van een geëxporteerd product levert een inhoudelijk gelijk product op (round trip export → import onder andere code);
- back-up en herstel (NFR-031).

### 15.3 PDF-tests

Met `pypdf` (tekstextractie) op PDF's van de testscenario's uit §15.5:
- voorblad bevat Productnaam, Product_code, versie, status, datum;
- elke pagina bevat "Pagina n van m" en de versie in de voettekst;
- inhoudsopgave bevat alle hoofdstukken uit §10.1;
- voorbeeld-PDF bevat op elke pagina "CONCEPT – NIET GEPUBLICEERD"; de PDF van een gepubliceerde versie niet;
- overschreven waarde bevat de `*`-markering en de voetnoot; placeholder bevat "(nog niet bekend)"; Live-velden staan in een kolom met "L";
- alle Endpoint_BE-waarden van het product komen in de PDF voor;
- bij dezelfde snapshot zijn twee gegenereerde PDF's byte-gelijk (`invariant=1`).

### 15.4 Handmatige acceptatietest

Een draaiboek in `docs/beheer.md` (opgesteld in stap 1.8) waarin de tester zelf een test-ISK aanmaakt (bijv. de gegevens van D1 en D2 uit §15.5) en daarmee de user stories US-01.01 t/m US-07.03 doorloopt. De laatste stap is het verwijderen van de test-ISK's met "Product verwijderen", gevolgd door de controle dat ze en hun eigen gegevens weg zijn en dat andere producten ongewijzigd zijn.

### 15.5 Testdata: vier testscenario's (fixtures voor geautomatiseerde tests)

De onderstaande vier producten zijn fixtures voor de geautomatiseerde tests. Ze zijn géén functie van de applicatie: er is geen knop of commando om ze in de productiedatabase te laden. Ze dienen ook als voorbeeld voor wie handmatig een test-ISK maakt (§15.4). Codes beginnen met `tst` en servernamen gebruiken volgnummers vanaf 91, zodat een handmatig nagebouwde test-ISK niet botst met echte gegevens (A-32). IP-adressen komen uit het documentatiebereik 192.0.2.0/24.

**D1 — `tstada` "Test ADA (Landingzone)"**
- Kavel Algemeen, `Tenant_AP` 10000083 VGA → `Tenant_OT` 10000067 O/T. Geen Kubernetes.
- VM's (MS, Windows 2022, Managed): O: `MS-WEBO-A91`, `MS-APPO-A91`, `MS-DBSO-A91`, `MS-DBEO-A91`; T: idem met T; A: `MS-WEBA-A91`, `MS-WEBA-A92`, `MS-APPA-A91`, `MS-APPA-A92`, `MS-DBSA-A91`, `MS-DBSA-A92`, `MS-DBEA-A91`; P: idem met P.
- Databases (MSSQL 2022): OLTP `TSTADA_DEV/_TST/_ACC/_PRD`; Rapportage zonder suffix: `TSTADA_REPORTING_DEV` … `_PRD` op de DBE-servers.
- AG's: A `TSTADA_AG` / `TSTADA_AGLA`, P `TSTADA_AG` / `TSTADA_AGLP`, leden de twee DBS-servers; `AG_listener_VIP` P = 192.0.2.20 (Live).
- Loadbalancers: `tstada-acceptatie-fe`, `tstada-acceptatie-be`, `tstada-productie-fe`, `tstada-productie-be`, Type_LB F5; `LB_VIP` van `tstada-productie-fe` = 192.0.2.10 (Live).
- Portalen/API's: "Klantportaal" (Klant, Portaal; Endpoint_FE O `tstada-web-klant-dev.mso.mhsrijk.nl`); "Zoekdienst" (Systeem Zoek, RestAPI; Endpoint_BE P `tstada-app-systeemzoek.msp.mhscibg.nl`; extern `api.tstada.nl/zoeken`).
- Overschrijving: Endpoint_BE P van Klantportaal = `tstada-klant-api.msp.mhscibg.nl` (toont markering "H").
- File Share `\\test-fs01\gedeeld` (O, T, A, P).

**D2 — `tstdel` "Test gedeelde VM's"**
- Kavel Algemeen, `Tenant_AP` 10000083 VGA.
- Eigen VM's: `MS-WEBO-A93`, `MS-WEBT-A93`, `MS-WEBA-A93`, `MS-WEBP-A93`.
- **Gedeelde VM's** (eigendom D1): `MS-DBSO-A91`, `MS-DBST-A91`, `MS-DBSA-A91`, `MS-DBSA-A92`, `MS-DBSP-A91`, `MS-DBSP-A92`; **gedeelde File Share** `\\test-fs01\gedeeld`.
- Databases MSSQL OLTP `TSTDEL_DEV` … `_PRD`, op de gedeelde servers; AG's `TSTDEL_AG` (A, P) met de gedeelde DBS-servers als leden.
- Portaal "Beheerportaal" (Beheer, Portaal); extern O `ontwikkel.beheer.tstdel.cibg.nl`.
- Doel: gedeelde resources (S-07) en product verwijderen: D1 verwijderen → gedeelde VM's en File Share blijven bij D2 (FR-102, FR-103).

**D3 — `tstk8s` "Test Kubernetes (Landingzone Koppelvlak)"**
- Kavel Koppelvlak, `Tenant_AP` 10000081 Koppelvlak → `Tenant_OT` 10000067.
- `Kubernetes_cluster_OTA` MCP OTA, `Kubernetes_cluster_P` MCP Prod → records O/T/A/P met `NS-TSTK8S-O` … `NS-TSTK8S-P`, placeholder-URL's (markering "nog niet bekend"); Kubernetes_manifests per omgeving als URL met repository en pad, bijv. P: `https://dev.azure.com/test/tstk8s/_git/deploy?path=/helm/productie`.
- Geen FE/BE-VM's → geen loadbalancers.
- VM's (LX, Ubuntu 24.04 LTS): `LX-DBSO-K91`, `LX-DBST-K91`, `LX-DBSA-K91` … `K93`, `LX-DBSP-K91` … `K93`.
- Databases MySQL 8.4 LTS OLTP: `TSTK8S_DEV` … `_PRD` en met suffix `LOG`: `TSTK8S_LOG_DEV` … `_PRD` → InnoDB Clusters in A en P met elk 2 databases en 3 leden.
- Portalen/API's: "Ketenportaal" (Ketenpartner, Portaal; extern P `ketenpartner.tstk8s.cibg.nl`); "Leveringsdienst" (Levering, RestAPI; extern `api.tstk8s.nl/data`; JWT Ja; eHerkenning).

**D4 — `tstuzi` "Test UZI (Greenfield)"**
- Kavel ZorgTSP (UZI), `Tenant_AP` 10000111 RAAC DAF 2022/DEZI → `Tenant_OT` 10000111; Type_LB "Edge tenant DEZI(10000111)".
- VM's (MS, Windows 2025): O: `MS-WEBO-U91`, `MS-APPO-U91`, `MS-DBSO-U91`; T: idem; A en P: `WEB` 91/92, `APP` 91/92, `DBS` 91/92; AD_domain `uzio`/`uzit`/`uzia`/`uzip`, elk gevolgd door `.mhscibg.nl`.
- Database MSSQL 2025 OLTP `TSTUZI_*`; AG's A/P.
- Portaal "Beheerportaal" (Beheer, Portaal): Endpoint_FE O `tstuzi-web-beheer-dev.uzio.mhscibg.nl`, A `tstuzi-web-beheer.uzia.mhscibg.nl`; authenticatie UZI pas en Dezi login.
- Eén bewuste afwijking: een extra VM `MS-APPP-X91` (kavel-letter X) → waarschuwing VR-007 zichtbaar in Volledigheid.

In de tests worden de scenario's als JSON uit `tests/fixtures/scenario/` geladen via dezelfde importservice als gewone JSON-import (geen aparte laadcode). Waar een test een gepubliceerde versie nodig heeft, publiceert de fixture conceptversie 0.1.

---

## 16. Toekomstige uitbreidingen

### 16.1 Uitbreidingspunten in v1

```python
class ProductImportSource(Protocol):
    """Bron die productgegevens levert voor import (v1: eigen JSON; later PSA/Sparx EA)."""
    name: str  # bijv. "json", "psa-csv", "sparx-ea"
    def parse(self, data: bytes) -> ProductImportDto: ...

class LiveDataProvider(Protocol):
    """Bron voor Live-gegevens (later Zabbix, KPN)."""
    name: str  # bijv. "zabbix", "kpn"
    def supported_fields(self) -> frozenset[FieldRef]: ...
    def fetch(self, refs: Sequence[ObjectRef]) -> Mapping[ObjectRef, Mapping[FieldRef, str | None]]: ...
```

- **Registratie** via een registry in `isk.integrations` (configuratie bepaalt welke bronnen actief zijn; v1: `json` en `null`).
- **Herkomst** per veld in `veldstatus.waarde_bron` (`import:psa`, `live:zabbix`), zichtbaar in UI en audit (FR-146).
- **Importbeleid** (vast te stellen bij de bouw van een echte importer): import vult alleen invoervelden; afgeleide velden worden daarna door de applicatie berekend; overschreven of handmatig gewijzigde waarden worden nooit door een import overschreven zonder expliciete keuze in de droog-draai-weergave.

| Uitbreiding | Velden | Bouwstenen in v1 | Wat later nodig is |
|-|-|-|-|
| PSA-import (CSV/JSON) | Alle velden met Bron = PSA | `ProductImportSource`, droog draaien, `waarde_bron` | Mapping van PSA-kolommen naar `ProductImportDto`, update-modus voor bestaande producten |
| Sparx EA-export | Idem | Idem | Parser voor de EA-exportstructuur |
| Zabbix | `IP` (L) | `LiveDataProvider`, `IP`-veld, Bron Zabbix | Zabbix API-client, geplande synchronisatie, credentials in omgevingsvariabelen |
| KPN-loadbalancergegevens | `LB_VIP` (L) | `LiveDataProvider`, Bron KPN | Bestandsuitwisseling of API van KPN |
| AG-listener-VIP | `AG_listener_VIP` (L) | Idem | Bron vaststellen |
| DFW-tags | `DFW_tag` | Veld in datamodel, verborgen (B-11) | Afleidingsregel (nieuwe DR + NC), UI tonen |
| vSphere-clusters | (nieuw) | `tenant`-tabel uitbreidbaar | Tabel `vsphere_cluster` (CL01, CL05, CL07, CL09, CL11, locatie) gekoppeld aan tenant |

### 16.2 JSON-exportformaat (schema-versie 1, ingekort)

```json
{
  "schema_versie": 1,
  "soort": "product",
  "geexporteerd_op": "2026-12-21T10:00:00Z",
  "product": {
    "productnaam": "Test ADA (Landingzone)",
    "product_code": "tstada",
    "kavel": "ALGEMEEN",
    "tenant_ap": "10000083",
    "tenant_ot": {"waarde": "10000067", "status": "automatisch"},
    "kubernetes_cluster_ota": null,
    "kubernetes_cluster_p": null
  },
  "vms": [
    {"server_naam": "MS-WEBP-A91", "omgeving": {"waarde": "P", "status": "automatisch"},
     "tier": {"waarde": "FE", "status": "automatisch"},
     "os": {"waarde": "WINDOWS", "status": "automatisch"}, "os_versie": "2022",
     "beheer": "MANAGED", "vlan": null, "ip": null}
  ],
  "file_shares": [], "loadbalancers": [], "databases": [], "availability_groups": [],
  "innodb_clusters": [], "kubernetes": [],
  "portalen_apis": [
    {"naam": "Klantportaal", "context": "KLANT", "type": "PORTAAL",
     "omgevingen": {"P": {"endpoint_be": {"waarde": "tstada-klant-api.msp.mhscibg.nl",
                                          "status": "overschreven",
                                          "afgeleide_waarde_bij_overschrijving": "tstada-app-klant.msp.mhscibg.nl"}}}}
  ]
}
```

Referentiewaarden worden met hun `code` uitgewisseld. Het volledige schema staat als pydantic-model in `isk.services.import_export` en wordt gedocumenteerd in `docs/datamodel.md`.

---

## 17. Fasering en roadmap

Elke stap is een afgeronde, testbare eenheid die Claude Code één voor één uitvoert, met de Definition of Done uit §13.7. "Product verwijderen" zit vanaf stap 1.3 in het MVP en groeit per stap mee met de objecten die erbij komen, zodat een test-ISK op elk moment volledig te verwijderen is.

### Fase 0 — Fundament

| Stap | Inhoud | Requirements |
|-|-|-|
| 0.1 | Projectskelet: `uv init` (src-layout), `.python-version` (3.13), `pyproject.toml` met Ruff/mypy/pytest-config, CLI-skelet (`isk --help`), configuratie laden (`config.py`), `README.md`, `CHANGELOG.md`, `CLAUDE.md` (uit §13), ADR-001 t/m ADR-010, `config.example.toml`, importgrenstest (NFR-050). | NFR-050, -051, -052, -060, -061, -071 |

### Fase 1 — MVP (invoeren, afleiden, publiceren, test-ISK verwijderen)

| Stap | Inhoud | Requirements |
|-|-|-|
| 1.1 | Domeinmodule: codes, dataclasses, conventie-engine (sjablonen, varianten, hoofdletters, regex), NC-01-validatie, DR-001 t/m DR-033, VR-001 t/m VR-025, overschrijflogica, versienummering. Alleen unit tests. | §7, §8.3, NFR-054 |
| 1.2 | Persistentie: SQLAlchemy-modellen voor alle tabellen uit §6 en §8, eerste migratie, seed (§8) + `isk db upgrade` / `isk seed`, repositories, SQLite-pragma's. | FR-002, FR-093, NFR-021, NFR-033 |
| 1.3 | Web-basis: app factory, layout, auth (dev- en header-modus), rollen, CSRF, foutpagina's, audit-schrijven; productoverzicht (basis), product aanmaken/wijzigen met Tenant-afleiding en impactoverzicht; **product verwijderen (basis: product, ISK, regelset; overzicht, bevestiging met Product_code, alleen Beheerder, auditregel)**; CLI `create-user`. | FR-001–011, FR-100, FR-101, FR-104, FR-105, FR-130–134 |
| 1.4 | VM's en File Shares: toevoegen met voorstel, valideren, koppelen/ontkoppelen (delen), herberekening (AR-1), veldstatus, overschrijven/terugzetten/meldingen in UI; afhankelijke keuzelijsten (HTMX). Product verwijderen uitgebreid met VM's en File Shares, inclusief behoud van gedeelde VM's/File Shares. | FR-020–028, FR-040–046, FR-056, FR-102, FR-103 |
| 1.5 | Databases, AG's, InnoDB Clusters, loadbalancers: databases in alle vier de omgevingen, servers per omgeving, clusters en leden, LB-aanmaak, Server_pool, FR-030. Product verwijderen uitgebreid met deze objecten. | FR-030, FR-047–050 |
| 1.6 | Kubernetes en Portaal/API: records per omgeving, endpoints, extern koppelvlak, authenticatie. Product verwijderen uitgebreid met deze objecten; testscenario-fixtures compleet (§15.5). | FR-051–055, FR-057 |
| 1.7 | Volledigheidscontrole (tabblad) en ISK-weergave (S-04) met markeringen en legenda. | FR-060–065, FR-070 |
| 1.8 | Publiceren: versienummering, snapshot, PDF (ReportLab, §10.2), versiegeschiedenis, download; product verwijderen uitgebreid met versies en PDF's. Handmatig acceptatiedraaiboek (§15.4). | FR-071–075, FR-078, FR-100 |

**MVP-oplevering na stap 1.8:** de opdrachtgever kan een test-ISK aanmaken, gegevens invoeren, een ISK genereren en als PDF exporteren, en de test-ISK met al zijn eigen gegevens weer verwijderen.

### Fase 2 — Beheer

| Stap | Inhoud | Requirements |
|-|-|-|
| 2.1 | Beheerschermen referentiedata (S-11): toevoegen, wijzigen, deactiveren, gebruikstelling, verwijderen bij gebruik 0, systeemwaarden; directe doorwerking RD-03-URL. | FR-080, FR-088–091, DR-032 |
| 2.2 | Conventiebeheer (S-09, S-10): nieuwe versie, placeholdercontrole, voorbeeld, versiegeschiedenis, NC-01-validatie bewerken, nieuwe contextvariant; KT-beheer; regelset van één product bijwerken. | FR-080–087, FR-092, FR-094 |
| 2.3 | Gebruikersbeheer (S-13); audit-trailscherm met filters en CSV (S-15). | FR-132, FR-135 |

### Fase 3 — Raadplegen en vergelijken

| Stap | Inhoud | Requirements |
|-|-|-|
| 3.1 | Zoeken en filters (volledig), globale zoekfunctie, gedeelde resources (S-07) en VM/File Share-detail (S-08). | FR-120–123 |
| 3.2 | Versievergelijking (S-06), voorbeeld-PDF, actie "Herberekenen" met verschilweergave. | FR-029, FR-076, FR-077 |

### Fase 4 — Import/export en productierijp

| Stap | Inhoud | Requirements |
|-|-|-|
| 4.1 | JSON-export/-import van producten en referentiedata (droog draaien), integratie-ports en registry, `waarde_bron`. | FR-140–146 |
| 4.2 | Back-up/herstel-CLI, logging, beveiligingsheaders, `/health`, performancetest met gegenereerde dataset (500 producten), toegankelijkheidsscan. | NFR-001–005, NFR-010–016, NFR-030–036, NFR-040 |
| 4.3 | Deployment: `deploy/`-scripts, IIS `web.config`, NSSM, `docs/beheer.md` (installatie, update, back-up), proefinstallatie volgens §14. | NFR-020, NFR-070, FR-130 |

---

## 18. Aannames en open vragen

### 18.1 Aannames

| ID | Aanname / voorstel | Raakt |
|-|-|-|
| A-01 | Python 3.13 (actueel, breed ondersteund door alle gekozen packages). | §12, §14 |
| A-02 | Product_code bij voorkeur: 2–15 tekens, begint met een letter, alleen `a–z` en `0–9`; anders een waarschuwing. Liever geen koppeltekens of underscores, omdat die als scheidingsteken in conventies dienen (`-`, `_`). | VR-001 |
| A-03 | Heeft een kavel precies één tenant, dan wordt `Tenant_AP` automatisch voorgeselecteerd (uitwerking van "automatisch gaat voor handmatig"). | DR-002 |
| A-04 | Het volgnummer is handmatig; is een nummer bezet, dan noemt de melding het eerstvolgende vrije nummer (besluiten 1.8 en 1.16). Invoer van Server_naam wordt naar hoofdletters genormaliseerd. | DR-005 |
| A-05 | Met een platform zonder OS-koppeling wordt geen Server_naam samengesteld (DR-005). Voert de gebruiker zelf een Server_naam met zo'n platform of een onbekend platform in, dan blijft het OS leeg en kiest de gebruiker het OS handmatig. | DR-008 |
| A-06 | Een VM of File Share heeft geen eigenaar; producten worden erop gehost (besluit 1.12). Tenant en AD_domain van een VM volgen uit alle producten op de VM. Een VM staat altijd in precies één tenant, dus producten op dezelfde VM staan in dezelfde tenant (VR-019); hun kavels mogen verschillen. De naam van een VM wordt gelezen met de regelset van het langst gekoppelde product. | DR-004, DR-009, FR-103, VR-019, Q-07 |
| A-07 | Een File Share wordt als geheel aan een product gekoppeld; de omgevingen zijn een eigenschap van de share (v2 §3.4), niet van de koppeling. | §6.3.5 |
| A-08 | Loadbalancers worden automatisch aangemaakt en, als ze geen handmatige gegevens bevatten, automatisch verwijderd (FR-030). | DR-015 |
| A-09 | Kubernetes-records worden automatisch aangemaakt per omgeving met een gekozen cluster. `Kubernetes_manifests` is per omgeving één URL naar de versioned source code repository, inclusief het pad waar de Kubernetes-YAML-bestanden, Helm-charts of Kustomize-bestanden staan (Q-04). Het soort bestanden (Plain YAML/Kustomize/Helm, v2 §3.9) wordt niet als apart veld vastgelegd. | DR-031, Q-04 |
| A-10 | Een cluster met minder dan 2 leden levert een waarschuwing op (bij 0 leden: Onvolledig). | VR-013 |
| A-11 | De omgeving van een database wordt bij het aanmaken vastgelegd: één record per omgeving, altijd alle vier; afleiding uit de naam dient alleen voor overschreven namen. | DR-021 |
| A-12 | Database_suffix: bij voorkeur 1–20 hoofdletters/cijfers, invoer naar hoofdletters genormaliseerd; afwijken geeft een waarschuwing. Een suffix is alleen verplicht bij een tweede OLTP-database met hetzelfde RDBMS (VR-009); andere dubbele namen houdt VR-010 tegen. | VR-009, VR-010 |
| A-13 | Afgeleide waarden worden opgeslagen (gematerialiseerd) en herberekend bij wijziging van invoer binnen het product. Wijzigingen in niet-naamgevende referentiedata werken niet vanzelf door in bestaande waarden; daarvoor is er de actie "Herberekenen". | §7.1, FR-029 |
| A-14 | Uitzondering op A-13: `URL_API_Server` volgt direct de actuele URL in RD-03, omdat de placeholders bedoeld zijn om later te worden vervangen. | DR-032, Q-11 |
| A-15 | Versieschema `hoofd.sub`: concepten verhogen de subversie, definitief verhoogt de hoofdversie (0.1, 0.2, 1.0, 1.1, 2.0). Alleen bewust publiceren maakt een versie. | §10.3 |
| A-16 | Drie bevindingniveaus (Fout/Onvolledig/Waarschuwing) en de lijst van verplichte velden uit FR-063. | FR-060, FR-063 |
| A-17 | Onbekende geauthenticeerde gebruikers krijgen automatisch de rol Lezer. Een dev-modus zonder echte authenticatie bestaat alleen voor ontwikkeling. | FR-131, FR-132 |
| A-18 | Rollen worden in de applicatie beheerd, niet via AD-groepen (geen LDAP-koppeling nodig). | ADR-005 |
| A-19 | Alleen een Beheerder mag een product verwijderen. Invoerders mogen test-ISK's aanmaken en vullen zoals elk ander product, maar niet verwijderen; dat voorkomt dat een echt product per ongeluk verdwijnt. | FR-100, US-07.02 |
| A-20 | Vervallen in versie 1.2 (dummyproducten bestaan niet meer). | — |
| A-21 | Auditregels van een verwijderd product blijven bestaan (met `product_code` als tekst); het verwijderen zelf wordt als één auditregel vastgelegd. | FR-104, FR-105 |
| A-22 | De PDF van een gepubliceerde versie wordt als BLOB in de database opgeslagen (één back-upbestand, byte-gelijk opnieuw op te vragen). | ADR-008 |
| A-23 | Er is een niet-opgeslagen voorbeeld-PDF van de werkversie met watermerk "CONCEPT – NIET GEPUBLICEERD". | FR-077 |
| A-24 | PDF-formaat A4 liggend, vanwege brede tabellen (VM's, databases). | §10.2 |
| A-25 | Elk product kan worden verwijderd (FR-100); er is geen archiefstatus zoals "uit dienst". Een verwijderd product is alleen via een back-up terug te halen (NFR-031). | FR-010, Q-08 |
| A-26 | Volume en belasting: ≤ 500 producten, ≤ 60 VM's per product, ≤ 25 gelijktijdige gebruikers, gebruik vooral tijdens kantooruren. | NFR-001–005, NFR-020 |
| A-27 | Ondersteunde browsers: actuele Edge en Chrome. | NFR-042 |
| A-28 | De server heeft tijdens gebruik geen internettoegang nodig; HTMX wordt lokaal meegeleverd. | NFR-043 |
| A-29 | Gelijktijdige wijzigingen worden afgehandeld met optimistic locking per product. | NFR-021 |
| A-30 | Placeholders worden herkend aan het kenmerk `is_placeholder` in RD-03 (niet aan de tekst van de URL). | VR-014 |
| A-31 | Vaste keuzes waarop logica steunt (omgevingen, Database_rol, Type, enz.) zijn systeemwaarden: label wijzigbaar, code vast, niet deactiveerbaar. RD-10 t/m RD-12 zijn aanvullingen van dit PRD. | FR-091, §8.1 |
| A-32 | De testscenario's (§15.5) gebruiken codes met prefix `tst` en servervolgnummers vanaf 91. Dit is een advies voor handmatige test-ISK's, geen regel die de applicatie afdwingt. | §15.5 |
| A-33 | Dagelijkse back-up om 02:00, bewaartermijn 30 dagen; RPO ≤ 24 uur, RTO ≤ 1 uur. | NFR-030, NFR-031 |
| A-34 | De applicatie is alleen Nederlandstalig. | NFR-041 |
| A-35 | De kavel van een product mag worden gewijzigd, met impactoverzicht. | FR-008, FR-009 |
| A-36 | Product_code mag worden gewijzigd, met impactoverzicht; alle niet-overschreven namen worden herberekend. | FR-008 |
| A-37 | Uitwerking van het antwoord op Q-13 ("alles overschrijfbaar"): afgeleide objecten krijgen een interne afleidingssleutel (AR-9); regelschendingen door handmatige invoer geven een waarschuwing; alleen invoer die technisch niet op te slaan is, blijft een fout (AR-10, besluit 1.5). | AR-9, AR-10, DR-016, 028, 030, 031 |
| A-38 | Een beheerder kan de regelset van één bestaand product expliciet bijwerken naar nieuwere conventieversies (uitzondering, met voorbeeld en audit). Zonder die handeling blijft de regelset ongewijzigd. | FR-094 |
| A-39 | Een InnoDB Cluster heeft geen naamveld in v2; de UI/PDF toont een weergavenaam "InnoDB Cluster {PRODUCT_CODE} {omgeving}" die niet wordt opgeslagen. | §6.3.9, Q-06 |
| A-40 | Authenticatiemiddel "Geen" hoort niet samen met andere middelen gekozen te worden; gebeurt dat toch, dan volgt een waarschuwing. | VR-022 |
| A-41 | DEVO-machines (`MS-DEVO-001`, `MS-DEVO-U01`) horen niet in een ISK; handmatig toevoegen kan en geeft een waarschuwing (VR-020, besluit 1.5). Het DEVO-patroon is een beheerbaar naampatroon in de NC-01-validatieregel (FR-086). | VR-020, FR-086, Q-14 |
| A-42 | Tijden worden in UTC opgeslagen en in Europe/Amsterdam getoond. | NFR-041 |

### 18.2 Open vragen

| ID | Vraag | Huidige keuze in dit PRD | Bron van de vraag |
|-|-|-|-|
| Q-01 | ~~Tegenstrijdigheid OTA-servers (B-3 vs. v2 §3.3).~~ **Beantwoord 2026-12-21: volg `ISK_data_v2.md`.** | Een VM hoort bij precies één omgeving; `OTA` en `B` geven een waarschuwing (FR-043, VR-020, besluit 1.5). | B-3 vs. v2 §3.3 |
| Q-02 | ~~OS bij een VM: controle (B-3) of afleiding (v2 §3.3)?~~ **Beantwoord 2026-12-21: volg `ISK_data_v2.md`.** | OS wordt afgeleid uit PLATFORM (DR-008); VR-006 alleen na overschrijven. | B-3 vs. v2 §3.3 |
| Q-03 | ~~Moet een product een File Share in een deel van de omgevingen van die share kunnen gebruiken (koppeling per omgeving)?~~ **Beantwoord 2026-12-21: koppeling per share.** | Koppeling per share (A-07). | v2 §3.4 |
| Q-04 | ~~Wat is `Kubernetes_manifests` precies: een repo-URL, een type (Plain YAML/Kustomize/Helm) of beide? Per omgeving of per product?~~ **Beantwoord 2026-12-21: een URL per omgeving naar de versioned source code repository (en het pad) waar de Kubernetes-YAML-bestanden, Helm-charts of Kustomize-bestanden staan.** | Eén URL-veld per Kubernetes-record; geen apart typeveld (A-09, §6.3.10). | v2 §3.9 |
| Q-05 | ~~Krijgt een product dat (deels) op Kubernetes draait loadbalancer-VIP's in A/P? v2 koppelt een VIP aan FE/BE-VM's.~~ **Beantwoord 2026-12-21: nee; het Kubernetes-cluster heeft een Ingress- of Gateway-resource.** | Loadbalancers alleen op basis van VM's (DR-015); Ingress/Gateway wordt niet in de ISK vastgelegd. | v2 §3.5, §3.9 |
| Q-06 | ~~Is er een naamconventie voor MySQL InnoDB Clusters?~~ **Beantwoord 2026-12-21: nee.** | Geen naamveld; alleen een weergavenaam (A-39). | v2 §3.8 |
| Q-07 | ~~Gedeelde VM's tussen producten met verschillende kavel of tenant: kan dat voorkomen, en welke Tenant/AD_domain geldt dan?~~ **Beantwoord 2026-12-21: een VM kan gedeeld worden door producten die bij verschillende kavels horen, maar een VM zit altijd in één tenant.** | Aangescherpt in besluit 1.12: geen eigenaar; producten op dezelfde VM staan in dezelfde tenant, anders waarschuwing VR-019. Verschillende kavels mag (A-06, DR-004, FR-123). | P (veel-op-veel) |
| Q-08 | ~~Moeten echte producten kunnen worden verwijderd of gearchiveerd (bijv. status "uit dienst")?~~ **Beantwoord 2026-12-21: dummyproducten vervallen; een test-ISK is een gewoon product dat met al zijn eigen gegevens handmatig verwijderd kan worden, behalve gegevens die een ander product nog gebruikt.** | Elk product is te verwijderen door een Beheerder (FR-100 t/m FR-105, A-19, A-25); geen archiveren. | Besluit 1.2 |
| Q-09 | ~~Is IIS met Windows Authentication op de doelserver beschikbaar?~~ **Beantwoord 2026-12-21: voor de ISK niet relevant.** | IIS met Windows Authentication blijft het ontwerp (ADR-005) en is een installatierandvoorwaarde (§14.7); rollen worden in de applicatie beheerd (A-18). | P |
| Q-10 | ~~Moet de applicatie het veld `Beheer` (Managed/Unmanaged) van een nieuwe VM vooraf invullen, of kiest de invoerder altijd zelf?~~ **Beantwoord 2026-12-21: niet vooraf invullen; de invoerder kiest zelf.** (Beheerservers komen in een ISK niet voor; omgevingsletter `B` geeft een waarschuwing, VR-020, besluit 1.5.) | Geen standaardwaarde; de invoerder kiest; verplicht voor definitief (FR-063). | v2 §3.3, RD-02 |
| Q-11 | ~~Mag een wijziging van de API-URL in RD-03 doorwerken in bestaande ISK's (werkversies), of moet ook dit pas bij "Herberekenen"?~~ **Beantwoord 2026-12-21: direct doorwerken; gepubliceerde versies blijven ongewijzigd.** | Zoals A-14 en DR-032. | B-7 vs. P (referentiedata) |
| Q-12 | ~~Moet er een veld bij of af in de lijst velden die gevuld moeten zijn voor een definitieve versie (FR-063)?~~ **Beantwoord 2026-12-21: nee, de lijst blijft zoals hij is.** | Zoals FR-063 (A-16). | P |
| Q-13 | ~~Mogen structurele sleutelvelden (bijv. Omgeving van een AG) niet-overschrijfbaar zijn?~~ **Beantwoord 2026-12-21: alles moet handmatig overschrijfbaar zijn.** | Alles overschrijfbaar; identiteit via afleidingssleutel (AR-9); regelschendingen door overschrijven geven een waarschuwing (AR-10, A-37). Later vastgelegde uitzonderingen: wat een VM (besluit 1.13) of database (besluit 1.26) bepaalt, ligt na het opslaan vast; wat een loadbalancer bepaalt, ligt altijd vast (besluit 1.32). | P |
| Q-14 | ~~Horen DEVO-machines (alias `DEV`) in een productISK? Zo ja: met welke Tier?~~ **Beantwoord 2026-12-21: DEVO-machines horen niet in een ISK.** | DEVO-namen geven een waarschuwing (VR-020, NC-01, A-41, besluit 1.5). | B-3 |
| Q-15 | ~~De template kent kavel-letter `Q` (Kubernetes) en platforms `NS`/`PD`; NC-09 (`NS-ADA-P`) volgt de servernaamconventie niet. Moeten namespaces of pods ooit als VM/server-achtig object met NC-01-naam worden vastgelegd?~~ **Beantwoord 2026-12-21: nee; Namespace volgt alleen NC-09.** | Namespace volgt alleen NC-09 (DR-033). | B-3, NC-09 |

---

## 19. Traceerbaarheidsmatrix

Elke kolom uit `ISK_data_v2.md` §3 → entiteit/veld in dit PRD → requirement(s) → afleidingsregel(s) / validatie.

| v2-tabel | v2-kolom | Entiteit.veld (§6) | Requirement(s) | DR / VR |
|-|-|-|-|-|
| Product (§3.2) | Productnaam | product.productnaam | FR-001, FR-063 | VR-016 |
| Product | Product_code | product.product_code | FR-001, FR-003, FR-008 | DR-001, VR-001 |
| Product | Kavel | product.kavel_id | FR-001, FR-004, FR-009 | VR-002 |
| Product | Tenant_AP | product.tenant_ap_id | FR-001, FR-005 | DR-002, VR-003 |
| Product | Tenant_OT | product.tenant_ot_id | FR-001, FR-006 | DR-003 |
| Product | Kubernetes_cluster_OTA | product.kubernetes_cluster_ota_id | FR-001, FR-007 | DR-031 |
| Product | Kubernetes_cluster_P | product.kubernetes_cluster_p_id | FR-001, FR-007 | DR-031 |
| VM (§3.3) | Server_naam | vm.server_naam | FR-040, FR-041 | DR-005, VR-004, VR-007, VR-020 |
| VM | Tier | vm.tier_id | FR-040 | DR-006, VR-005 |
| VM | Omgeving | vm.omgeving | FR-040, FR-043 | DR-007, VR-004, VR-020 |
| VM | Tenant | vm.tenant_id | FR-040 | DR-004 |
| VM | Beheer | vm.beheer_id | FR-040, FR-063 | VR-016 |
| VM | VLAN | vm.vlan | FR-040 | — |
| VM | IP | vm.ip | FR-045, FR-145 | — (on hold) |
| VM | OS | vm.os_id | FR-040 | DR-008, VR-006 |
| VM | OS_versie | vm.os_versie_id | FR-040, FR-056 | VR-016, VR-025 |
| VM | AD_domain | vm.ad_domain | FR-040 | DR-009 |
| VM | Tier_block_storage | vm.tier_block_storage_id | FR-040 | DR-010 |
| VM | DFW_tag | vm.dfw_tag | FR-044 | — (toekomstig) |
| NAS (§3.4) | File_Share | file_share.file_share | FR-046 | — |
| NAS | Omgeving | file_share_omgeving.omgeving | FR-046 | — |
| Loadbalancer (§3.5) | LB_VIP_naam | loadbalancer.lb_vip_naam | FR-047 | DR-015 |
| Loadbalancer | LB_VIP | loadbalancer.lb_vip | FR-047, FR-145 | — |
| Loadbalancer | Type_LB | loadbalancer.type_lb_id | FR-047 | DR-017 |
| Loadbalancer | Tier | loadbalancer.tier_id | FR-047 | DR-016 |
| Loadbalancer | Omgeving | loadbalancer.omgeving | FR-047 | DR-016 |
| Loadbalancer | Beheer | loadbalancer.beheer_id | FR-047 | DR-018 |
| Loadbalancer | Server_pool | loadbalancer_server | FR-047, FR-024 | DR-019, VR-017 |
| Loadbalancer | Server_poort | loadbalancer.server_poort_id | FR-047 | DR-018 |
| Database (§3.6) | Database_suffix | database.database_suffix | FR-048 | VR-009 |
| Database | Database_naam | database.database_naam | FR-048 | DR-020, VR-010, VR-023 |
| Database | Database_rol | database.database_rol_id | FR-048, FR-049 | — |
| Database | Omgeving | database.omgeving | FR-048 | DR-021, VR-021 |
| Database | Beheer | database.beheer_id | FR-048 | DR-022 |
| Database | RDBMS | database.rdbms_id | FR-048 | — |
| Database | RDBMS_versie | database.rdbms_versie_id | FR-048, FR-056 | VR-016 |
| Database | RDBMS_licentie | database.rdbms_licentie_id | FR-048 | DR-023 |
| Database | Database_server | database.database_server_id | FR-049 | DR-024, VR-011 |
| Database | Cluster | availability_group.database_id / database.innodb_cluster_id | FR-049, FR-050 | DR-025, VR-012 |
| AG (§3.7) | AG_naam | availability_group.ag_naam | FR-050 | DR-026, VR-023 |
| AG | Omgeving | availability_group.omgeving | FR-050 | DR-028, VR-012 |
| AG | Database | availability_group.database_id | FR-050 | DR-028 |
| AG | Cluster_members | ag_cluster_member | FR-050 | DR-029, VR-013 |
| AG | AG_listener_naam | availability_group.ag_listener_naam | FR-050 | DR-027, VR-023 |
| AG | AG_listener_VIP | availability_group.ag_listener_vip | FR-050, FR-145 | — |
| AG | AG_listener_poort | availability_group.ag_listener_poort | FR-050 | DR-028 |
| InnoDB Cluster (§3.8) | Omgeving | innodb_cluster.omgeving | FR-050 | DR-030, VR-012 |
| InnoDB Cluster | Databases | database.innodb_cluster_id | FR-050 | DR-030 |
| InnoDB Cluster | Cluster_members | innodb_cluster_member | FR-050 | DR-029, VR-013 |
| Kubernetes (§3.9) | Kubernetes_cluster | kubernetes_deployment.kubernetes_cluster_id | FR-051 | DR-031 |
| Kubernetes | URL_API_Server | kubernetes_deployment.url_api_server | FR-051, FR-065 | DR-032, VR-014 |
| Kubernetes | Omgeving | kubernetes_deployment.omgeving | FR-051 | DR-031 |
| Kubernetes | Namespace | kubernetes_deployment.namespace | FR-051 | DR-033, VR-023 |
| Kubernetes | Kubernetes_manifests | kubernetes_deployment.kubernetes_manifests | FR-051 | — (A-09) |
| Portaal/API (§3.10) | Naam | portaal_api.naam | FR-052, FR-063 | VR-016 |
| Portaal/API | Context | portaal_api.context_id | FR-052, FR-054 | VR-008 |
| Portaal/API | Type | portaal_api.type_id | FR-052, FR-053, FR-054 | VR-008 |
| Portaal/API | Endpoint_FE (per omgeving) | portaal_api_omgeving.endpoint_fe | FR-052, FR-053, FR-057 | DR-011, VR-024 |
| Portaal/API | Endpoint_BE (per omgeving) | portaal_api_omgeving.endpoint_be | FR-052, FR-057 | DR-012 |
| Portaal/API | Endpoint_extern_koppelvlak | portaal_api_omgeving.endpoint_extern_koppelvlak / portaal_api.endpoint_extern_koppelvlak | FR-054 | DR-013, DR-014 |
| Portaal/API | Poort_extern_koppelvlak | portaal_api.poort_extern_koppelvlak | FR-052, FR-145 | — |
| Portaal/API | JWT_authenticatie | portaal_api.jwt_authenticatie_id | FR-055 | — |
| Portaal/API | Authenticatiemiddel | portaal_api_authenticatiemiddel | FR-055 | VR-022 |

Referentiedata en conventies:

| v2-ID | PRD-onderdeel | Requirement(s) |
|-|-|-|
| RD-01 | `kavel` + KT-01 + KT-02 | FR-004, FR-080, FR-088 |
| RD-02 | `tenant`, `kavel_tenant` | FR-005, FR-080 |
| RD-03 | `kubernetes_cluster` | FR-007, FR-090, DR-032 |
| RD-04 | KT-02 + KT-03 | DR-009, FR-085 |
| RD-05 | `context` + KT-04 + NC-08-varianten | FR-054, FR-087 |
| RD-06 | `serverrol` | DR-006, FR-080 |
| RD-07 | `os`, `os_versie` | FR-056, FR-088 |
| RD-08 | `rdbms`, `rdbms_versie`, `rdbms_licentie` | DR-023, FR-056 |
| RD-09 | `authenticatiemiddel` | FR-055 |
| NC-01 | conventie + validatieregel | DR-005, VR-004, VR-020, FR-086 |
| NC-02 | conventie | DR-011 |
| NC-03 | conventie | DR-012 |
| NC-04 | conventie | DR-015, DR-016 |
| NC-05 | conventie | DR-020, DR-021 |
| NC-06 | conventie | DR-026 |
| NC-07 | conventie | DR-027 |
| NC-08 | conventie | DR-013, DR-014 |
| NC-09 | conventie | DR-033 |
