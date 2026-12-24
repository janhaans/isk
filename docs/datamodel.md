# Datamodel (zoals gebouwd)

Het ontwerp staat in PRD §6 en §8; het leidende datamodel in [`ISK_data_v2.md`](ISK_data_v2.md).

**Stand na stap 1.5:** migraties `0001` t/m `0007`. Migratie `0001_eerste_schema` bevat alle tabellen uit PRD §6 en §8, plus de seed met de beginwaarden uit §8. Dit document beschrijft per migratie het schema zoals gebouwd, met gemotiveerde verschillen ten opzichte van het PRD.

## Migratie `0001_eerste_schema` (stap 1.2)

Modellen: `src/isk/persistence/models/` (`base.py`, `refdata.py`, `system.py`, `product.py`, `infrastructure.py`). Migratie: `src/isk/persistence/migrations/versions/0001_eerste_schema.py`.

| Groep | Tabellen |
|-|-|
| Referentiedata (§8.1) | `kavel`, `tenant`, `kavel_tenant`, `kubernetes_cluster`, `kubernetes_cluster_omgeving`, `context`, `tier`, `serverrol`, `os`, `os_versie`, `platform`, `rdbms`, `rdbms_versie`, `rdbms_licentie`, `authenticatiemiddel`, `keuzelijst_waarde` |
| Regelset (§6.3.3) | `naamgevingsregel`, `naamgevingsregel_versie`, `product_regelversie` |
| Product en ISK (§6.3.1, §6.3.2) | `product`, `isk`, `isk_versie`, `isk_versie_pdf` |
| Infrastructuur (§6.3.4 t/m §6.3.11) | `vm`, `product_vm`, `file_share`, `file_share_omgeving`, `product_file_share`, `loadbalancer`, `loadbalancer_server`, `database`, `availability_group`, `ag_cluster_member`, `innodb_cluster`, `innodb_cluster_member`, `kubernetes_deployment`, `portaal_api`, `portaal_api_omgeving`, `portaal_api_authenticatiemiddel` |
| Overig (§6.4, §6.5) | `veldstatus`, `gebruiker`, `audit_log` |

**Algemeen**

- Entiteitstabellen hebben de standaardkolommen `id`, `aangemaakt_op`, `gewijzigd_op` en `gewijzigd_door` (FK `gebruiker`). Referentietabellen hebben daarnaast `volgorde`, `actief` en `systeemwaarde` (FR-091). Koppeltabellen hebben alleen hun sleutels; `product_vm` heeft ook `gekoppeld_op` en `gekoppeld_door` (basis voor FR-103).
- Tijdstippen worden in UTC opgeslagen (A-42); het kolomtype `UtcDateTime` weigert tijdstippen zonder tijdzone.
- Constraints hebben vaste namen (`pk_`, `fk_`, `uq_`, `ck_`, `ix_`), zodat latere migraties voorspelbaar zijn.
- CHECK-constraints op formele waarden: omgevingscodes O/T/A/P, `tenant.soort`, `gebruiker.rol`, `audit_log.actie`, `veldstatus.status`, `isk_versie.status`, `rdbms.cluster_type`, `naamgevingsregel.soort` en poorten 1–65535.
- `ON DELETE CASCADE` alleen voor zuivere onderdelen van een product (§6.5); nooit op `vm`, `file_share`, `audit_log` of `naamgevingsregel_versie`.
- Pragma's bij elke verbinding (NFR-021): `journal_mode=WAL`, `busy_timeout=5000`, `foreign_keys=ON`.

**Triggers**

| Trigger | Regel |
|-|-|
| `trg_product_maakt_isk` | FR-002: bij het invoegen van een product ontstaat in dezelfde transactie de ISK (versie 0.0) |
| `trg_isk_niet_zonder_product` | FR-002: een ISK kan niet los van een bestaand product worden verwijderd |
| `trg_regelversie_geen_update`, `trg_regelversie_geen_delete` | ADR-007: versies van naamgevingsregels zijn onveranderlijk |
| `trg_product_regelversie_hoort_bij_regel` | FR-085: de versie in een regelsetrij hoort bij de regel van die rij |

