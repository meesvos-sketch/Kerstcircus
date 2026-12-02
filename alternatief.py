"""Kijkt bij twee doorverkopers naar kaarten voor 25 en 26 december.
Meldt alleen als er iets nieuws is. Koopt niets."""
import json, os, re, sys
import wachter

GTS = "https://www.goticketshop.nl/wereldkerstcircus-tickets/"
TTS = "https://www.topticketshop.nl/wereldkerstcircus"
STAAT = "gezien.json"
AANTAL = 2

def laad(url):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        pagina = b.new_page(locale="nl-NL")
        antwoord = pagina.goto(url, wait_until="domcontentloaded", timeout=60000)
        if antwoord and antwoord.status >= 400:
            raise RuntimeError(f"site weigert of faalt (status {antwoord.status})")
        pagina.wait_for_timeout(8000)
        uit = pagina.content(), pagina.inner_text("body")
        b.close()
        return uit

def goticketshop(html, tekst):
    alle = {}
    for blok in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(blok)
        except ValueError:
            continue
        for dag in ("2026-12-25", "2026-12-26"):
            wachter.DATUMS = dag
            for ev in wachter.zoek(data):
                sleutel = f"{dag[8:]} dec {ev['startDate'][11:16]}"
                alle[sleutel] = "instock" in json.dumps(ev.get("offers", "")).lower()
    if not alle:
        raise RuntimeError("geen voorstellingen gelezen")
    return {k: "aantal onbekend" for k, vrij in alle.items() if vrij}

def topticketshop(html, tekst):
    kop = r"(\d{1,2})\s+december\s+2026\s+(\d{1,2}:\d{2})"
    delen = list(re.finditer(kop, tekst, re.I))
    if not delen:
        # Laat zien wat de bot kreeg, zodat het patroon aangepast kan worden
        i = max(tekst.lower().find("dec"), 0)
        print("--- DIAGNOSE start ---")
        print("Lengte:", len(tekst))
        print(tekst[:400])
        print("--- rond eerste 'dec' ---")
        print(tekst[max(i - 300, 0):i + 900])
        print("--- DIAGNOSE einde ---")
        raise RuntimeError("geen voorstellingen gelezen")
    uit = {}
    for i, m in enumerate(delen):
        eind = delen[i + 1].start() if i + 1 < len(delen) else m.end() + 300
        n = re.search(r"Nog\s+(\d+)\s+beschikbaar", tekst[m.end():eind], re.I)
        if m[1] in ("25", "26") and n and int(n[1]) >= AANTAL:
            uit[f"{m[1]} dec {m[2]}"] = f"{n[1]} beschikbaar"
    return uit

def main():
    wensen = [w.strip() for w in os.environ.get("WENSEN", "").split(",") if w.strip()]
    try:
        with open(STAAT) as f:
            gezien = json.load(f)
    except (OSError, ValueError):
        gezien = {}
    fout = False
    for naam, url, lees in (("GoTicketShop", GTS, goticketshop), ("TopTicketShop", TTS, topticketshop)):
        try:
            gevonden = lees(*laad(url))
        except Exception as e:
            print(f"FOUT {naam}: {e}")
            fout = True
            continue
        gevonden = {k: v for k, v in gevonden.items() if not wensen or k in wensen}
        print(naam, gevonden)
        nieuw = sorted(set(gevonden) - set(gezien.get(naam, [])))
        if nieuw:
            tekst = "; ".join(f"{k} ({gevonden[k]})" for k in nieuw)
            wachter.URL = url   # tik op de melding opent deze site
            wachter.meld(f"Doorverkoop {naam}", tekst + ". Let op: vaak duurder dan Carre.")
        gezien[naam] = sorted(gevonden)
    with open(STAAT, "w") as f:
        json.dump(gezien, f)
    sys.exit(1 if fout else 0)

if __name__ == "__main__":
    main()
