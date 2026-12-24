# CLAUDE.md — Infrastamkaart-applicatie (ISK)

Projectregels voor Claude Code. Bron: `docs/PRD.md` §13 (ontwikkelrichtlijnen), aangevuld met de kernprincipes uit het PRD. Wijzigen de afspraken, dan wordt dit bestand bijgewerkt (NFR-060).

## Het project in het kort

Een interne webapplicatie die per product precies één Infrastamkaart (ISK) bijhoudt: servers, databases, clusters, loadbalancers, Kubernetes, portalen/API's en tenants. De applicatie leidt namen af volgens beheerbare, geversioneerde naamgevingsconventies, laat elke afgeleide waarde handmatig overschrijven en publiceert onveranderlijke versies als PDF.

## Bronnen en voorrang

| Document | Rol |
|-|-|
| `docs/PRD.md` | De bouwopdracht. Elke eis heeft een ID (`FR-`, `NFR-`, `DR-`, `VR-`, `NC-`, `KT-`, `RD-`, `A-`, `Q-`). |
| `docs/ISK_data_v2.md` | Leidend datamodel. Bij tegenstrijdigheid met de prompt gaat dit voor. |
| `docs/Prompt_PRD_Infrastamkaart.md` | Oorspronkelijke opdracht met de beslissingen B-1 t/m B-11. |

- Bouw wat het PRD zegt. Wijk je af of is iets onduidelijk, verzin dan geen regel: leg het voor aan de opdrachtgever en leg het besluit daarna vast in het PRD (nieuwe versie met wijzigingentabel bovenaan).
- Werk in de volgorde van de roadmap (PRD §17): fase 0 → 1 → 2 → 3 → 4, stap voor stap.
- Verwijs in code, tests, commits en changelog naar de ID's uit het PRD.

## Taal

- UI-teksten, meldingen, PDF's, documentatie, docstrings, commentaar en commitboodschappen: **Nederlands**.
- Schermen en meldingen tonen geen codes uit het PRD (zoals DR-003); die zeggen een gebruiker niets (NFR-041).
- Identifiers: **Engels**, behalve domeinbegrippen (zie Stijl en naamgeving).
- Datums `dd-mm-jjjj`, 24-uurs tijden, tijdzone Europe/Amsterdam; opslag in UTC.

## Commando's

| Doel | Commando |
|-|-|
| Python installeren | `uv python install` (versie uit `.python-version`, 3.13) |
| Omgeving bijwerken | `uv sync` (ontwikkeling) / `uv sync --frozen --no-dev` (productie) |
| Dependency toevoegen | `uv add <package>` / `uv add --dev <package>` |
| Applicatie lokaal starten | `uv run isk serve --dev` |
| Tests | `uv run pytest` |
| Tests met dekking | `uv run pytest --cov=isk --cov-report=term-missing` |
| Lint | `uv run ruff check .` |
| Formatteren | `uv run ruff format .` (controle: `uv run ruff format --check .`) |
| Typecontrole | `uv run mypy` |
| Migratie maken | `uv run alembic revision --autogenerate --rev-id <NNNN> -m "<beschrijvende_naam>"` |
| Migraties uitvoeren | `uv run isk db upgrade` |
| Seed | `uv run isk seed` |
| Lockfile controleren | `uv lock --check` |

**Verboden:** `pip`, `python -m venv`, handmatig geactiveerde virtualenvs, globale Python-installaties, geheimen in code of git, `--no-verify`.

Op deze ontwikkelmachine (Windows) is geen globale Python aanwezig; gebruik altijd `uv run`.

## Dependencies

Alleen deze runtime-dependencies (PRD §12.5): `flask`, `flask-wtf`, `sqlalchemy`, `alembic`, `reportlab`, `waitress`, `pydantic`. Dev: `pytest`, `pytest-cov`, `ruff`, `mypy`, `pypdf`.

- Een nieuwe runtime-dependency vereist een ADR in `docs/adr/` en een motivatie in PRD §12.5.
- HTMX wordt als één bestand in `src/isk/web/static/vendor/` meegeleverd; geen npm, geen CDN (de applicatie werkt zonder internet).

## Architectuur en structuur

Mappenstructuur volgens PRD §12.4 (src-layout, package `isk`).