**Verschillen met en uitwerkingen van het PRD**

1. **Edge-loadbalancer (B-8).** De koppeling Edge-waarde ↔ Greenfield-tenant staat als `tenant.edge_type_lb_id` (uniek) aan de tenantkant, niet als tenantkolom op `keuzelijst_waarde`. Reden: `tenant.beheer_id` verwijst al naar `keuzelijst_waarde`; een verwijzing terug zou een kringverwijzing geven die SQLite niet netjes kan migreren. De repository zet de koppeling om naar `TypeLb.tenant_id` in het domein.
2. **Standaardwaarden.** `keuzelijst_waarde.standaard` en `rdbms_licentie.standaard` leggen de kolom "standaard" uit RD-08 en RD-12 vast. `rdbms` heeft de systeemwaarden `os_id` en `cluster_type` (B-9).
3. **RD-03 omgevingen** staan in de koppeltabel `kubernetes_cluster_omgeving`.
4. **FR-100, volgorde van verwijderen.** Door `trg_isk_niet_zonder_product` worden `isk`, `isk_versie` en `isk_versie_pdf` via de cascade van `product` verwijderd, niet als aparte stap ervóór. De overige volgorde uit §6.5 blijft gelden (stap 1.3).
5. **Optimistic locking.** `product.versie_teller` is de `version_id_col` van SQLAlchemy: elke wijziging van de productrij verhoogt hem en een verouderde teller geeft `StaleDataError` (NFR-021). De servicelaag raakt bij elke wijziging van het aggregaat de productrij aan (stap 1.4).
6. **Hoofdletterongevoelig uniek.** `gebruiker.gebruikersnaam` (A-17) en `file_share.file_share` (§6.3.5) hebben collatie `NOCASE`. `vm.server_naam` is gewoon uniek: de naam wordt in hoofdletters opgeslagen (NC-01).
7. **Verplichtheid.** Velden die bij het opslaan door de gebruiker verplicht zijn (D in §6.3), zoals `vm.tier_id`, `vm.os_id` en `database.database_naam`, mogen leeg zijn; de controle is VR-016 (FR-063).
8. **`naamgevingsregel_versie`** heeft alleen `aangemaakt_op` en `aangemaakt_door` (onveranderlijk). `audit_log` heeft geen standaardkolommen en geen FK naar `product` (A-21).
9. **Geen cascade** op `availability_group.database_id`: de servicelaag verwijdert een AG vóór zijn database (FR-030, FR-100).

10. **`product_file_share.gekoppeld_op` en `gekoppeld_door`** (migratie `0002`, stap 1.4). PRD §6.3.5 noemt alleen de sleutel; de koppeltabel krijgt dezelfde kolommen als `product_vm`. Bestaande koppelingen krijgen het aanmaakmoment van de File Share.
11. **Geen eigenaar** (migratie `0003`, stap 1.4, PRD 1.12). `vm.eigenaar_product_id` en `file_share.eigenaar_product_id` zijn vervallen; het gebruik staat volledig in `product_vm` en `product_file_share`. SQLite bouwt beide tabellen daarvoor opnieuw op. `isk db upgrade` zet de vreemde sleutels daarbij tijdelijk uit, controleert ze daarna en draait alles terug als er iets niet klopt.
12. **`vm.ad_domain` is tekst(255)** (migratie `0004`, stap 1.4, PRD 1.18) en bevat de volledige domeinnaam. De migratie zet automatische waarden om met KT-03 uit de regelset van de producten op de VM; handmatige waarden blijven staan. De omzetting zelf geeft geen auditregels.
13. **Lege waarden bij clusters en loadbalancers** (migratie `0005`, stap 1.5). `loadbalancer.type_lb_id`, `availability_group.ag_listener_naam` en `availability_group.database_id` mogen leeg zijn. Reden: Tenant_AP mag "geen" zijn (PRD 1.10), waardoor er geen Type_LB volgt; een naar O of T overschreven AG heeft geen conventie voor de listener (AR-10); een vervallen AG met handmatige gegevens blijft staan zonder database (FR-030). Alle bestaande CHECK-constraints blijven behouden.
14. **NC-05 versie 2** (migratie `0006`, stap 1.5, PRD 1.24), zonder schemawijziging. Een bestaande database krijgt een nieuwe versie van NC-05 met eigen varianten voor Rapportage. Producten zonder Rapportage-database gaan mee naar die versie (hun namen blijven gelijk), zonder auditregel; een product met een Rapportage-database houdt zijn regelset (FR-085). Een nieuwe database krijgt deze varianten via de seed als versie 1. Terugdraaien laat de versie staan, want versies zijn onveranderlijk (ADR-007).
15. **`database.reeks`** (migratie `0007`, stap 1.5, PRD 1.26): een nummer binnen het product dat voor dezelfde database in O, T, A en P gelijk is, zodat verwijderen in alle omgevingen kan. De naam is daar niet geschikt voor, want die kan per omgeving afwijken. Bestaande databases zijn gegroepeerd op rol, suffix en RDBMS.

