# ADR-005: Authenticatie: Windows Authentication in IIS, rollen in de applicatie

- **Status:** aanvaard
- **Datum:** 21-12-2026
- **Bron:** PRD §12.1

## Context
Gebruikers werken in het domein; een aparte login is ongewenst. Rollen (Lezer, Invoerder, Beheerder) zijn applicatiespecifiek.

## Besluit
IIS authenticeert de gebruiker met Windows Authentication. Een URL Rewrite-regel zet `LOGON_USER` in de header `X-ISK-Remote-User` (een door de client meegestuurde header met die naam wordt eerst verwijderd). De applicatie accepteert die header alleen van de geconfigureerde proxyadressen (NFR-015, `auth.trusted_proxies`). Rollen worden in de applicatie beheerd (A-18). Voor ontwikkeling is er een dev-modus (`auth.mode = "dev"`), die in productie wordt geweigerd.

## Gevolgen
- Geen LDAP-koppeling nodig.
- IIS met Windows Authentication is een installatierandvoorwaarde (§14.7, Q-09).
- `isk.config` weigert `auth.mode = "dev"` als `app.env = "production"`.

## Alternatieven
- **LDAP/AD-koppeling in de applicatie:** extra dependency en configuratie, zonder meerwaarde naast IIS.
- **Eigen gebruikersnamen en wachtwoorden:** dubbel beheer en wachtwoordopslag; ongewenst.
