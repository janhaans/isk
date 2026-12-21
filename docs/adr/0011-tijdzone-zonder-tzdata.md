# ADR-011: Tijdzone Europe/Amsterdam zonder `tzdata`

- **Status:** aanvaard
- **Datum:** 21-12-2026
- **Bron:** NFR-041, A-42; stap 1.3

## Context
Tijden worden in UTC opgeslagen en in Europe/Amsterdam getoond (A-42). Python gebruikt daarvoor `zoneinfo`, maar Windows (de doelomgeving, §14) levert geen IANA-tijdzonedatabase mee: `ZoneInfo("Europe/Amsterdam")` faalt. Het pakket `tzdata` lost dat op, maar is een extra runtime-dependency buiten PRD §12.5.

## Besluit
`isk.domain.tijd` rekent zelf om met de vaste EU-regel voor zomertijd (sinds 1996): CEST (UTC+2) van de laatste zondag van maart 01:00 UTC tot de laatste zondag van oktober 01:00 UTC, daarbuiten CET (UTC+1). Weergave als `dd-mm-jjjj uu:mm`.

## Gevolgen
- Geen nieuwe dependency; zuivere, geteste functie (`tests/unit/domain/test_tijd.py`, inclusief de omschakelmomenten).
- Verandert de EU de zomertijdregel, dan moet deze functie worden aangepast.
- Alleen Europe/Amsterdam wordt ondersteund; meer is niet nodig (A-34).

## Alternatieven
- **`tzdata` als dependency:** correct voor alle zones en toekomstige regelwijzigingen, maar een extra runtime-dependency voor één tijdzone.
- **Tijden in UTC tonen:** in strijd met NFR-041.