1. **Lagen strikt gescheiden.** Afhankelijkheden lopen alleen naar beneden: `web → services → (domain, persistence, pdf, integrations)`. `persistence`, `pdf` en `integrations` mogen `domain` gebruiken. `isk.domain` importeert niets uit `flask`, `sqlalchemy`, `isk.web`, `isk.persistence` of `isk.pdf`; een test bewaakt dit (NFR-050).
2. **Domeinlogica in `isk.domain`.** Afleidingsregels, conventie-engine, validaties, versienummering, snapshot en diff zijn zuivere functies of onveranderlijke dataclasses (`@dataclass(frozen=True)`). Referentiedata en regelset gaan als parameter mee, nooit via globale toestand of database.
3. **Transacties, autorisatie en audit alleen in `isk.services`.** Routes bevatten geen bedrijfslogica: parsen, service aanroepen, renderen.
4. **SQLAlchemy-modellen zonder bedrijfslogica.** Repositories zetten ORM-objecten om naar domeinobjecten en terug.
5. **Eén verantwoordelijkheid per functie**, maximaal ongeveer 40 regels en cyclomatische complexiteit ≤ 10 (NFR-056). Eén implementatie per DR/VR, gebruikt door UI én import.
6. **Geen dode code**, uitgecommentarieerde code of ongebruikte imports.
7. **Geen magische waarden.** Referentiedata en conventies komen uit de database (seed: PRD §8). Alleen de stabiele codes van systeemwaarden (Omgeving O/T/A/P, Database_rol, Type, enz.) staan als `StrEnum` in `isk.domain.codes` (NFR-055). Instellingen staan in `config.toml` of omgevingsvariabelen.

## Kernprincipes van het domein

Deze regels lopen door het hele PRD; wie ze mist, bouwt het verkeerd.

- **Afgeleide waarden worden opgeslagen** in de kolom van het veld zelf; of een waarde afgeleid of overschreven is, staat in de tabel `veldstatus` (ADR-006). Herberekening gebeurt in dezelfde transactie als de wijziging (AR-1).
- **Alles is handmatig overschrijfbaar** (Q-13). Een overschreven veld wordt nooit automatisch aangepast; terugzetten is een aparte actie (AR-3, AR-4). Afgeleide objecten (loadbalancer, AG, InnoDB Cluster, Kubernetes-record) worden herkend aan hun interne `afleidingssleutel`, niet aan hun velden (AR-9).
- **Handmatig moet alles ingevuld kunnen worden, zonder restricties; dat geldt voor alle invoer** (AR-10, besluit 1.5). Wijkt handmatige invoer af van een conventie, keuzelijstfilter of regel, dan geeft dat een **waarschuwing**, geen fout. Dat geldt ook voor beheerservers (`B`), `OTA` en DEVO-machines (VR-020). Keuzelijsten tonen eerst wat past en daarna de rest; uitzondering: `OS_versie` toont alleen versies van het OS, en `RDBMS_versie` en `RDBMS_licentie` alleen waarden van het RDBMS (FR-056, besluit 1.6). Databaseservers zijn ook een uitzondering: alleen servers waar de database op mag staan, zijn te zien en te kiezen (`DBS` voor OLTP, `DBE` voor Rapportage; VR-011, besluit 1.23). Hetzelfde geldt voor de `Server_pool` van een loadbalancer: alleen VM's met dezelfde Tier en Omgeving (DR-019, besluit 1.31). Een **fout** (opslaan geweigerd) alleen bij een leeg verplicht veld (FR-063, besluit 1.15), een Tier die niet bij de rol past (VR-005) en invoer die technisch niet op te slaan is:
  - dubbele namen (Product_code, Server_naam, File_Share, Database_naam binnen product en omgeving, één database per AG);
  - een Database_suffix (of het ontbreken ervan) die al bij een andere OLTP-database met hetzelfde RDBMS hoort (VR-009, besluit 1.27);
  - een verwijzing naar iets dat niet bestaat of is gedeactiveerd, of naar een cluster van een ander product;
  - lege sleutelvelden, te lange tekst en een Product_code die niet in een webadres past (VR-001).
