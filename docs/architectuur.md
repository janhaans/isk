# Architectuur

Dit document beschrijft de architectuur zoals gebouwd. De ontwerpkeuzes staan in PRD §12 en in de ADR's in [`adr/`](adr/).

## Lagen

```mermaid
flowchart TB
    Browser[Browser Edge/Chrome] -->|HTTPS + Windows Auth| IIS[IIS: TLS, Windows Auth, URL Rewrite/ARR]
    IIS -->|HTTP 127.0.0.1 + X-ISK-Remote-User| Waitress[Waitress WSGI]
    Waitress --> Web[isk.web]
    Web --> Services[isk.services]
    Services --> Domain[isk.domain]
    Services --> Persistence[isk.persistence]
    Services --> PDF[isk.pdf]
    Services --> Integrations[isk.integrations]
    Persistence --> Domain
    PDF --> Domain
    Integrations --> Domain
    Persistence --> DB[(SQLite-bestand)]
```

| Pakket | Verantwoordelijkheid | Mag gebruiken |
|-|-|-|
| `isk.web` | Flask-app, routes, formulieren, templates; parsen, service aanroepen, renderen | `isk.services`; uit `isk.domain` alleen codes en weergavefuncties |
| `isk.services` | Use cases, transacties, autorisatie, audit | `isk.domain`, `isk.persistence`, `isk.pdf`, `isk.integrations` |
| `isk.domain` | Afleidingsregels, conventie-engine, validatie, versienummering, snapshot, diff; zuivere functies en onveranderlijke dataclasses | alleen de standaardbibliotheek |
| `isk.persistence` | SQLAlchemy-modellen, repositories, migraties, seed | `isk.domain` |
| `isk.pdf` | PDF-opbouw met ReportLab | `isk.domain` |
| `isk.integrations` | Import- en live-bronnen achter interfaces | `isk.domain` |
| `isk.config` | Configuratie laden en valideren (ADR-010) | standaardbibliotheek |
| `isk.cli` | Opdrachtregel `isk` | `isk.config`, `isk.services`, `isk.web` (app factory) |

**Bewaking.** `tests/unit/test_layering.py` controleert met de AST dat geen module in `isk.domain` iets importeert uit `flask`, `sqlalchemy`, `isk.web`, `isk.persistence`, `isk.pdf` of `isk.services` (NFR-050); relatieve imports worden daarbij volledig uitgeschreven. Dezelfde test controleert dat `isk.web` niets uit `isk.persistence` importeert: de weblaag opent de database via `isk.services.database`.

## Domeinmodule (`isk.domain`)

Zuivere functies en onveranderlijke dataclasses; referentiedata en regelset gaan als parameter mee (PRD §13.2).

| Module | Inhoud |
|-|-|
| `codes.py` | Stabiele codes van systeemwaarden als `StrEnum` (Omgeving, Tier, Database_rol, Type, ...) (NFR-055) |
| `errors.py` | `DomainError`, `ConventionError`, `VersionError` |
| `refdata.py` | Dataclasses voor de niet-naamgevende referentiedata (RD-01 t/m RD-12) en `ReferenceData` |
| `model.py` | Dataclasses van het aggregaat zoals de regels ze gebruiken (`Vm`, `Database`, specificaties van afgeleide objecten) en de afleidingssleutels (AR-9) |
| `conventions/template.py` | Sjabloontaal: placeholders, hoofdletters, invullen, sjabloon → regex (§8.3.1) |
| `conventions/convention.py` | `Convention` en `Variant`: variantkeuze (context of Database_rol > omgeving > algemeen), omgevings- en tierwaarden |
| `conventions/server_name.py` | NC-01 met validatieregel: ruim en strikt ontleden, VR-004, VR-020 |
| `conventions/regelset.py` | `Regelset` (NC-01 t/m NC-09, KT-01 t/m KT-04) |
| `conventions/registry.py` | Placeholdercatalogus (§8.3.2), controle (FR-082), inlezen van `definitie_json` |
| `derivation/*.py` | DR-001 t/m DR-033 per onderwerp (tenant, vm, endpoints, loadbalancer, database, cluster, kubernetes) en FR-030 (`objects.py`) |
| `validation/findings.py` | `Bevinding`, niveaus en de blokkade van opslaan/definitief (FR-060, FR-074) |
| `validation/rules.py`, `validation/infrastructure.py` | VR-001 t/m VR-025 |
| `overrides.py` | Veldstatus: afleiden, overschrijven, voorstel vastleggen, terugzetten, VR-015 (AR-1 t/m AR-6) |
| `vm_state.py` | De VM-velden met veldstatus: afleiden uit naam en de producten op de VM, keuzes verwerken, bevindingen, "Wacht op" (DR-004 t/m DR-010, AR-1 t/m AR-6, AR-10) |
| `infra_state.py` | Databases, clusters en loadbalancers van een product met veldstatus: afleiden, aanmaken en laten vervallen, keuzes verwerken (DR-015 t/m DR-030, FR-030, AR-9) |
| `validation/infra_findings.py` | Alle bevindingen van die objecten, per object |
| `versioning.py` | Versienummering (§10.3) |

