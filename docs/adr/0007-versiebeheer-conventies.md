# ADR-007: Versiebeheer van conventies en regelset per product

- **Status:** aanvaard
- **Datum:** 21-12-2026
- **Bron:** PRD §12.1

## Context
Naamgevingsconventies (NC) en koppeltabellen (KT) veranderen in de tijd, maar bestaande producten mogen daardoor niet veranderen (FR-085).

## Besluit
Elke NC en KT heeft onveranderlijke versies (geen UPDATE of DELETE). Er is per conventie precies één actieve versie: de nieuwste (FR-084). Bij het aanmaken van een product worden de actuele versies vastgelegd als regelset van dat product. Een regelset van één product bijwerken is een bewuste beheeractie (FR-094).

## Gevolgen
- Afleidingen krijgen de regelset als parameter mee (geen globale toestand).
- Versiegeschiedenis van conventies is volledig te raadplegen.

## Alternatieven
- **Eén actuele conventie voor alle producten:** een wijziging zou alle bestaande ISK's stil veranderen; afgewezen.
