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

## Database inrichten en bijwerken

Het databasebestand staat op `database.path` (lokale schijf, nooit een netwerkshare: §12.2). De map wordt zo nodig aangemaakt.

```powershell
uv run isk db upgrade   # schema naar de nieuwste migratie; maakt een nieuwe database aan
uv run isk seed         # beginwaarden uit PRD §8 toevoegen
```

- **`isk db upgrade`** voert de Alembic-migraties uit die met de applicatie zijn meegeleverd. Draai het na elke update van de applicatie, vóór het starten van de service (§14.9). Met een verouderd schema weigert de applicatie te werken (NFR-033): `isk seed` controleert dit nu al, `isk serve` vanaf stap 1.3 bij het starten.
- **`isk seed`** is idempotent: het voegt alleen ontbrekende beginwaarden toe en toont per tabel wat er is toegevoegd. Waarden die een beheerder heeft gewijzigd of gedeactiveerd, blijven zoals ze zijn; van een bestaande conventie wordt geen nieuwe versie gemaakt (FR-093, ADR-007). Na een update met nieuwe beginwaarden opnieuw draaien is veilig.
- De database dwingt een aantal regels zelf af (triggers, zie [`datamodel.md`](datamodel.md)): bij elk product hoort precies één ISK, en versies van conventies en koppeltabellen kunnen niet worden gewijzigd of verwijderd.

**Voor ontwikkelaars:** een nieuwe migratie maken met `uv run alembic revision --autogenerate --rev-id 0008 -m "voeg_x_toe"` (beschrijvende naam, volgnummer als revisie-ID). `alembic` gebruikt dezelfde configuratie als de applicatie (`ISK_CONFIG` of `config.toml`). Controleren of modellen en migraties gelijklopen: `uv run alembic check` (ook als test in `tests/integration/test_migrations.py`).

## Gebruikers en aanmelden (stap 1.3)

- **Rollen** (§2.2): Lezer, Invoerder, Beheerder; een hogere rol heeft alle rechten van de lagere. Alleen een Beheerder mag een product verwijderen (A-19).
- **Eerste beheerder** (FR-132): `uv run isk create-user "DOMEIN\beheerder" --rol beheerder --naam "Naam Beheerder"`. Dezelfde opdracht geeft een bestaande gebruiker een andere rol of naam en maakt een gedeactiveerde gebruiker weer actief. De wijziging komt in de audit trail, op naam van die gebruiker zelf (de CLI heeft geen aangemelde gebruiker). Het beheerscherm voor gebruikers volgt in stap 2.3.
- **Onbekende gebruikers** die via IIS binnenkomen, worden automatisch aangemaakt met de rol Lezer (A-17). Een gedeactiveerde gebruiker krijgt HTTP 403.
- **`auth.mode = "header"`** (productie): de gebruikersnaam komt uit `auth.header` en wordt alleen geaccepteerd van een adres in `auth.trusted_proxies`; anders HTTP 403 (NFR-015).
- **`auth.mode = "dev"`**: aanmelden door een naam te kiezen, zonder wachtwoord; alleen voor ontwikkeling en geweigerd bij `app.env = "production"` (FR-131).

## VM's en File Shares (stap 1.4)

