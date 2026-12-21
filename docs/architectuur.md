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

## Verzoekafhandeling

Zie PRD §12.3: IIS authenticeert → `isk.web` bepaalt gebruiker en rol, controleert CSRF en formulier → de service opent een transactie, controleert rol en `versie_teller` en laadt het aggregaat → het domein valideert en herberekent in het geheugen → de service schrijft wijzigingen, veldstatussen en audit weg en commit → `isk.web` rendert het (HTMX-)antwoord. Wordt gebouwd vanaf stap 1.3.

## Configuratie

`isk.config.load_config()` leest `ISK_CONFIG` (of `config.toml` in de werkmap, of ontwikkelstandaarden) en `ISK_SECRET_KEY`, en levert een onveranderlijke `Config`. Details: [ADR-010](adr/0010-configuratie.md) en [`beheer.md`](beheer.md).

## Uitbreidingspunten

`isk.integrations` krijgt in stap 4.1 de ports `ProductImportSource` en `LiveDataProvider` (PRD §16).
