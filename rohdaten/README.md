# Rohdaten

Automatisch gesammelte Events, **nicht** direkt in der App sichtbar.
Die wöchentliche Claude-Aufgabe nutzt sie als Grundlage für `events.json`.

| Datei | Quelle | Aktualisiert |
| --- | --- | --- |
| `eventfrog-ch.json` | eventfrog.ch, Rubriken House & Techno, Electronic & EDM, Trance & Ambient, Goa, Dubstep & Drum and Bass | täglich ~05:17 durch `.github/workflows/sammeln.yml` |
| `locations.json` | Programme der Locations aus `neue-locations.json` (Feld `web`, z. B. Vivenu-Ticketshop von Printhouse München), mit `lineup` | täglich, gleicher Cronjob |

Felder pro Event: `name`, `datum`, `start`, `ende`, `location`, `adresse`, `plz`, `ort`, `lat`, `lon`,
`preis_min`/`preis_max`, `vorverkauf_ab`, `ausverkauft`, `abgesagt`, `veranstalter`, `rubrik`,
`beschreibung`, `dresscode_stelle` (Textstelle zu Motto oder Dresscode, sonst leer), `link` sowie

- `in_ausgabe`: steht schon in `events.json` (gleiche Eventfrog-ID, oder gleiches Datum mit gleichem Club bzw. Namen)
- `neu_seit_gestern`: war beim letzten Lauf noch nicht dabei

Skripte: `tools/sammeln_eventfrog.py` und `tools/sammeln_locations.py` (nur Python-Standardbibliothek).
Neue Location mit Ticketshop: in `neue-locations.json` eintragen, Feld `web` = Shop-Adresse. Der Scanner nimmt sie ab dem nächsten Lauf mit, sofern die Event-Seiten schema.org/Event-Daten haben (Vivenu, Eventfrog, viele andere Shops).
Von Hand testen: `python tools/sammeln_eventfrog.py --rubrik house-techno-partys --max-seiten 1`
