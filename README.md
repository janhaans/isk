# ISK — Infrastamkaart-applicatie

Interne webapplicatie die per product precies één Infrastamkaart (ISK) bijhoudt: servers, databases, clusters, loadbalancers, Kubernetes, portalen/API's en tenants. Namen worden afgeleid volgens beheerbare, geversioneerde naamgevingsconventies; elke afgeleide waarde is handmatig te overschrijven; gepubliceerde versies worden onveranderlijk als PDF vastgelegd.

De bouwopdracht staat in [`docs/PRD.md`](docs/PRD.md); het leidende datamodel in [`docs/ISK_data_v2.md`](docs/ISK_data_v2.md). Ontwikkelafspraken staan in [`CLAUDE.md`](CLAUDE.md).

> **Status:** fase 1, stap 1.4 (VM's en File Shares: toevoegen met samengestelde Server_naam, delen, overschrijven en terugzetten). Databases, clusters en loadbalancers volgen in stap 1.5; zie de roadmap in PRD §17 en [`CHANGELOG.md`](CHANGELOG.md).

## Vereisten

- [uv](https://docs.astral.sh/uv/) (beheert Python en alle packages; geen `pip`, geen handmatige venv)
- Python 3.13 — wordt door uv geïnstalleerd op basis van `.python-version`

## Installatie (ontwikkeling)

```powershell
uv python install   # Python-versie uit .python-version
uv sync             # .venv op basis van uv.lock, inclusief dev-tools
```

## Configuratie

Zonder configuratiebestand gelden ontwikkelstandaarden (`app.env = "development"`, `auth.mode = "dev"`, data onder `instance/`). Voor een eigen configuratie: kopieer `config.example.toml` naar `config.toml` (wordt niet gecommit) of wijs een bestand aan met `ISK_CONFIG`. Geheimen staan nooit in het bestand: `ISK_SECRET_KEY` komt uit een omgevingsvariabele en is verplicht in productie.

```powershell
uv run isk --help    # beschikbare opdrachten
uv run isk config    # configuratie controleren en de werkende instellingen tonen
```

## Database

```powershell
uv run isk db upgrade   # SQLite-database aanmaken of naar de nieuwste migratie brengen
uv run isk seed         # beginwaarden uit PRD §8 toevoegen (idempotent)
```

Zonder configuratie komt de database in `instance/isk.sqlite`. Meer in [`docs/beheer.md`](docs/beheer.md).

## Applicatie starten (ontwikkeling)

```powershell
uv run isk db upgrade
uv run isk seed
uv run isk create-user "DOMEIN\ontwikkelaar" --rol beheerder   # rol toekennen
uv run isk serve --dev                                          # http://127.0.0.1:8080/
```

In de ontwikkelmodus (`auth.mode = "dev"`, standaard zonder configuratie) meld je aan door een gebruikersnaam te kiezen; een nieuwe naam krijgt de rol Lezer. Zonder `--dev` start Waitress.

## Controles

| Doel | Commando |
|-|-|
| Tests | `uv run pytest` |
| Tests met dekking | `uv run pytest --cov=isk --cov-report=term-missing` |
| Lint | `uv run ruff check .` |
| Formatteren (controle) | `uv run ruff format --check .` |
| Typecontrole | `uv run mypy` |
| Lockfile controleren | `uv lock --check` |

## Mappenstructuur

```
├── pyproject.toml        # metadata, dependencies, Ruff/mypy/pytest-config, CLI-script `isk`
├── uv.lock               # vastgepinde versies (NFR-071)
├── alembic.ini           # Alembic voor ontwikkelaars (`alembic revision`, `alembic check`)
├── config.example.toml   # voorbeeldconfiguratie zonder geheimen
├── docs/                 # PRD, datamodel v2, architectuur, datamodel, beheer, ADR's
├── src/isk/
│   ├── cli.py            # opdrachtregel `isk`
│   ├── config.py         # laden en valideren van TOML + omgevingsvariabelen (ADR-010)
│   ├── domain/           # zuivere domeinlogica; geen Flask/SQLAlchemy (NFR-050)
│   │   ├── conventions/  # conventie-engine, NC-01, regelset (§8.3)
│   │   ├── derivation/   # afleidingsregels DR-001 t/m DR-033
│   │   └── validation/   # validatieregels VR-001 t/m VR-024, bevindingen
│   ├── services/         # use cases, transacties, autorisatie, audit
│   ├── persistence/      # SQLAlchemy-modellen, repositories, migraties, seed
│   │   ├── models/       # tabellen uit PRD §6 en §8
│   │   ├── migrations/   # Alembic-migraties (meegeleverd voor `isk db upgrade`)
│   │   ├── repositories/ # omzetting ORM ↔ domein
│   │   └── seed/         # beginwaarden (JSON) en seeder
│   ├── pdf/              # PDF-opbouw (ReportLab)
│   ├── integrations/     # import- en live-bronnen
│   └── web/              # Flask-app (app.py), aanmelden en rollen (auth.py), blueprints, templates, css, HTMX (static/vendor)
└── tests/
    ├── fixtures/         # beginwaarden uit PRD §8 als verwachte domeinobjecten
    ├── integration/      # tijdelijke SQLite-database per test: migraties, seed, repositories, services, web, CLI
    └── unit/             # o.a. importgrenstest (NFR-050), configuratie, CLI
        └── domain/       # DR-, NC- en VR-tests met de beginwaarden uit PRD §8 als fixture
```

De lagen en hun afhankelijkheden staan in [`docs/architectuur.md`](docs/architectuur.md).

## Licentie

Apache License 2.0, zie [`LICENSE`](LICENSE).