## Gebruik van het schema vanaf stap 1.5

- `veldstatus` met `entiteit_type` `database` heeft zes rijen per database (`omgeving`, `database_naam`, `beheer`, `rdbms_licentie`, `database_server`, `cluster`), `loadbalancer` zeven, `availability_group` vijf en `innodb_cluster` twee. Lijsten (`server_pool`, `cluster_members`) staan er als JSON-lijst van Server_namen in; een cluster als zijn `afleidingssleutel`.
- Welke databases in een cluster staan, is één gegeven met twee weergaven (DR-028, DR-030): het veld Cluster van de database. `availability_group.database_id` volgt daaruit en heeft geen eigen veldstatus.
- De audit trail toont bij Cluster de naam, nooit de interne `afleidingssleutel` (AR-9).

## Gebruik van het schema vanaf stap 1.4

- `veldstatus` met `entiteit_type = "vm"` heeft zeven rijen per VM: `server_naam`, `omgeving`, `tier`, `tenant`, `os`, `ad_domain` en `tier_block_storage`. File Shares hebben geen afleidbare velden.
- `vm.dfw_tag` is toekomstig (B-11) en `vm.ip` wacht op de koppeling met Zabbix (FR-045); beide blijven leeg.
- Koppelen en ontkoppelen staan in de audit trail met `entiteit_type` `product_vm` of `product_file_share`; een gewijzigde veldstatus heeft een eigen regel met veld `<veld>.veldstatus` (FR-134).

## Gebruik van het schema vanaf stap 1.3 (geen migratie)

- `veldstatus` bevat voor elk product rijen voor `tenant_ap` (DR-002) en `tenant_ot` (DR-003), met `entiteit_type = "product"`. De afgeleide waarden staan erin als tenant-ID (de stabiele code), niet als databasesleutel.
- Kiest de gebruiker bij Tenant_AP of Tenant_OT bewust "geen", dan is de kolom leeg en de veldstatus `overschreven`; een leeg veld met status `automatisch` is nog niet ingevuld (PRD 1.10).
- Een product wordt in één keer ingevoegd met alle kolommen, inclusief de afgeleide Tenant_OT, zodat `versie_teller` op 1 begint.
- "Product verwijderen" verwijdert eerst de veldstatussen van het product en daarna de productrij; ISK, ISK-versies, PDF's en regelset gaan via de cascade (zie punt 4 hierboven). De auditregel van het verwijderen bevat de aantallen in `oude_waarde`.

## Seed (stap 1.2)

`uv run isk seed` voegt de beginwaarden uit `src/isk/persistence/seed/beginwaarden.json` toe (FR-093): 121 rijen, waaronder versie 1 van NC-01 t/m NC-09 en KT-01 t/m KT-04. Een waarde wordt herkend aan haar stabiele code (`code`, `tenant_id`, `alias`, of `lijst` + `code`) en alleen toegevoegd als ze ontbreekt; bestaande, gewijzigde of gedeactiveerde waarden blijven ongemoeid. Van een bestaande naamgevingsregel voegt de seed nooit een versie toe. De conventies worden vóór het opslaan met de domeinparser gecontroleerd. Systeemwaarden: de lijsten `omgeving`, `beheer`, `database_rol`, `portaal_type` en `ja_nee`, `type_lb` F5, kavel en tenant O&T, de aliassen DBS en DBE, beide RDBMS'en en het authenticatiemiddel Geen.

