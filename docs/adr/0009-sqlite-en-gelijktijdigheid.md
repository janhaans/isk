# ADR-009: SQLite en gelijktijdig gebruik

- **Status:** aanvaard
- **Datum:** 21-12-2026
- **Bron:** PRD §12.1

## Context
Verwacht gebruik: ≤ 25 gelijktijdige gebruikers, vooral lezen, korte schrijftransacties (A-26). Eenvoudige installatie en beheer wegen zwaar.

## Besluit
SQLite op een lokale schijf, met WAL, `busy_timeout` = 5000 ms en `foreign_keys = ON` (NFR-021). Eén applicatieproces, korte transacties (NFR-022) en optimistic locking per product via `versie_teller`.

## Gevolgen
- Online back-up via de SQLite-backup-API (`isk backup`); bestanden kopiëren tijdens gebruik is niet toegestaan (WAL).
- Nooit op een netwerkshare (onbetrouwbare locking).
- Bij > 50 gelijktijdige schrijvers of meerdere servers: overstap naar PostgreSQL; SQLAlchemy maakt dat beperkt ingrijpend.

## Alternatieven
- **PostgreSQL of SQL Server vanaf het begin:** extra serverbeheer zonder noodzaak bij deze belasting.
