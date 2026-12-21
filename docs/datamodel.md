# Datamodel (zoals gebouwd)

Het ontwerp staat in PRD §6 en §8; het leidende datamodel in [`ISK_data_v2.md`](ISK_data_v2.md).

**Stand na stap 1.1:** er is nog geen databaseschema. De SQLAlchemy-modellen, de eerste Alembic-migratie en de seed volgen in stap 1.2. Vanaf dan beschrijft dit document per migratie het schema zoals gebouwd, met gemotiveerde verschillen ten opzichte van het PRD.

## Formaat van `definitie_json` (stap 1.1)

De domeinmodule leest de definities van conventies en koppeltabellen (`naamgevingsregel_versie.definitie_json`, PRD §6.3.3) in met `isk.domain.conventions.registry`. Stap 1.2 slaat ze in dit formaat op en seedt versie 1 met de beginwaarden uit PRD §8.2 en §8.3.3.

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

- Een variant kan beperkt zijn tot `omgevingen`, een `context` (contextcode uit RD-05) en/of `suffix` (`true` = alleen met, `false` = alleen zonder Database_suffix). De engine kiest de meest specifieke passende variant: context > omgeving > algemeen; bij gelijke specificiteit de eerste.
- `omgevingswaarden` en `tierwaarden` zijn optioneel; `{omgeving}` en `{tier}` leveren hun waarde via deze tabellen.
- Bij inlezen wordt gecontroleerd (FR-082): alleen toegestane placeholders (§8.3.2), accolades in balans, `{suffix}` alleen in een suffixvariant, en een variant (met omgevings- en tierwaarden) voor elke verplichte omgeving. Verplichte omgevingen: O/T/A/P voor NC-01, -02, -03, -05, -08, -09; A/P voor NC-04, -06, -07. NC-05, -06 en -07 hebben een variant met én zonder suffix nodig.

**NC-01 (servernaam)** heeft precies één variant en daarnaast de beheerbare validatieregel (FR-086):

```json
{
  "hoofdletters": "upper",
  "varianten": [{"sjabloon": "{platform}-{alias}{omgeving}-{kavel_letter}{volgnummer}"}],
  "omgevingswaarden": {"O": "O", "T": "T", "A": "A", "P": "P"},
  "validatie": {
    "platforms": ["MS", "LX", "LB", "VA", "NS", "PD"],
    "geweigerde_omgevingen": [{"waarde": "B", "melding": "..."}, {"waarde": "OTA", "melding": "..."}],
    "geweigerde_patronen": [{"naam": "DEVO", "patroon": "^MS-DEVO-(\\d{3}|U\\d{2})$", "melding": "..."}],
    "volgnummer_cijfers": 2,
    "uitzonderingen": [{"naam": "...", "patroon": "...", "toelichting": "..."}]
  }
}
```

De toegestane omgevingsletters zijn de waarden van `omgevingswaarden`.

**Koppeltabellen:** `{"rijen": [...]}` met per rij `kavel` + `letter` (KT-01), `kavel` + `domeingroep` (KT-02), `domeingroep` + `omgeving` + `domein` (KT-03) of `context` + `segment` (KT-04). Een kavel zonder kavel-letter (O&T) heeft geen rij in KT-01.
