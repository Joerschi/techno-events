#!/usr/bin/env python3
"""Eventprüfung: sucht in den Ausgaben nach fehlenden oder unstimmigen Angaben.

Ändert nichts, zeigt nur eine Liste. Was danach von Hand zu tun ist, steht in
EVENTPRUEFUNG.md. Nur Python-Standardbibliothek.

  python3 tools/pruefe_events.py                   alle kommenden Events
  python3 tools/pruefe_events.py --bis 2027-01-03  nur bis zu diesem Datum
"""
import argparse
import datetime
import json
import pathlib
import re

ORDNER = pathlib.Path(__file__).resolve().parent.parent
DATEIEN = ("events.json", "events-muc.json", "events-rm.json")
TAGE = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")


def pruefe(ev):
    """Gibt (fehler, luecken) zurück. Fehler = falsch oder unbrauchbar."""
    fehler, luecken = [], []
    strasse = (ev.get("adresse") or "").split(",")[0]
    if not re.search(r"\d", strasse):
        fehler.append(f"Adresse ohne Hausnummer: «{ev.get('adresse', '')}»")
    if not ev.get("start"):
        fehler.append("keine Startzeit")
    if not ev.get("link"):
        fehler.append("kein Link")
    if ev.get("lat") is None or ev.get("lon") is None:
        fehler.append("keine Koordinaten")
    tag = TAGE[datetime.date.fromisoformat(ev["datum"]).weekday()]
    if ev.get("tag") != tag:
        fehler.append(f"Wochentag «{ev.get('tag')}» passt nicht, {ev['datum']} ist {tag}")
    if ev.get("ende") and ev.get("start") and ev["ende"] <= ev["start"] and not ev.get("ende_folgetag"):
        fehler.append("Ende liegt vor dem Start")
    for feld, text in (("alter", "Mindestalter"), ("lineup", "Line-up"), ("preis", "Preis"), ("ende", "Ende")):
        if not ev.get(feld):
            luecken.append(text)
    return fehler, luecken


def main():
    p = argparse.ArgumentParser(description="Events auf fehlende Angaben prüfen")
    p.add_argument("--ab", default=datetime.date.today().isoformat(), help="ab Datum (YYYY-MM-DD)")
    p.add_argument("--bis", default="9999-12-31", help="bis Datum (YYYY-MM-DD)")
    a = p.parse_args()
    for datei in DATEIEN:
        daten = json.loads((ORDNER / datei).read_text(encoding="utf-8"))
        events = [e for e in daten["events"] if a.ab <= e["datum"] <= a.bis]
        print(f"\n## {datei}: {len(events)} Events (Stand {daten.get('stand', '?')})")
        ids = [e["id"] for e in daten["events"]]
        for doppelt in sorted({i for i in ids if ids.count(i) > 1}):
            print(f"FEHLER  id doppelt: {doppelt}")
        for t in daten.get("top3", []):
            if t not in ids:
                print(f"FEHLER  Top 3 zeigt auf unbekannte id: {t}")
        for e in events:
            fehler, luecken = pruefe(e)
            kopf = f"{e['datum']} {e['name']} ({e['club']})"
            for f in fehler:
                print(f"FEHLER  {kopf}: {f}")
            if luecken:
                print(f"fehlt   {kopf}: {', '.join(luecken)}")


if __name__ == "__main__":
    main()