De orkestratie van AR-1 staat in `services/vm_aggregate.py` (zie hieronder); snapshot (§10.4) in stap 1.8 en diff (§10.5) in stap 3.2.

## Persistentie (`isk.persistence`)

| Module | Inhoud |
|-|-|
| `db.py` | Engine met de SQLite-pragma's (NFR-021), sessiefabriek, `transaction()`, kolomtype `UtcDateTime` |
| `models/` | SQLAlchemy-modellen voor alle tabellen uit §6 en §8, zonder bedrijfslogica (ADR-002) |
| `migrations/` | Alembic-omgeving en migraties; meegeleverd in het package, zodat `isk db upgrade` ook in productie werkt |
| `migrate.py` | Migreren en controleren of het schema actueel is (NFR-033) |
| `repositories/` | Omzetting ORM ↔ domein: `load_reference_data`, regelset per product (FR-084, FR-085), product met ISK (FR-002), gebruikers |
| `seed/` | Beginwaarden uit §8 als JSON plus de idempotente seeder (FR-093) |

Repositories doen alleen `flush`; de transactie hoort bij de aanroeper in `isk.services` (`services/database.py` voor `isk db upgrade` en `isk seed`). Schema, triggers en verschillen met het PRD: [`datamodel.md`](datamodel.md).

## Verzoekafhandeling

Zie PRD §12.3: IIS authenticeert → `isk.web` bepaalt gebruiker en rol, controleert CSRF en formulier → de service opent een transactie, controleert rol en `versie_teller` en laadt het aggregaat → het domein valideert en herberekent in het geheugen → de service schrijft wijzigingen, veldstatussen en audit weg en commit → `isk.web` rendert het (HTMX-)antwoord.

## Weblaag en services (stap 1.3)

| Module | Inhoud |
|-|-|
| `web/app.py` | `create_app(config)`: controleert de migraties (NFR-033), CSRF voor alle POST-routes (NFR-011), beveiligingsheaders (NFR-016), request-ID, roterend log met gebruiker, route en duur (NFR-035), Nederlandse foutpagina's met request-ID (NFR-036) |
| `web/auth.py` | Gebruiker per verzoek (`g.actor`): `header`-modus alleen van `auth.trusted_proxies` (FR-130, NFR-015), `dev`-modus met keuze van een naam (FR-131); decorator `requires_role` (NFR-012) |
| `web/blueprints/products.py` | S-01 overzicht, S-02 aanmaken, S-03 tabblad Algemeen en wijzigen met impactoverzicht, S-12 verwijderen |
| `web/templates/`, `web/static/css/` | Jinja2 (autoescape, NFR-014) en eigen CSS; geen externe bronnen (NFR-043) |
| `services/context.py`, `services/errors.py` | `Actor` met cumulatieve rollen (§2.2), `require_role` (FR-133); fouten voor de weblaag |
| `services/audit.py` | `AuditWriter`: één `correlatie_id` per gebruikershandeling, ook voor de afgeleide wijzigingen (FR-134, FR-136) |
| `services/users.py` | Onbekende gebruiker wordt Lezer (A-17), gedeactiveerd → geen toegang, `isk create-user` (FR-132) |
| `services/products.py`, `services/product_state.py` | Product aanmaken en wijzigen: DR-001 t/m DR-003, VR-001 t/m VR-003, FR-007, impactoverzicht (FR-008), FR-009, optimistic locking (NFR-021), veldstatus van Tenant_AP en Tenant_OT |
| `services/product_deletion.py` | Overzicht en verwijderen in één transactie met één auditregel (FR-100, FR-101, FR-105) |
| `services/database.py` | Database openen met migratiecontrole, migreren en seeden |

