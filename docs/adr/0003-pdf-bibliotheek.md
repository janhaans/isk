# ADR-003: PDF-bibliotheek: ReportLab (Platypus)

- **Status:** aanvaard
- **Datum:** 21-12-2026
- **Bron:** PRD §12.1

## Context
Gepubliceerde ISK-versies worden als PDF vastgelegd: liggend A4, kop- en voettekst, paginanummers "n van m", inhoudsopgave en herhaalde tabelkoppen (§10.2). De applicatie draait als service op Windows Server 2022.

## Besluit
ReportLab (open-source toolkit, Platypus).

## Gevolgen
- Volledige controle over de opmaak; opmaak staat in Python-code in `isk.pdf`, niet in HTML/CSS.
- Deterministische uitvoer; geen native systeemafhankelijkheden (wheels voor Windows).

## Alternatieven
- **xhtml2pdf:** bouwt op ReportLab, maar met beperkte CSS en minder voorspelbare tabellen en paginering.
- **WeasyPrint:** uitstekende CSS, maar vereist GTK/Pango; afgewezen wegens native afhankelijkheden op Windows.
- **Headless browser (Playwright/Chromium):** zware runtime-afhankelijkheid (~150 MB) en sandbox-/serviceaccountproblemen als Windows-service; afgewezen.
