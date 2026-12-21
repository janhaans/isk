# Changelog

Alle noemenswaardige wijzigingen in dit project staan in dit bestand. Het formaat volgt [Keep a Changelog](https://keepachangelog.com/nl/1.1.0/); de stappen volgen de roadmap in PRD §17.

## [Unreleased]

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
