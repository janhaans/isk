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
| `isk.web` | Flask-app, routes, formulieren, templates; parsen, service aanroepen, renderen | `isk.services` |
| `isk.services` | Use cases, transacties, autorisatie, audit | `isk.domain`, `isk.persistence`, `isk.pdf`, `isk.integrations` |
| `isk.domain` | Afleidingsregels, conventie-engine, validatie, versienummering, snapshot, diff; zuivere functies en onveranderlijke dataclasses | alleen de standaardbibliotheek |
| `isk.persistence` | SQLAlchemy-modellen, repositories, migraties, seed | `isk.domain` |
| `isk.pdf` | PDF-opbouw met ReportLab | `isk.domain` |
| `isk.integrations` | Import- en live-bronnen achter interfaces | `isk.domain` |
| `isk.config` | Configuratie laden en valideren (ADR-010) | standaardbibliotheek |
| `isk.cli` | Opdrachtregel `isk` | `isk.config` (later ook services) |

**Bewaking.** `tests/unit/test_layering.py` controleert met de AST dat geen module in `isk.domain` iets importeert uit `flask`, `sqlalchemy`, `isk.web`, `isk.persistence`, `isk.pdf` of `isk.services` (NFR-050); relatieve imports worden daarbij volledig uitgeschreven.

## Domeinmodule (`isk.domain`)

Zuivere functies en onveranderlijke dataclasses; referentiedata en regelset gaan als parameter mee (PRD §13.2).

| Module | Inhoud |
|-|-|
| `codes.py` | Stabiele codes van systeemwaarden als `StrEnum` (Omgeving, Tier, Database_rol, Type, ...) (NFR-055) |
| `errors.py` | `DomainError`, `ConventionError`, `VersionError` |
| `refdata.py` | Dataclasses voor de niet-naamgevende referentiedata (RD-01 t/m RD-12) en `ReferenceData` |
| `model.py` | Dataclasses van het aggregaat zoals de regels ze gebruiken (`Vm`, `Database`, specificaties van afgeleide objecten) en de afleidingssleutels (AR-9) |
| `conventions/template.py` | Sjabloontaal: placeholders, hoofdletters, invullen, sjabloon → regex (§8.3.1) |
| `conventions/convention.py` | `Convention` en `Variant`: variantkeuze (context > omgeving > algemeen), omgevings- en tierwaarden |
| `conventions/server_name.py` | NC-01 met validatieregel: ruim en strikt ontleden, VR-004, VR-020 |
| `conventions/regelset.py` | `Regelset` (NC-01 t/m NC-09, KT-01 t/m KT-04) |
| `conventions/registry.py` | Placeholdercatalogus (§8.3.2), controle (FR-082), inlezen van `definitie_json` |
| `derivation/*.py` | DR-001 t/m DR-033 per onderwerp (tenant, vm, endpoints, loadbalancer, database, cluster, kubernetes) en FR-030 (`objects.py`) |
| `validation/findings.py` | `Bevinding`, niveaus en de blokkade van opslaan/definitief (FR-060, FR-074) |
| `validation/rules.py`, `validation/infrastructure.py` | VR-001 t/m VR-024 (VR-019 vervallen) |
| `overrides.py` | Veldstatus: afleiden, overschrijven, voorstel overnemen, terugzetten, VR-015 (AR-1 t/m AR-6) |
| `versioning.py` | Versienummering (§10.3) |

De orkestratie `herbereken(product)` (AR-1) volgt met de services in stap 1.4; snapshot (§10.4) in stap 1.8 en diff (§10.5) in stap 3.2.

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

Zie PRD §12.3: IIS authenticeert → `isk.web` bepaalt gebruiker en rol, controleert CSRF en formulier → de service opent een transactie, controleert rol en `versie_teller` en laadt het aggregaat → het domein valideert en herberekent in het geheugen → de service schrijft wijzigingen, veldstatussen en audit weg en commit → `isk.web` rendert het (HTMX-)antwoord. Wordt gebouwd vanaf stap 1.3.

## Configuratie

`isk.config.load_config()` leest `ISK_CONFIG` (of `config.toml` in de werkmap, of ontwikkelstandaarden) en `ISK_SECRET_KEY`, en levert een onveranderlijke `Config`. Details: [ADR-010](adr/0010-configuratie.md) en [`beheer.md`](beheer.md).

## Uitbreidingspunten

`isk.integrations` krijgt in stap 4.1 de ports `ProductImportSource` en `LiveDataProvider` (PRD §16).
