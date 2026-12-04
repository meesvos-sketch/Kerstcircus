"""Kijkt bij twee doorverkopers (GoTicketShop en TopTicketShop) naar kaarten voor
de gewenste voorstellingen. Meldt alleen wat nieuw is. Koopt niets.

Een storing bij een doorverkoper geeft een waarschuwing, maar laat de run niet
mislukken (dus geen foutmail): de check bij Carre zelf is de belangrijkste.

Testen zonder browser:  python alternatief.py --html gts.html tts.html
"""
import json, os, re, sys
import wachter

STAAT = "gezien.json"
AANTAL = 2   # zoveel kaarten zijn er minimaal nodig


def te_koop(html):
    """{'26 dec 16:00': {'url': ..., 'prijs': ...}} volgens de JSON-LD van de site."""
    alle = [ev for d in wachter.ld_json(html) for ev in wachter.evenementen(d, ("20",))]
    if not alle:
        raise RuntimeError("geen enkele voorstelling in de pagina gevonden; is de site veranderd?")
    uit = {}
    for ev in alle:
        if not str(ev["startDate"]).startswith(wachter.DATUMS):
            continue
        for o in wachter.offers(ev):
            if wachter.status(o) in wachter.VRIJ:
                uit.setdefault(wachter.sleutel(ev["startDate"]),
                               {"url": o.get("url") or "", "prijs": o.get("price") or o.get("lowPrice")})
    return uit


def goticketshop(html):
    return {k: dict(v, aantal=None) for k, v in te_koop(html).items()}


def topticketshop(html):
    # Elke voorstelling is een kaartje <a data-track-value="143854" ...>...Nog 2 beschikbaar...</a>
    aantallen = {}
    for nr, kaart in re.findall(r'data-track-value="(\d+)"(.*?)</a>', html, re.S):
        n = re.search(r"Nog\s+(\d+)\s+beschikbaar", re.sub(r"<[^>]+>", " ", kaart), re.I)
        if n:
            aantallen[nr] = int(n[1])
    uit = {}
    for k, v in te_koop(html).items():
        aantal = aantallen.get(v["url"].rstrip("/").rsplit("/", 1)[-1])
        if aantal is None or aantal >= AANTAL:   # geen aantal genoemd = meestal ruim voorradig
            uit[k] = dict(v, aantal=aantal)
    return uit


SITES = (
    ("GoTicketShop", "https://www.goticketshop.nl/wereldkerstcircus-tickets/", goticketshop),
    ("TopTicketShop", "https://www.topticketshop.nl/wereldkerstcircus", topticketshop),
)


def omschrijf(k, v):
    delen = [f"nog {v['aantal']}" if v["aantal"] else "aantal onbekend"]
    if v["prijs"]:
        delen.append(f"vanaf EUR {float(v['prijs']):.0f} p.p.")
    return f"{k} ({', '.join(delen)})"


def main():
    testbestanden = sys.argv[2:] if len(sys.argv) > 2 and sys.argv[1] == "--html" else None
    w = wachter.wensen()
    try:
        with open(STAAT) as f:
            gezien = json.load(f)
    except (OSError, ValueError):
        gezien = {}
    for i, (naam, url, lees) in enumerate(SITES):
        try:
            html = open(testbestanden[i], encoding="utf-8").read() if testbestanden else wachter.haal_html(url)
            gevonden = lees(html)
        except Exception as e:
            print(f"::warning::{naam} kon niet gelezen worden: {e}")
            continue
        gevonden = {k: v for k, v in gevonden.items() if not w or k in w}
        print(naam + ":", {k: omschrijf(k, v) for k, v in gevonden.items()} or "niets te koop")
        nieuw = sorted(set(gevonden) - set(gezien.get(naam, [])))
        if nieuw:
            tekst = "; ".join(omschrijf(k, gevonden[k]) for k in nieuw)
            link = gevonden[nieuw[0]]["url"] or url
            wachter.meld(f"Doorverkoop {naam}", tekst + ". Let op: doorverkoop, vaak duurder dan bij Carre.", link)
        gezien[naam] = sorted(gevonden)
    with open(STAAT, "w") as f:
        json.dump(gezien, f)


if __name__ == "__main__":
    main()
