"""Houdt de officiele Carre-pagina in de gaten voor 25 en 26 december 2026.
Meldt via ntfy. Koopt niets zelf.

Testen zonder browser:  python wachter.py --html opgeslagen_pagina.html
"""
import json, os, re, sys, urllib.request

URL = "https://carre.nl/voorstelling/wereldkerstcircus-2627"
DATUMS = ("2026-12-25", "2026-12-26")
VRIJ = ("instock", "limitedavailability")


# ---------- hulpfuncties (ook gebruikt door alternatief.py) ----------

def haal_html(url, wacht_ms=8000):
    """Opent de pagina in een onzichtbare browser en geeft de HTML terug."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            pagina = browser.new_page(locale="nl-NL")
            antwoord = pagina.goto(url, wait_until="domcontentloaded", timeout=60000)
            if antwoord and antwoord.status >= 400:
                raise RuntimeError(f"site weigert of faalt (status {antwoord.status})")
            pagina.wait_for_timeout(wacht_ms)
            return pagina.content()
        finally:
            browser.close()


def ld_json(html):
    """Alle JSON-LD-blokken uit de pagina (gestructureerde data voor zoekmachines)."""
    for blok in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            yield json.loads(blok)
        except ValueError:
            continue


def evenementen(obj, datums=DATUMS):
    """Alle voorstellingen (objecten met startDate) op een van de datums, hoe diep ook genest."""
    if isinstance(obj, dict):
        if "startDate" in obj and str(obj["startDate"]).startswith(datums):
            yield obj
        for v in obj.values():
            yield from evenementen(v, datums)
    elif isinstance(obj, list):
        for v in obj:
            yield from evenementen(v, datums)


def sleutel(start):
    """'2026-12-26T16:00:00+01:00' -> '26 dec 16:00'"""
    return f"{start[8:10]} dec {start[11:16]}"


def offers(ev):
    o = ev.get("offers") or []
    return o if isinstance(o, list) else [o]


def status(offer):
    """'http://schema.org/SoldOut' -> 'soldout'"""
    return str(offer.get("availability", "?")).rsplit("/", 1)[-1].lower()


def wensen():
    return [w.strip() for w in os.environ.get("WENSEN", "").split(",") if w.strip()]


def meld(titel, tekst, link=URL):
    """Stuurt een pushbericht via ntfy (alleen als NTFY_TOPIC is ingesteld)."""
    print(f"MELDING: {titel} - {tekst}")
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        print("(geen NTFY_TOPIC ingesteld, dus geen pushbericht verstuurd)")
        return
    req = urllib.request.Request(
        f"https://ntfy.sh/{topic}", data=tekst.encode("utf-8"),
        headers={"Title": titel, "Priority": "urgent", "Tags": "circus_tent", "Click": link})
    urllib.request.urlopen(req, timeout=30)


# ---------- Carre ----------

def voorstellingen(html):
    """{'26 dec 16:00': ['soldout'], ...} voor de gekozen datums."""
    uit = {}
    for data in ld_json(html):
        for ev in evenementen(data):
            uit[sleutel(ev["startDate"])] = [status(o) for o in offers(ev)]
    return uit


def lees_carre():
    if len(sys.argv) > 2 and sys.argv[1] == "--html":   # voor testen
        return voorstellingen(open(sys.argv[2], encoding="utf-8").read())
    for poging in (1, 2):   # bij een haperende pagina nog een keer proberen
        try:
            gevonden = voorstellingen(haal_html(URL))
            if gevonden:
                return gevonden
            print(f"Poging {poging}: pagina geladen, maar geen voorstellingen gevonden.")
        except Exception as e:
            print(f"Poging {poging}: pagina laden mislukt: {e}")
    return {}


def main():
    if os.environ.get("TEST") == "true":
        meld("Testmelding", "De kerstcircus-wachter kan je bereiken.")
    gevonden = lees_carre()
    if not gevonden:
        print("::error::Geen gegevens voor 25 of 26 december gevonden op de Carre-pagina; controleer de pagina.")
        sys.exit(1)
    print("Carre:", gevonden)
    w = wensen()
    onbekend = [x for x in w if x not in gevonden]
    vrij = [t for t, s in sorted(gevonden.items())
            if (not w or t in w) and any(x in VRIJ for x in s)]
    if vrij:
        meld("Kerstcircus: kaarten bij Carre!", "Mogelijk vrij: " + ", ".join(vrij) + ". Tik om te openen.")
    else:
        print("Carre: nog steeds uitverkocht.")
    if onbekend:
        print("::error::Staat in WENSEN maar niet op de Carre-pagina (typfout?):", ", ".join(onbekend))
        sys.exit(1)


if __name__ == "__main__":
    main()
