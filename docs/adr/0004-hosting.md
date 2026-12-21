# ADR-004: Hosting: Waitress + NSSM + IIS als reverse proxy

- **Status:** aanvaard
- **Datum:** 21-12-2026
- **Bron:** PRD §12.1

## Context
De applicatie draait op Windows Server 2022, moet na een reboot of crash automatisch herstarten (NFR-020) en is alleen via HTTPS bereikbaar (NFR-010).

## Besluit
- **Waitress** als WSGI-server, alleen luisterend op `127.0.0.1`, één proces met 8 threads (NFR-022).
- **NSSM** draait `uv run` als Windows-service, met automatische herstart en logrotatie.
- **IIS met URL Rewrite + ARR** als reverse proxy: TLS-terminatie en Windows Authentication.

## Gevolgen
- Host, poort en threads staan in `config.toml` (`[server]`).
- Installatie volgens PRD §14; scripts in `deploy/` (stap 4.3).

## Alternatieven
- **Gunicorn:** werkt niet op Windows.
- **ASGI-server (uvicorn):** niet nodig; Flask is WSGI.
