# ADR-002: ORM en migraties: SQLAlchemy 2 + Alembic

- **Status:** aanvaard
- **Datum:** 21-12-2026
- **Bron:** PRD §12.1

## Context
De gegevens staan in SQLite (ADR-009). Het schema groeit per roadmapstap en moet gecontroleerd te migreren zijn, ook in productie (`isk db upgrade`, NFR-033).

## Besluit
SQLAlchemy 2 als ORM en Alembic voor migraties, met `render_as_batch` voor schemawijzigingen in SQLite. Migraties krijgen een beschrijvende naam (`0003_voeg_veldstatus_toe.py`).

## Gevolgen
- SQLAlchemy-modellen bevatten geen bedrijfslogica; repositories zetten ORM-objecten om naar domeinobjecten en terug.
- Een overstap naar PostgreSQL blijft beperkt ingrijpend (ADR-009).

## Alternatieven
- **Peewee:** kleiner ecosysteem.
- **SQLModel:** minder volwassen migratie-ondersteuning.