## Formaat van `definitie_json` (stap 1.1)

De domeinmodule leest de definities van conventies en koppeltabellen (`naamgevingsregel_versie.definitie_json`, PRD §6.3.3) in met `isk.domain.conventions.registry`. Ze staan in dit formaat in de database; de seed levert versie 1 met de beginwaarden uit PRD §8.2 en §8.3.3.

**Conventie (NC-02 t/m NC-09):**

```json
{
  "hoofdletters": "lower",
  "varianten": [
    {"omgevingen": ["O", "T"], "sjabloon": "{product_code}-web-{context}-dev.{domein}"},
    {"omgevingen": ["A", "P"], "sjabloon": "{product_code}-web-{context}.{domein}"},
    {"context": "LEVERING", "sjabloon": "api.{product_code}.nl/data"},
    {"suffix": true, "sjabloon": "{product_code}_{suffix}_{omgeving}"}
  ],
  "omgevingswaarden": {"A": "acceptatie", "P": "productie"},
  "tierwaarden": {"FE": "fe", "BE": "be"}
}
```

- Een variant kan beperkt zijn tot `omgevingen`, een `context` (contextcode uit RD-05) en/of `suffix` (`true` = alleen met, `false` = alleen zonder Database_suffix). Bij NC-05 kan een variant ook voor één `database_rol` gelden (`OLTP` of `RAPPORTAGE`). De engine kiest de meest specifieke passende variant: context of Database_rol > omgeving > algemeen; bij gelijke specificiteit de eerste.
- `omgevingswaarden` en `tierwaarden` zijn optioneel; `{omgeving}` en `{tier}` leveren hun waarde via deze tabellen.
- Bij inlezen wordt gecontroleerd (FR-082): alleen toegestane placeholders (§8.3.2), accolades in balans, `{suffix}` alleen in een suffixvariant, en een variant (met omgevings- en tierwaarden) voor elke verplichte omgeving. Verplichte omgevingen: O/T/A/P voor NC-01, -02, -03, -05, -08, -09; A/P voor NC-04, -06, -07. NC-05, -06 en -07 hebben een variant met én zonder suffix nodig, NC-05 voor elke Database_rol.

**NC-01 (servernaam)** heeft precies één variant en daarnaast de beheerbare validatieregel (FR-086):

```json
{
  "hoofdletters": "upper",
  "varianten": [{"sjabloon": "{platform}-{alias}{omgeving}-{kavel_letter}{volgnummer}"}],
  "omgevingswaarden": {"O": "O", "T": "T", "A": "A", "P": "P"},
  "validatie": {
    "platforms": ["MS", "LX"],
    "geweigerde_omgevingen": [{"waarde": "B", "melding": "..."}, {"waarde": "OTA", "melding": "..."}],
    "geweigerde_patronen": [{"naam": "DEVO", "patroon": "^MS-DEVO-(\\d{3}|U\\d{2})$", "melding": "..."}],
    "volgnummer_cijfers": 2,
    "uitzonderingen": [{"naam": "...", "patroon": "...", "toelichting": "..."}]
  }
}
```

`geweigerde_omgevingen` en `geweigerde_patronen` beschrijven servers buiten de ISK. De sleutelnamen dateren van vóór besluit 1.5; sindsdien geven ze waarschuwing VR-020 en weigeren ze niets.

De toegestane omgevingsletters zijn de waarden van `omgevingswaarden`.

**Koppeltabellen:** `{"rijen": [...]}` met per rij `kavel` + `letter` (KT-01), `kavel` + `domeingroep` (KT-02), `domeingroep` + `omgeving` + `domein` (KT-03) of `context` + `segment` (KT-04). Een kavel zonder kavel-letter (O&T) heeft geen rij in KT-01.
