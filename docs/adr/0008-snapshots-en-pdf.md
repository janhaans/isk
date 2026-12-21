# ADR-008: Snapshots en PDF in de database

- **Status:** aanvaard
- **Datum:** 21-12-2026
- **Bron:** PRD §12.1

## Context
Gepubliceerde ISK-versies zijn onveranderlijk; een oude PDF wordt nooit opnieuw gegenereerd. Back-up en herstel moeten eenvoudig blijven.

## Besluit
De snapshot van een gepubliceerde versie staat als JSON in `isk_versie`; de PDF als BLOB in `isk_versie_pdf` (A-22). Publiceren is één transactie.

## Gevolgen
- Eén bestand om te back-uppen; back-ups bevatten ook alle PDF's (NFR-030).
- Publicatie is atomair: geen versie zonder PDF of omgekeerd.
- De database groeit met de PDF's mee; bij de verwachte omvang geen probleem.

## Alternatieven
- **PDF's op het bestandssysteem:** tweede back-updoel en risico op inconsistentie tussen database en bestanden.
