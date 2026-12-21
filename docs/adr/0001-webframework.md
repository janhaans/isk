# ADR-001: Webframework en frontend: Flask 3 + Jinja2 + HTMX

- **Status:** aanvaard
- **Datum:** 21-12-2026
- **Bron:** PRD §12.1

## Context
De ISK is een interne, formulierzware CRUD-applicatie met afhankelijke keuzelijsten en voorstellen. De applicatie moet zonder internettoegang werken (NFR-043) en overdraagbaar zijn aan beheerders zonder frontend-specialisme.

## Besluit
Flask 3 met Jinja2-templates (server-side rendering) en HTMX voor dynamiek. HTMX wordt als één bestand in `src/isk/web/static/vendor/` meegeleverd; geen npm, geen CDN (A-28).

## Gevolgen
- Geen Node.js op de server en geen JavaScript-build.
- Authenticatie, formulieren (Flask-WTF) en beheerschermen stellen we zelf samen.
- De domeinlogica staat los van het framework (NFR-050).

## Alternatieven
- **FastAPI + SPA (React/Vue):** sterke API-typing en rijke UI, maar twee codebases, een Node-build en meer complexiteit.
- **Django:** ingebouwde admin, ORM en auth, maar zwaarder; de admin past slecht bij geversioneerde conventies en afgeleide velden en koppelt het domeinmodel sterk aan Django.