- **Update naar stap 1.4:** draai `uv run isk db upgrade` (migraties `0002` t/m `0004`) vóór het starten.
- **Delen:** een VM of File Share heeft geen eigenaar; alle producten erop zijn gelijkwaardig. Producten op dezelfde VM horen in dezelfde tenant te staan. Zo niet, dan toont de VM een waarschuwing en houdt zij de tenant die zij had (VR-019). Bij een verhuizing volgt de VM zodra alle producten de nieuwe tenant hebben, tenzij de tenant van de VM handmatig is gekozen.
- **Verplicht:** Beheer en OS_versie van een VM en Tenant_AP van een product zijn bij het opslaan verplicht (FR-063). Een VM of product dat eerder zonder die gegevens is opgeslagen, blijft bestaan met een melding "ontbreekt"; bij de eerstvolgende wijziging moeten ze worden ingevuld.
- **Wijzigen:** Server_naam, OS, rol, Tier en omgeving van een opgeslagen VM liggen vast (FR-040); de overige gegevens zijn te wijzigen. Klopt een van die gegevens niet, verwijder de VM dan en voeg hem opnieuw toe; bij een gedeelde VM moeten eerst alle producten hem loslaten.
- **Verwijderen:** een VM of File Share verdwijnt alleen als geen enkel product hem meer gebruikt. Bij "Product verwijderen" toont het overzicht vooraf wat verdwijnt en wat blijft; de namen van wat blijft staan ook in de auditregel.

## Databases, clusters en loadbalancers (stap 1.5)

- **Update naar stap 1.5:** draai `uv run isk db upgrade` (migraties `0005` t/m `0007`) vóór het starten.
- **Naam van een Rapportage-database:** `ADA_REPORTING_PRD`, met suffix `ADA_REPORTING_LOG_PRD`. Een product dat vóór migratie `0006` al een Rapportage-database had, houdt de oude naamgeving.
- **Vanzelf:** AG's, InnoDB Clusters en loadbalancers zijn niet zelf toe te voegen. Ze ontstaan in Acceptatie en Productie door een OLTP-database of een VM met Tier FE of BE, en verdwijnen als die er niet meer is. Bestaande producten krijgen hun loadbalancers bij de eerstvolgende wijziging van een VM of van Product_code, Kavel of Tenant_AP.
- **Blijft staan:** heeft zo'n onderdeel handmatige gegevens (bijv. een VIP), dan blijft het staan met een waarschuwing en een link "Verwijderen".
- **Loadbalancer wijzigen:** alleen LB_VIP, Server_poort en Server_pool. LB_VIP_naam, Type_LB, Tier, Omgeving en Beheer liggen vast en volgen uit Product_code, Tenant_AP en de VM's.
- **Database_server:** is er precies één passende server, dan is die ingevuld. Zijn er meer, dan moet de gebruiker kiezen. Is er geen, dan is de database niet toe te voegen: voeg eerst de VM toe.
- **Tweede OLTP-database:** Database_suffix is dan verplicht, omdat de namen van de Availability Group en listener daaruit volgen.
- **Wijzigen en verwijderen:** naam, omgeving, rol, suffix en RDBMS van een database liggen vast; versie, licentie, Beheer en server zijn per omgeving te wijzigen. Verwijderen geldt voor alle vier de omgevingen.
- **VM vervangen waar een database op staat:** voeg de nieuwe VM toe, kies die bij de database en verwijder daarna de oude. Andersom kan niet. Alleen "Product verwijderen" kan een VM weghalen waar een database van een ander product op staat; het overzicht noemt die database en haar Database_server wordt leeg.

## Applicatie starten

- `uv run isk serve` start Waitress op `server.host`:`server.port` met `server.threads` threads (NFR-022). De service-installatie (NSSM, IIS) volgt in stap 4.3.
- `uv run isk serve --dev` start de ontwikkelserver van Flask; niet toegestaan bij `app.env = "production"`.
- De applicatie start niet als de migraties niet actueel zijn (NFR-033): draai dan eerst `uv run isk db upgrade`.

## Applicatielog (NFR-035, NFR-036)

Het log staat in `logging.dir/isk.log` en roteert bij 10 MB (10 bestanden). Elke regel bevat tijdstip, niveau, request-ID, gebruikersnaam, route en voor verzoeken de methode, statuscode en duur. Onverwachte fouten staan er met stacktrace in; de gebruiker ziet een foutpagina met het request-ID (ook in de response-header `X-Request-ID`), zodat de regel in het log terug te vinden is. Request-bodies worden niet gelogd.
