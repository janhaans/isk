# ADR-006: Afgeleide waarden materialiseren met veldstatus

- **Status:** aanvaard
- **Datum:** 21-12-2026
- **Bron:** PRD §12.1

## Context
Veel velden worden afgeleid volgens naamgevingsconventies (DR-001 t/m DR-033), maar alles is handmatig overschrijfbaar (Q-13). Een overschreven veld mag nooit automatisch worden aangepast (AR-3, AR-4).

## Besluit
Afgeleide waarden worden opgeslagen in de kolom van het veld zelf. De tabel `veldstatus` legt per veld vast of de waarde afgeleid of overschreven is. Herberekening gebeurt in de servicelaag, in dezelfde transactie als de wijziging (AR-1).

## Gevolgen
- Weergave, zoeken en PDF lezen gewoon de kolommen; geen herberekening bij elke lezing.
- Afgeleide objecten (loadbalancer, AG, InnoDB Cluster, Kubernetes-record) worden herkend aan een interne `afleidingssleutel` (AR-9).

## Alternatieven
- **Altijd on-the-fly berekenen:** geen plek om overschrijvingen naast afleidingen te bewaren en duurder bij lezen.
- **Aparte kolommen per veld (afgeleid + handmatig):** verdubbelt het schema.
