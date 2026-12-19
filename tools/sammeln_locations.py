#!/usr/bin/env python3
"""Scannt die Programme der Locations aus neue-locations.json.

Für jede Location mit Feld "web" (Ticketshop oder Programmseite) holt das
Skript die Seite, sucht Links auf einzelne Events (Pfad mit /event/ oder
/events/) und liest dort die strukturierten Daten (schema.org/Event).
Das klappt z. B. bei allen Vivenu-Ticketshops (Printhouse München).

Ergebnis: rohdaten/locations.json, pro Event mit "in_ausgabe" bezogen auf
die Datei der Region (ch → events.json, muc → events-muc.json, rm → events-rm.json).

Läuft zusammen mit sammeln_eventfrog.py im täglichen Cronjob.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sammeln_eventfrog import (  # noqa: E402
    PAUSE, ZH, ausgabe_index, event_aus_detail, holen, in_ausgabe,
)

REGION_DATEI = {"ch": "events.json", "muc": "events-muc.json", "rm": "events-rm.json"}
EVENT_LINK_RE = re.compile(r'href="([^"#?]*/events?/[^"#?]+)"')
MAX_EVENTS_PRO_LOCATION = 40

LINEUP_START_RE = re.compile(r"<p>\s*(?:<strong>)?\s*line[\s-]?up", re.I)
P_RE = re.compile(r"<p[^>]*>(.*?)</p>", re.S)
TAG_RE = re.compile(r"<[^>]+>")
KEIN_ACT_RE = re.compile(r"line[\s-]?up|to be announced|^tba$|^more\b|^und mehr|^and more", re.I)


def _schoen(name: str) -> str:
    """'LEN FAKI' → 'Len Faki', 'DJ DUSTIN' → 'DJ Dustin'; gemischte Schreibweise bleibt."""
    if name != name.upper():
        return name
    return " ".join(w if len(w) <= 2 else w.title() for w in name.split())


def _n(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def lineup_aus_html(seite: str, ohne: tuple[str, ...] = ()) -> list[str]:
    """Acts aus einem Absatz-Block «Line Up …» (eine Zeile pro Act).

    ohne: Namen von Location/Floors, die als Zwischenüberschrift vorkommen.
    """
    ohne_n = {_n(x) for x in ohne if x}
    m = LINEUP_START_RE.search(seite)
    if not m:
        return []
    block = seite[m.start(): seite.find("</div>", m.start())]
    acts = []
    for roh in P_RE.findall(block):
        text = re.sub(r"\s+", " ", html.unescape(TAG_RE.sub("", roh))).strip()
        if not text or text.endswith(":") or KEIN_ACT_RE.search(text):
            continue
        if any(_n(text) and _n(text) in o for o in ohne_n):
            continue
        text = _schoen(text)
        if text not in acts:
            acts.append(text)
    return acts[:30]


def event_links(seite: str, basis: str) -> list[str]:
    host = urlparse(basis).netloc
    links = []
    for pfad in EVENT_LINK_RE.findall(seite):
        url = urljoin(basis, html.unescape(pfad))
        if urlparse(url).netloc == host and url not in links:
            links.append(url)
    return links[:MAX_EVENTS_PRO_LOCATION]


def location_scannen(loc: dict, heute_s: str) -> list[dict]:
    web = loc["web"]
    seite = holen(web)
    time.sleep(PAUSE)
    events = []
    for link in event_links(seite, web):
        try:
            detail = holen(link)
        except Exception as e:
            print(f"  ! {link}: {e}", file=sys.stderr)
            continue
        time.sleep(PAUSE)
        ev = event_aus_detail(detail, link, "Location-Programm")
        if not ev or (ev["ende_datum"] or ev["datum"]) < heute_s:
            continue
        ev.pop("ef_id", None)
        ev["name"] = ev["name"].strip()
        ev["lineup"] = lineup_aus_html(detail, (loc["name"], ev["location"]))
        ev["location_liste"] = loc["name"]
        ev["region"] = loc.get("region", "")
        events.append(ev)
    return events


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--locations", default="neue-locations.json")
    p.add_argument("--ausgabe", default="rohdaten/locations.json")
    args = p.parse_args()

    locations = json.loads(Path(args.locations).read_text(encoding="utf-8"))
    heute = datetime.now(ZH)
    heute_s = heute.strftime("%Y-%m-%d")
    alle, fehler = [], []
    for loc in locations:
        if not loc.get("web"):
            continue
        print(f"Location {loc['name']} ({loc.get('stadt', '')})")
        try:
            evs = location_scannen(loc, heute_s)
        except Exception as e:
            print(f"  ! {e}", file=sys.stderr)
            fehler.append(loc["name"])
            continue
        index = ausgabe_index(Path(REGION_DATEI.get(loc.get("region", ""), "events.json")))
        for ev in evs:
            ev["in_ausgabe"] = in_ausgabe(ev, index)
        print(f"  {len(evs)} Events, {sum(not e['in_ausgabe'] for e in evs)} nicht in der Ausgabe")
        alle.extend(evs)

    ziel = Path(args.ausgabe)
    if not alle and fehler:
        print("Nur Fehler – Datei bleibt unverändert.", file=sys.stderr)
        return 1
    alle.sort(key=lambda e: (e["datum"], e["start"], e["name"]))
    ergebnis = {
        "stand": heute.strftime("%Y-%m-%d %H:%M"),
        "quelle": "Programme der Locations aus neue-locations.json",
        "anzahl": len(alle),
        "nicht_in_ausgabe": sum(not e["in_ausgabe"] for e in alle),
        "fehler": fehler,
        "events": alle,
    }
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(alle)} Events gespeichert.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
