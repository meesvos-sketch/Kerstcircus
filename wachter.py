"""Houdt de officiele Carre-pagina in de gaten voor 25 en 26 december 2026.
Meldt via ntfy. Koopt niets zelf."""
import json, os, re, sys, urllib.request

URL = "https://carre.nl/voorstelling/wereldkerstcircus-2627"
DATUMS = ("2026-12-25", "2026-12-26")
VRIJ = ("instock", "limitedavailability")

def haal_html():
    if len(sys.argv) > 2 and sys.argv[1] == "--html":   # voor testen
        return open(sys.argv[2], encoding="utf-8").read()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pagina = b.new_page(locale="nl-NL")
        pagina.goto(URL, wait_until="domcontentloaded", timeout=60000)
        pagina.wait_for_timeout(8000)
        html = pagina.content()
        b.close()
        return html

def zoek(obj):
    if isinstance(obj, dict):
        if str(obj.get("startDate", "")).startswith(DATUMS):
            yield obj
        for v in obj.values():
            yield from zoek(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from zoek(v)

def voorstellingen(html):
    uit = {}
    for blok in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(blok)
        except ValueError:
            continue
        for ev in zoek(data):
            offers = ev.get("offers") or []
            offers = offers if isinstance(offers, list) else [offers]
            status = [str(o.get("availability", "?")).rsplit("/", 1)[-1] for o in offers]
            uit[ev["startDate"][8:10] + " dec " + ev["startDate"][11:16]] = status
    return uit

def meld(titel, tekst):
    print(titel, "-", tekst)
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        return
    req = urllib.request.Request(f"https://ntfy.sh/{topic}", data=tekst.encode(),
        headers={"Title": titel, "Priority": "urgent", "Click": URL})
    urllib.request.urlopen(req, timeout=30)

def main():
    if os.environ.get("TEST") == "true":
        meld("Testmelding", "De wachter kan je bereiken.")
    gevonden = voorstellingen(haal_html())
    if not gevonden:
        print("FOUT: geen gegevens voor 25 of 26 december gevonden; controleer de pagina.")
        sys.exit(1)
    print(gevonden)
    wensen = [w.strip() for w in os.environ.get("WENSEN", "").split(",") if w.strip()]
    onbekend = [w for w in wensen if w not in gevonden]
    if onbekend:
        print("FOUT: niet gevonden op de pagina:", ", ".join(onbekend))
    vrij = [t for t, s in sorted(gevonden.items())
            if (not wensen or t in wensen) and any(x.lower() in VRIJ for x in s)]
    if vrij:
        meld("Kerstcircus: kaarten!", "Mogelijk vrij: " + ", ".join(vrij) + ". Tik om te openen.")
    if onbekend:
        sys.exit(1)

if __name__ == "__main__":
    main()