- **Wat een VM bepaalt, ligt na opslaan vast** (FR-040, besluit 1.13): Server_naam, OS, rol, Tier en Omgeving zijn niet te wijzigen, ook niet automatisch; de rest wel. Dit is een uitzondering op Q-13 en AR-10.
- **Wat een database bepaalt, ligt ook vast** (FR-048, besluit 1.26): Database_naam, Omgeving, Database_rol, Database_suffix en RDBMS. Een afwijkende naam vult de gebruiker bij het toevoegen in. Toevoegen en verwijderen gelden voor alle vier de omgevingen (`database.reeks`); wijzigen gaat per omgeving. Een VM waar een database op staat, is niet te verwijderen of te ontkoppelen (FR-042).
- **Wat een loadbalancer bepaalt, ligt altijd vast** (FR-047, besluit 1.32): LB_VIP_naam, Type_LB, Tier, Omgeving en Beheer. Ze blijven automatisch en volgen Product_code en Tenant_AP. Alleen LB_VIP, Server_poort en Server_pool zijn te wijzigen.
- **Rol en Tier zijn 1-op-1** (DR-006, besluit 1.16): WEB–FE, APP–BE, DBS–DB, DBE–Reporting, BAT–Batch. De gebruiker kiest alleen de Tier; de rol volgt daaruit en is geen invoerveld.
- **Een veld toont alleen zijn waarde** (§9.1, besluit 1.15): geen markering automatisch/handmatig en geen tekst bij een leeg veld. Achter de naam van een invoerveld dat leeg mag blijven, staat "(optioneel)" (FR-063, besluit 1.19; lijst `OPTIONAL_FIELDS`). Een leeg verplicht veld krijgt na een geweigerde opslag een rode rand.
- **Drie bevindingniveaus:** Fout (niet op te slaan), Onvolledig (een opgeslagen object mist een gegeven; alleen definitief publiceren geblokkeerd), Waarschuwing (niets geblokkeerd; bij definitief publiceren bewust bevestigen).
- **Regelset per product.** Bij het aanmaken van een product worden de actuele versies van alle NC's en KT's vastgelegd. Een nieuwe conventieversie raakt bestaande producten nooit (FR-085). Versies van conventies zijn onveranderlijk: geen UPDATE of DELETE.
- **Gepubliceerde ISK-versies zijn onveranderlijk** (snapshot + PDF). Een oude PDF wordt nooit opnieuw gegenereerd. Alleen bewust publiceren maakt een versie.
- **Product verwijderen** (alleen Beheerder) verwijdert alles van het product in één transactie, maar nooit VM's of File Shares die een ander product nog gebruikt, en nooit referentiedata, conventies, gebruikers of de audit trail (FR-100 t/m FR-105).
- **Audit:** acties zijn alleen `aanmaken`, `wijzigen` en `verwijderen`, met een kolom `automatisch` voor door de applicatie afgeleide wijzigingen en een `correlatie_id` per gebruikershandeling (FR-134, FR-136).
- **Bewust vastgestelde waarden niet "corrigeren"**, bijv. Levering → `/data` en Verwerking → `/leveren` (DR-014), en de template-fouten die het PRD noemt niet overnemen (B-4, B-5).

## Stijl en naamgeving

- PEP 8, afgedwongen door Ruff (o.a. `E`, `F`, `W`, `I`, `N`, `UP`, `B`, `C4`, `SIM`, `D`, `C901`, `PL`); regellengte 100; configuratie in `pyproject.toml`.
- Ruff slaat `docs/` over: de codefragmenten in het PRD zijn illustratief en blijven ongewijzigd.
- Type hints overal. mypy `strict` voor `isk.domain` en `isk.services`, standaardmodus voor de rest.
- Velden uit `ISK_data_v2.md` heten in code exact zoals in v2, in kleine letters: `product_code`, `tenant_ap`, `lb_vip_naam`, `server_pool`, `cluster_members`. Domeinbegrippen die geen v2-veld zijn, mogen Nederlands blijven waar dat duidelijker is (`kavel`, `omgeving`, `regelset`, `veldstatus`), consequent toegepast.
- Klassen `PascalCase`, functies en variabelen `snake_case`, constanten `UPPER_SNAKE_CASE`.
- Afleidingsregels heten `derive_<veld>` (bijv. `derive_endpoint_fe`), validaties `check_<onderwerp>` (bijv. `check_server_name`).
- Databasetabellen: enkelvoud, kleine letters, Nederlands zoals PRD §6 (`product`, `vm`, `portaal_api_omgeving`).
- Migraties hebben een beschrijvende naam (`0003_voeg_veldstatus_toe.py`), nooit alleen een hash.

## Docstrings en commentaar

