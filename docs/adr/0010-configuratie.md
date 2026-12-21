# ADR-010: Configuratie: TOML-bestand + omgevingsvariabelen

- **Status:** aanvaard
- **Datum:** 21-12-2026
- **Bron:** PRD §12.1

## Context
Instellingen (paden, poort, authenticatie, logging, back-up) verschillen per omgeving. Geheimen mogen niet in code of git staan (NFR-013).

## Besluit
- Instellingen staan in een TOML-bestand, gelezen met `tomllib` (standaardbibliotheek); geen extra dependency.
- Het pad staat in `ISK_CONFIG`; zonder die variabele wordt `config.toml` in de werkmap gebruikt; als dat ook ontbreekt gelden ontwikkelstandaarden (`app.env = "development"`, `auth.mode = "dev"`, data onder `instance/`). Wijst `ISK_CONFIG` naar een niet-bestaand bestand, dan is dat een fout.
- Geheimen komen uit omgevingsvariabelen: `ISK_SECRET_KEY`. In productie weigert de applicatie te starten zonder geheim van ≥ 32 tekens, of met `auth.mode = "dev"`.
- Onbekende secties en sleutels zijn een fout, zodat tikfouten niet stil worden genegeerd.
- `config.example.toml` staat in git; `config.toml` niet.

## Gevolgen
- `isk.config.load_config()` levert een onveranderlijke, gevalideerde `Config`; `isk config` toont de werkende instellingen zonder het geheim.

## Alternatieven
- **Alleen omgevingsvariabelen:** onoverzichtelijk bij veel instellingen.
- **pydantic-settings / python-dotenv:** extra runtime-dependency zonder noodzaak.