Rollen worden twee keer gecontroleerd: de route weigert met HTTP 403 (`requires_role`) en de service met `NotAuthorizedError` (FR-133). Templates tonen knoppen alleen bij de juiste rol. Tijden worden in Europe/Amsterdam getoond met `isk.domain.tijd` ([ADR-011](adr/0011-tijdzone-zonder-tzdata.md)).

**Tenant_AP en veldstatus.** Tenant_AP is een keuze met voorselectie (DR-002). `resolve_tenant_ap` in het domein bepaalt de status: een keuze gelijk aan de voorselectie blijft `automatisch`, een andere keuze is `overschreven`, leegmaken zet terug naar de voorselectie. Een ongewijzigde keuze blijft na een kavelwissel staan (FR-009). In de audit trail en het impactoverzicht geldt een door de gebruiker gekozen Tenant_AP niet als automatische wijziging.

## VM's en File Shares (stap 1.4)

| Module | Inhoud |
|-|-|
| `services/aggregate.py` | Product openen met controle op `versie_teller`, alle gekoppelde producten "aanraken" bij een wijziging, gelijktijdige wijziging → `ConflictError` (NFR-021) |
| `services/vm_aggregate.py` | `VmContext` (referentiedata en de producten per VM met hun eigen regelset), VM wegschrijven met veldstatus en audit, `recompute_vms` (AR-1, AR-2) |
| `services/vms.py` | Tabblad en formulier, toevoegen, wijzigen en terugzetten (FR-020 t/m FR-028, FR-040 t/m FR-045) |
| `services/file_shares.py` | File Shares (FR-046) |
| `services/sharing.py`, `repositories/sharing.py` | Koppelen, ontkoppelen en verwijderen, één implementatie voor VM en File Share; ook gebruikt door "Product verwijderen" (FR-042, FR-102, FR-103) |
| `web/blueprints/vms.py`, `file_shares.py` | De tabbladen van S-03 |

**Producten op een VM.** Een VM heeft geen eigenaar (A-06, PRD 1.12). `VmProducten` bevat alle producten die op een VM draaien; Tenant en AD_domain volgen daaruit. Na het opslaan liggen Server_naam, OS, rol, Tier en Omgeving vast (`VM_VAST`, `fixed_fields`, `keep_fixed`; FR-040, PRD 1.13); de service negeert invoer voor die velden. Na een wijziging van kavel of tenant, en na koppelen of ontkoppelen, worden alleen Tenant en AD_domain van de betrokken VM's herberekend. Verschillen de producten van tenant, dan houdt de VM haar waarde; wijkt een product af van de VM, dan volgt VR-019. Gewijzigde referentiedata werkt niet vanzelf door (A-13).

**Rol, Tier en verplichte velden.** De gebruiker kiest de Tier; `derive_alias_from_tier` levert de rol voor de samengestelde naam (DR-006). Na het typen van een Server_naam (de HTMX-header `HX-Trigger-Name`) volgt de Tier uit die naam (`_with_tier`). `refuse_missing` en `refuse_tier` weigeren het opslaan (VR-016, VR-005); dezelfde controle levert `ontbreekt` voor het formulier. Na een geweigerde opslag stuurt het formulier `geweigerd=ja` mee, zodat de rode rand blijft staan tot het veld een waarde heeft.

