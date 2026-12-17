# Open-Meteo Zon

Zonnestroomverwachting voor Home Assistant op basis van de gratis instralingsverwachting van
[Open-Meteo](https://open-meteo.com). Geen account of API-sleutel nodig.

Per dakvlak (maximaal drie) haalt de integratie elk half uur de verwachte instraling op het schuine
paneelvlak op en rekent die om naar stroom:

    kWh per uur = instraling (W/m²) × kWp / 1000 × rendement

## Sensoren

| Sensor | Eenheid |
|---|---|
| Vermogen nu | W |
| Vandaag | kWh (attribuut `forecast`: verwachting per uur) |
| Morgen | kWh (attribuut `forecast`: verwachting per uur) |
| Rest van vandaag | kWh |
| Dit uur | kWh |
| Volgend uur | kWh |

Vermogen nu en Rest van vandaag worden elke minuut bijgewerkt; de verwachting zelf elk half uur.
Mislukt het ophalen, dan blijft de vorige verwachting nog 6 uur staan.

## Installeren

**Via HACS:** HACS → drie puntjes → *Custom repositories* → URL van deze repository, type
*Integration*. Installeer *Open-Meteo Zon* en herstart Home Assistant.

**Met de hand:** kopieer de map `custom_components/open_meteo_zon` naar `/config/custom_components/`
en herstart Home Assistant.

Daarna: Instellingen → Apparaten en diensten → Integratie toevoegen → *Open-Meteo Zon*.

## Instellen

- **Locatie:** standaard die van je Home Assistant.
- **Per dakvlak:** helling (0 = plat, 90 = verticaal), richting als kompasgraad (0 = noord,
  90 = oost, 180 = zuid, 270 = west) en het piekvermogen in kWp. Een vlak met 0 kWp telt niet mee.
- **Rendement:** het deel dat als stroom uit de omvormer komt, meestal 0,80 tot 0,90.
  Vergelijk een paar weken de verwachting met je echte opbrengst en stel dit bij.

Alles is later te wijzigen via *Configureren* bij de integratie.

## Beperkingen

- Geen rekening met schaduw, paneeltemperatuur of een omvormer die afkapt.
- Open-Meteo is gratis voor niet-commercieel gebruik (ruim 10.000 aanvragen per dag; deze integratie
  doet er per vlak 48 per dag).

## Testen

Het rekenwerk staat los van Home Assistant in `berekening.py`:

    python -m pytest tests -q
