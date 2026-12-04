# Kerstcircus-wachter

Kijkt automatisch of er kaarten vrijkomen voor het Wereldkerstcircus in Carré op 25 en 26 december 2026, en stuurt dan een pushbericht via [ntfy](https://ntfy.sh). Koopt zelf niets.

Wat hij controleert:

- **Carré zelf** (`wachter.py`): stuurt een melding zodra een gewenste voorstelling niet meer uitverkocht is.
- **Doorverkopers GoTicketShop en TopTicketShop** (`alternatief.py`): stuurt alleen een melding als er iets *nieuws* te koop is, met aantal en prijs. Bij TopTicketShop alleen als er minstens 2 kaarten zijn.

## Instellen

1. Installeer de ntfy-app en abonneer je op je eigen, moeilijk te raden topicnaam.
2. Zet die naam in GitHub onder *Settings → Secrets and variables → Actions* als secret `NTFY_TOPIC`.
3. Test het: *Actions → kerstcircus-wachter → Run workflow* (vinkje "Stuur testmelding" aan). Je hoort dan direct een melding te krijgen.

De gewenste voorstellingen staan bovenaan in `.github/workflows/wachter.yml` bij `WENSEN`.

## Goed om te weten

- GitHub start geplande runs niet stipt: het staat op elke 10 minuten, maar in de praktijk is het vaak eens per uur.
- Een groene run betekent dat de check gelukt is, niet dat er kaarten zijn. Een rode run (met foutmail) betekent dat de Carré-pagina niet gelezen kon worden.
- Als een doorverkoper even niet werkt, zie je een waarschuwing in de run, maar krijg je geen foutmail.
- Carré heeft ook een eigen wachtlijst: klik op de site op een rode (uitverkochte) voorstelling en registreer je.
- Stop de wachter na de kerst: *Actions → kerstcircus-wachter → ⋯ → Disable workflow*.