- Elke module, klasse en publieke functie heeft een **Nederlandse** docstring in Google-stijl met `Args:`, `Returns:` en `Raises:` (NFR-061, Ruff `D1xx`).
- Een functie die een regel implementeert, noemt het ID op de eerste regel en de bron:

  ```python
  def derive_endpoint_fe(...) -> str | None:
      """DR-011: leid Endpoint_FE af (NC-02, B-5).

      Args:
          product_code: Product_code in kleine letters.
      Returns:
          Het endpoint in kleine letters, of None bij RestAPI/SoapService of een backend-context.
      Raises:
          ConventionError: als de conventie geen variant voor de omgeving heeft.
      """
  ```

- Commentaar legt uit **waarom**, niet wat: `# B-6: Levering → /data is bewust zo vastgesteld; niet "corrigeren".`

## Tests

- Pytest; testbestanden spiegelen de modulestructuur (`tests/unit/domain`, `tests/integration`, `tests/pdf`, `tests/fixtures`).
- Testnamen beschrijven het gedrag en bevatten het ID: `test_dr011_portaal_in_ontwikkel_krijgt_dev_achtervoegsel`, `test_vr020_omgevingsletter_b_wordt_geweigerd`.
- Elke DR, NC en VR heeft minstens één positieve en één negatieve test (NFR-054); gebruik `pytest.mark.parametrize` voor de voorbeeldtabellen uit het PRD. Een test controleert dat elk DR-ID uit het PRD in de code voorkomt.
- Integratietests gebruiken per test een tijdelijke SQLite-database met migraties en seed.
- Geen afhankelijkheid van volgorde, tijdstip (vaste klok-fixture) of netwerk.
- Testdata: de vier scenario's D1–D4 uit PRD §15.5, als JSON in `tests/fixtures/scenario/`, geladen via de gewone importservice. Ze zijn géén functie van de applicatie.
- Dekking: ≥ 90% voor `isk.domain`, ≥ 75% totaal (NFR-053).

## Projectdocumentatie

| Bestand | Bijwerken |
|-|-|
| `docs/PRD.md` | Bij elk besluit: nieuwe versie met wijzigingentabel, en de geraakte eisen zelf |
| `docs/ISK_data_v2.md` | Als een besluit een veld, regel of conventie daarin raakt |
| `README.md` | Bij elke stap waarin doel, installatie, starten, tests of mappenstructuur verandert |
| `docs/architectuur.md` | Bij een architectuurwijziging |
| `docs/datamodel.md` | Bij elke migratie (verschillen t.o.v. het PRD motiveren) |
| `docs/beheer.md` | Bij elke beheerrelevante wijziging |
| `docs/adr/NNNN-<onderwerp>.md` | Bij elk nieuw besluit (ADR-001 t/m ADR-010 uit PRD §12) |
| `CHANGELOG.md` | Bij elke stap, Keep a Changelog-formaat, met FR/DR-ID's |
| `CLAUDE.md` | Bij gewijzigde afspraken |

## Definition of Done per stap

Een stap uit PRD §17 is klaar als:

1. alle requirements van de stap zijn gebouwd en aantoonbaar (als test of als handmatige teststap in de CHANGELOG-entry);
2. `uv run pytest` slaagt en de dekkingsdrempels worden gehaald;
3. `uv run ruff check .`, `uv run ruff format --check .` en `uv run mypy` geen fouten geven;
4. nieuwe of gewijzigde DR/NC/VR-implementaties ID-docstrings en positieve en negatieve tests hebben;
5. schemawijzigingen in een Alembic-migratie met beschrijvende naam zitten en `docs/datamodel.md` is bijgewerkt;
6. `CHANGELOG.md`, `README.md` (indien relevant), `docs/*` en ADR's zijn bijgewerkt;
7. de applicatie start met `uv run isk serve --dev` en een handmatig aangemaakte test-ISK met de gegevens van die stap in te voeren is en (vanaf stap 1.3) weer te verwijderen zonder fouten.

## Git

- Werk op een branch, niet rechtstreeks op `main`.
- Eén commit (of een kleine reeks) per stap, met een Nederlandse, beschrijvende boodschap die de stap-ID noemt, bijv. `Stap 1.4: VM's en File Shares`.
- Commit alleen als alle controles uit de Definition of Done slagen; nooit `--no-verify`.
- Geen geheimen in git: `ISK_SECRET_KEY` en andere geheimen komen uit omgevingsvariabelen; `config.toml` met echte waarden niet committen (alleen `config.example.toml`).