**HTMX.** Een formulier wordt bij een keuze opnieuw opgebouwd door dezelfde route met `actie=verversen`; HTMX vervangt alleen `#formulier` (`hx-select`). Zonder JavaScript doet een knop hetzelfde. Er zijn dus geen aparte fragmentroutes. HTMX staat als `static/vendor/htmx-2.0.11.min.js` in de repository; inline stijl en `eval` staan uit vanwege de Content-Security-Policy.

## Databases, clusters en loadbalancers (stap 1.5)

| Module | Inhoud |
|-|-|
| `repositories/infrastructure.py` | Alle objecten van een of meer producten laden en wegschrijven, inclusief veldstatus en koppeltabellen |
| `services/infra_aggregate.py` | `load_product_infra`, `save_infrastructure` (verschil wegschrijven met audit), `recompute_infrastructure` en `release_vm`; aangeroepen vanuit VM's, delen, product wijzigen en product verwijderen |
| `services/databases.py` | Databases toevoegen (altijd in vier omgevingen, met de servers per omgeving), wijzigen en verwijderen (FR-048 t/m FR-050) |
| `services/derived_objects.py` | De tabbladen, en loadbalancers en clusters wijzigen, terugzetten en opruimen; terugzetten geldt ook voor databases |
| `services/tables.py` | Verdeelt de rijen van VM's en Loadbalancers over een tabel per Tier (S-03) |
| `services/infra_forms.py` | `FormVeld`: één opbouw en één sjabloon (`_velden.html`) voor alle formulieren; controle van invoer (AR-10) |
| `web/blueprints/databases.py`, `derived_objects.py` | De tabbladen Databases & clusters en Loadbalancers |

**Eén stand per product.** `InfraState` bevat alle objecten van een product. Elke wijziging, waar ook in de applicatie, volgt hetzelfde pad: laden → keuze verwerken → `derive_infrastructure` → `refuse_unstorable` → `save_infrastructure`, dat alleen de verschillen schrijft. Een VM staat in de stand met haar Server_naam en een cluster met zijn `afleidingssleutel` (AR-9).

**Clusters.** Het veld Cluster van de database bepaalt in welk cluster zij staat. Kiest de gebruiker op het AG-formulier een andere database, dan staat de vorige daarna in geen cluster (Onvolledig). Kiest de gebruiker op het databaseformulier een AG die al een database heeft, dan wordt dat geweigerd. Alleen een vervallen object (`obsolete_keys`) is te verwijderen; anders zou het meteen terugkomen.

**Database_server.** Eén kandidaat wordt vastgelegd met status `voorstel_overgenomen` en wijzigt niet meer vanzelf (FR-023). Een VM waar een database op staat, is niet los te laten (`_blockades` in `services/sharing.py`, FR-042). Alleen "Product verwijderen" kan zo'n VM weghalen; het veld wordt dan leeg bij het andere product.

**Wat vastligt.** `DatabaseState.vast` noemt de velden die na het opslaan niet meer wijzigen (FR-048). De service neemt ze altijd uit de opgeslagen database, nooit uit het formulier. `reeks` houdt dezelfde database in O, T, A en P bij elkaar voor het verwijderen.

## Configuratie

`isk.config.load_config()` leest `ISK_CONFIG` (of `config.toml` in de werkmap, of ontwikkelstandaarden) en `ISK_SECRET_KEY`, en levert een onveranderlijke `Config`. Details: [ADR-010](adr/0010-configuratie.md) en [`beheer.md`](beheer.md).

## Uitbreidingspunten

`isk.integrations` krijgt in stap 4.1 de ports `ProductImportSource` en `LiveDataProvider` (PRD §16).
