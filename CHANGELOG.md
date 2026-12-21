# Changelog

Alle noemenswaardige wijzigingen in dit project staan in dit bestand. Het formaat volgt [Keep a Changelog](https://keepachangelog.com/nl/1.1.0/); de stappen volgen de roadmap in PRD §17.

## [Unreleased]

### Toegevoegd — Stap 0.1: projectskelet

- Projectskelet met src-layout (package `isk`), `.python-version` (3.13) en `pyproject.toml` met de configuratie van Ruff (NFR-051, NFR-056, NFR-061), mypy (strict voor `isk.domain` en `isk.services`, NFR-052) en pytest/coverage (drempel 75% totaal, NFR-053).
- Runtime-dependencies uit PRD §12.5 (`flask`, `flask-wtf`, `sqlalchemy`, `alembic`, `reportlab`, `waitress`, `pydantic`) en dev-dependencies (`pytest`, `pytest-cov`, `ruff`, `mypy`, `pypdf`), vastgelegd in `uv.lock` (NFR-071).
- Lege laagpakketten `domain`, `services`, `persistence`, `pdf`, `integrations` en `web` (§12.4).
- CLI-skelet `isk` met `--help`, `--version` en `isk config` (configuratie controleren en tonen, zonder geheim).
- `isk.config`: configuratie uit TOML (`ISK_CONFIG` of `config.toml`) plus `ISK_SECRET_KEY` uit de omgeving; onbekende sleutels en ongeldige waarden worden geweigerd; in productie verplicht geheim van ≥ 32 tekens en `auth.mode = "header"` (ADR-010, NFR-013, ADR-005).
- `config.example.toml` (PRD §14.4); `config.toml` staat in `.gitignore`.
- Importgrenstest: `isk.domain` importeert niets uit `flask`, `sqlalchemy`, `isk.web`, `isk.persistence`, `isk.pdf` of `isk.services`, met positieve en negatieve tests van de controle zelf (NFR-050).
- Documentatie: `README.md`, `CHANGELOG.md`, ADR-001 t/m ADR-010 (`docs/adr/`), `docs/architectuur.md`, `docs/datamodel.md` (nog geen schema) en `docs/beheer.md` (configuratie) (NFR-060). `CLAUDE.md` bestond al en volgt §13.

### Opmerkingen

- Ruff slaat `docs/` over: Ruff formatteert ook codefragmenten in Markdown, en de fragmenten in het PRD zijn illustratief en moeten ongewijzigd blijven.
- DoD-punt 7 (`uv run isk serve --dev`, test-ISK invoeren) is in deze stap niet van toepassing: de webapplicatie komt in stap 1.3.

### Handmatige teststappen

1. `uv sync` en daarna `uv run isk --help`: toont de opdrachten in het Nederlands.
2. `uv run isk config` zonder `config.toml`: toont de ontwikkelstandaarden en `secret_key = niet gezet`.
3. `config.example.toml` kopiëren naar `config.toml` en `uv run isk config` draaien: foutmelding dat `ISK_SECRET_KEY` ontbreekt. Na `$env:ISK_SECRET_KEY = "<≥ 32 tekens>"` slaagt het en wordt het geheim niet getoond.
