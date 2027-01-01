# 🎧 See You on the Floor

*Loud. Bass. Party. Let’s Go! – Electronic Dance Music Events* (bis v1.99.1: Techno Events)

Alle elektronischen Partys der Schweiz fürs Wochenende – mit Fahrzeit ab Beckenried (Auto & ÖV), Tickets mit Countdown, Tonight-Modus und Crew-Knöpfen für WhatsApp.

**App öffnen:** https://techno.howeverto.me/

## Dateien
| Datei | Inhalt |
| --- | --- |
| `index.html` | Die App (Design + Logik) |
| `events.json` | Events des Wochenendes + Ausblick (jeden Donnerstag automatisch aktualisiert) |
| `tickets.json` | Absichtlich leer (`[]`), **nicht löschen**: Das Widget der Android-App (bis 4.0.1) lädt die Datei und frischt sich nur auf, wenn sie da ist |
| `venues.json` | Cache: Koordinaten & Fahrzeiten der Locations |
| `manifest.webmanifest`, `sw.js`, `icon-*.png` | Macht die Seite als App installierbar |
| `EVENTPRUEFUNG.md`, `tools/pruefe_events.py` | Eventprüfung: Ablauf, Regeln, Protokoll und Skript, das Lücken in der Ausgabe findet |
| `rohdaten/` | Täglich gesammelte Roh-Events (z. B. Eventfrog), Grundlage für die Wochen-Aufgabe |
| `tools/sammeln_eventfrog.py`, `.github/workflows/sammeln.yml` | Täglicher Cronjob auf GitHub Actions, der die Rohdaten sammelt |
