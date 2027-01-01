#!/usr/bin/env python3
"""Sammelt elektronische Partys der Schweiz von Eventfrog.

Läuft täglich als GitHub-Actions-Cronjob (.github/workflows/sammeln.yml)
und schreibt rohdaten/eventfrog-ch.json. Die Datei ist Rohmaterial für die
wöchentliche Claude-Aufgabe: Sie enthält alles, was Eventfrog in den
Party-Rubriken listet, und markiert mit "in_ausgabe", ob ein Event schon in
events.json steht.

Ablauf:
1. Die Listen der Rubriken seitenweise holen (gleiche Adresse wie der
   Knopf «Mehr Events anzeigen» auf eventfrog.ch), bis eine Seite leer ist.
2. Für jedes Event die Detailseite holen und die strukturierten Daten
   (schema.org/Event, JSON-LD) auslesen.
   Bekannte Events aus dem letzten Lauf werden nur neu geholt, wenn sie in
   den nächsten 14 Tagen stattfinden. Das schont Eventfrog und spart Zeit.
3. Mit events.json abgleichen und speichern.

Nur Python-Standardbibliothek, damit der Cronjob nichts installieren muss.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

BASIS = "https://eventfrog.ch"
RUBRIKEN = {
    "house-techno-partys": "House & Techno",
    "electronic-edm-partys": "Electronic & EDM",
    "trance-ambient-partys": "Trance & Ambient",
    "goa-partys": "Goa",
    "dubstep-dnb-partys": "Dubstep & Drum and Bass",
}
# Ordner der Rubrik in den Event-Links (/de/p/partys/<ordner>/…). Kennt Eventfrog eine
# Rubrik-Adresse nicht, kommt keine Fehlerseite, sondern die Liste ALLER Events
# (Kino, Yoga …). Darum zählen nur Links aus dem richtigen Ordner.
ORDNER = {
    "house-techno-partys": "house-techno",
    "electronic-edm-partys": "electronic-edm",
    "trance-ambient-partys": "trance-ambient",
    "goa-partys": "goa",
    "dubstep-dnb-partys": "dubstep-d-n-b",
}
PRO_SEITE = 48
MAX_SEITEN = 15          # Sicherung, falls die Liste nie leer wird
HORIZONT_TAGE = 125      # wie die Ausgabe: 3 Wochenenden + Ausblick 4 Monate
NEU_HOLEN_TAGE = 14      # bekannte Events so weit voraus jedes Mal auffrischen
PAUSE = 0.6              # Sekunden zwischen zwei Anfragen
ZH = ZoneInfo("Europe/Zurich")
USER_AGENT = "TechnoEventsBot/1.0 (+https://techno.howeverto.me)"

LD_RE = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.S)
LINK_RE = re.compile(r'href="(/de/p/[^"?#]+\.html)"')
EF_ID_RE = re.compile(r"(\d{16,20})")


# Motto/Dresscode: Die Beschreibung wird gekürzt gespeichert, der Hinweis steht oft weiter unten.
# Darum hier die Textstelle aus der ganzen Beschreibung holen, als Tipp für die Wochen-Aufgabe.
DRESS_RE = re.compile(r"dress\s?-?code|\bmotto\b|\boutfits?\b|verkleid|kostüm|schlafanzug|py[jd]ama|streetwear", re.I)


def dresscode_stelle(text: str) -> str:
    text = re.sub(r"\s+", " ", html.unescape(text or "")).strip()
    m = DRESS_RE.search(text)
    return text[max(0, m.start() - 60): m.end() + 240].strip() if m else ""


# ---------------------------------------------------------------- Netzwerk

# Festivals und Grossanlässe (Street Parade, Lake Parade, Planet Love …) – in der App eigene Kategorie
FESTIVAL_RE = re.compile(r"festival|parade|planet\s*love|time\s*warp|nature\s*one|awakenings", re.I)


def holen(url: str, versuche: int = 3) -> str:
    """Seite holen, bei Fehlern mit wachsender Pause neu versuchen."""
    for n in range(versuche):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": USER_AGENT,
                "Accept-Language": "de-CH,de;q=0.9",
            })
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except (urllib.error.URLError, TimeoutError) as e:
            if n == versuche - 1:
                raise
            print(f"  ! {url}: {e} – neuer Versuch", file=sys.stderr)
            time.sleep(3 * (n + 1))
    return ""


# ---------------------------------------------------------------- Parsen

def links_aus_liste(seite: str) -> list[str]:
    """Event-Links einer Listenseite, ohne Duplikate, in Seitenreihenfolge."""
    gesehen, links = set(), []
    for pfad in LINK_RE.findall(seite):
        if pfad not in gesehen:
            gesehen.add(pfad)
            links.append(BASIS + pfad)
    return links


def eventfrog_id(url: str) -> str:
    m = EF_ID_RE.search(url.rsplit("/", 1)[-1])
    return m.group(1) if m else ""


def _kurz(text: str, n: int = 400) -> str:
    text = re.sub(r"\s+", " ", html.unescape(text or "")).strip()
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def event_aus_detail(seite: str, url: str, rubrik: str) -> dict | None:
    """schema.org/Event aus einer Detailseite in unser Rohformat bringen."""
    ev = None
    for block in LD_RE.findall(seite):
        try:
            daten = json.loads(block)
        except json.JSONDecodeError:
            continue
        for d in daten if isinstance(daten, list) else [daten]:
            if isinstance(d, dict) and d.get("@type") == "Event":
                ev = d
                break
        if ev:
            break
    if not ev or not ev.get("startDate"):
        return None

    start = datetime.fromisoformat(ev["startDate"]).astimezone(ZH)
    ende = datetime.fromisoformat(ev["endDate"]).astimezone(ZH) if ev.get("endDate") else None
    ort = ev.get("location") or {}
    if isinstance(ort, list):
        ort = ort[0] if ort else {}
    adr = ort.get("address") or {}
    if isinstance(adr, str):
        adr = {"streetAddress": adr}
    geo = ort.get("geo") or {}
    ang = ev.get("offers") or {}
    if isinstance(ang, list):
        ang = ang[0] if ang else {}
    veranst = ev.get("organizer") or {}
    if isinstance(veranst, list):
        veranst = veranst[0] if veranst else {}
    bilder = ev.get("image") or []
    if isinstance(bilder, str):
        bilder = [bilder]

    def preis(wert):
        try:
            return float(wert)
        except (TypeError, ValueError):
            return None

    status = (ev.get("eventStatus") or "").rsplit("/", 1)[-1]
    verfuegbar = (ang.get("availability") or "").rsplit("/", 1)[-1]
    return {
        "ef_id": eventfrog_id(url),
        "name": _kurz(ev.get("name", ""), 160),
        "datum": start.strftime("%Y-%m-%d"),
        "start": start.strftime("%H:%M"),
        "ende": ende.strftime("%H:%M") if ende else "",
        "ende_datum": ende.strftime("%Y-%m-%d") if ende else "",
        "location": _kurz(ort.get("name", ""), 120),
        "adresse": _kurz(adr.get("streetAddress", ""), 120),
        "plz": str(adr.get("postalCode", "") or ""),
        "ort": _kurz(adr.get("addressLocality", ""), 80),
        "land": str(adr.get("addressCountry", "") or ""),
        "lat": geo.get("latitude"),
        "lon": geo.get("longitude"),
        "preis_min": preis(ang.get("lowPrice") or ang.get("price")),
        "preis_max": preis(ang.get("highPrice") or ang.get("price")),
        "waehrung": ang.get("priceCurrency", ""),
        "gratis": bool(ev.get("isAccessibleForFree")),
        "vorverkauf_ab": ang.get("validFrom", ""),
        "ausverkauft": verfuegbar == "SoldOut",
        "abgesagt": status in ("EventCancelled", "EventPostponed"),
        "veranstalter": _kurz(veranst.get("name", ""), 120),
        "rubrik": rubrik,
        # Festival-Hinweis für die Wochen-Aufgabe: Name sagt es, oder es dauert mehr als eine Nacht
        "festival": bool(FESTIVAL_RE.search(ev.get("name", "") or ""))
                    or bool(ende and (ende.date() - start.date()).days >= 2),
        "beschreibung": _kurz(ev.get("description", "")),
        "dresscode_stelle": dresscode_stelle(ev.get("description", "")),
        "bild": bilder[0] if bilder else "",
        "link": url,
    }


# ---------------------------------------------------------------- Abgleich

def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", text.lower())


def ausgabe_index(pfad: Path) -> tuple[set[str], set[tuple[str, str]], set[tuple[str, str]]]:
    """Eventfrog-IDs, (Datum, Club) und (Datum, Name) aus events.json."""
    ids, clubs, namen = set(), set(), set()
    if not pfad.exists():
        return ids, clubs, namen
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    for e in (daten.get("events") or []) + (daten.get("ausblick") or []):
        for feld in ("link", "tickets"):
            m = EF_ID_RE.search(e.get(feld) or "")
            if m:
                ids.add(m.group(1))
        if e.get("club"):
            clubs.add((e.get("datum", ""), _norm(e["club"])))
        if e.get("name"):
            namen.add((e.get("datum", ""), _norm(e["name"])))
    return ids, clubs, namen


def in_ausgabe(ev: dict, index) -> bool:
    ids, clubs, namen = index
    if ev.get("ef_id") and ev["ef_id"] in ids:
        return True
    loc, name = _norm(ev["location"]), _norm(ev["name"])
    for datum, club in clubs:
        if datum == ev["datum"] and club and loc and (club in loc or loc in club):
            return True
    for datum, n in namen:
        if datum == ev["datum"] and n and name and (n in name or name in n):
            return True
    return False


# ---------------------------------------------------------------- Ablauf

def sammeln(alt: dict[str, dict], heute: datetime, rubriken: dict[str, str],
            max_seiten: int) -> tuple[list[dict], dict]:
    bis = (heute + timedelta(days=HORIZONT_TAGE)).strftime("%Y-%m-%d")
    frisch_bis = (heute + timedelta(days=NEU_HOLEN_TAGE)).strftime("%Y-%m-%d")
    heute_s = heute.strftime("%Y-%m-%d")
    events: dict[str, dict] = {}
    stats = {"seiten": 0, "detail_geholt": 0, "aus_cache": 0, "fehler": 0}

    for slug, rubrik in rubriken.items():
        print(f"Rubrik {rubrik}")
        for seite_nr in range(1, max_seiten + 1):
            url = (f"{BASIS}/de/event-list/ch/{slug}.html"
                   f"?shop_recpage={seite_nr}&perPage={PRO_SEITE}")
            try:
                alle = links_aus_liste(holen(url))
                links = [l for l in alle if f"/{ORDNER[slug]}/" in l]
                if alle and not links and seite_nr == 1:
                    raise ValueError("Liste enthält keine Events dieser Rubrik – Adresse geändert?")
            except Exception as e:  # eine kaputte Rubrik stoppt die anderen nicht
                print(f"  ! Rubrik {rubrik}: {e}", file=sys.stderr)
                stats["fehler"] += 1
                # Bekannte Events behalten, sonst fehlen sie bis zum nächsten Lauf.
                for link, ev in alt.items():
                    if ev.get("rubrik") == rubrik and heute_s <= (ev["ende_datum"] or ev["datum"]):
                        events.setdefault(link, ev)
                break
            stats["seiten"] += 1
            time.sleep(PAUSE)
            if not links:
                break
            spaetestes = ""
            for link in links:
                if link in events:
                    continue
                vorher = alt.get(link)
                if vorher and vorher["datum"] > frisch_bis and "dresscode_stelle" in vorher:   # neues Feld einmal nachholen
                    ev = dict(vorher, rubrik=vorher.get("rubrik") or rubrik)
                    stats["aus_cache"] += 1
                else:
                    try:
                        ev = event_aus_detail(holen(link), link, rubrik)
                    except Exception as e:  # eine kaputte Seite stoppt nicht alles
                        print(f"  ! {link}: {e}", file=sys.stderr)
                        stats["fehler"] += 1
                        ev = None
                    stats["detail_geholt"] += 1
                    time.sleep(PAUSE)
                if not ev:
                    continue
                spaetestes = max(spaetestes, ev["datum"])
                if heute_s <= (ev["ende_datum"] or ev["datum"]) and ev["datum"] <= bis:
                    events[link] = ev
            print(f"  Seite {seite_nr}: {len(links)} Links, bis {spaetestes or '?'}")
            # Die Liste ist nach Datum sortiert: hinter dem Horizont aufhören.
            if spaetestes and spaetestes > bis:
                break

    liste = sorted(events.values(), key=lambda e: (e["datum"], e["start"], e["name"]))
    return liste, stats


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--ausgabe", default="rohdaten/eventfrog-ch.json")
    p.add_argument("--events", default="events.json")
    p.add_argument("--max-seiten", type=int, default=MAX_SEITEN)
    p.add_argument("--rubrik", action="append", help="nur diese Rubrik(en), z. B. house-techno-partys")
    args = p.parse_args()

    ziel = Path(args.ausgabe)
    alt = {}
    if ziel.exists():
        try:
            alt = {e["link"]: e for e in json.loads(ziel.read_text(encoding="utf-8"))["events"]}
        except (json.JSONDecodeError, KeyError):
            alt = {}

    rubriken = {k: v for k, v in RUBRIKEN.items() if not args.rubrik or k in args.rubrik}
    heute = datetime.now(ZH)
    events, stats = sammeln(alt, heute, rubriken, args.max_seiten)

    index = ausgabe_index(Path(args.events))
    alte_links = set(alt)
    for ev in events:
        ev["in_ausgabe"] = in_ausgabe(ev, index)
        ev["neu_seit_gestern"] = bool(alte_links) and ev["link"] not in alte_links

    if not events:
        # Lieber nichts schreiben als eine gute Datei mit einer leeren überschreiben.
        print("Keine Events gefunden – Datei bleibt unverändert.", file=sys.stderr)
        return 1

    ergebnis = {
        "stand": heute.strftime("%Y-%m-%d %H:%M"),
        "quelle": "eventfrog.ch – Rubriken: " + ", ".join(rubriken.values()),
        "anzahl": len(events),
        "nicht_in_ausgabe": sum(not e["in_ausgabe"] for e in events),
        "neu_seit_gestern": sum(e["neu_seit_gestern"] for e in events),
        "events": events,
    }
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(events)} Events gespeichert, {ergebnis['nicht_in_ausgabe']} nicht in events.json, "
          f"{ergebnis['neu_seit_gestern']} neu. Statistik: {stats}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
