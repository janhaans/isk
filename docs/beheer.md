# Beheer

Handleiding voor beheerders van de ISK-applicatie. Installatie op Windows Server 2022 staat in PRD §14 en wordt hier in stap 4.3 uitgewerkt.

## Configuratie (ADR-010)

De applicatie zoekt haar configuratie in deze volgorde:

1. het bestand in de omgevingsvariabele `ISK_CONFIG` (bestaat het niet, dan weigert de applicatie te starten);
2. `config.toml` in de werkmap;
3. geen bestand: ontwikkelstandaarden (`app.env = "development"`, `auth.mode = "dev"`, data onder `instance/`). **Niet geschikt voor productie.**

Neem `config.example.toml` als basis. Onbekende secties of sleutels en ongeldige waarden geven een foutmelding met de naam van de instelling.

| Sectie | Sleutel | Standaard | Betekenis |
|-|-|-|-|
| `[app]` | `env` | `development` | `development` of `production` |
| `[server]` | `host` | `127.0.0.1` | Luisteradres van Waitress (alleen lokaal, NFR-010) |
| | `port` | `8080` | Poort (1–65535) |
| | `threads` | `8` | Aantal threads (NFR-022) |
| `[database]` | `path` | `instance/isk.sqlite` | SQLite-bestand op een lokale schijf |
| `[auth]` | `mode` | `dev` | `header` (IIS, verplicht in productie) of `dev` |
| | `header` | `X-ISK-Remote-User` | Header met de gebruikersnaam van IIS |
| | `trusted_proxies` | `["127.0.0.1"]` | Adressen waarvan de header wordt geaccepteerd (NFR-015) |
| `[logging]` | `level` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` of `CRITICAL` |
| | `dir` | `instance/logs` | Map voor het applicatielog |
| `[backup]` | `dir` | `instance/backup` | Map voor back-ups |
| | `retention_days` | `30` | Bewaartermijn in dagen (≥ 1) |

**Geheimen** staan nooit in het configuratiebestand. `ISK_SECRET_KEY` is een omgevingsvariabele (bij de service: via NSSM, PRD §14.6) en moet in productie minstens 32 tekens lang zijn. Genereren:

```powershell
uv run python -c "import secrets; print(secrets.token_urlsafe(48))"
```

**Controleren:** `uv run isk config` laadt en valideert de configuratie en toont de werkende instellingen; het geheim wordt alleen als "gezet" of "niet gezet" getoond.
