# Rohdaten

Automatisch gesammelte Events, **nicht** direkt in der App sichtbar.
Die wöchentliche Claude-Aufgabe nutzt sie als Grundlage für `events.json`.

| Datei | Quelle | Aktualisiert |
| --- | --- | --- |
| `eventfrog-ch.json` | eventfrog.ch, Rubriken House & Techno, Electronic & EDM, Trance & Ambient, Goa | täglich ~05:17 durch `.github/workflows/sammeln.yml` |

Felder pro Event: `name`, `datum`, `start`, `ende`, `location`, `adresse`, `plz`, `ort`, `lat`, `lon`,
`preis_min`/`preis_max`, `vorverkauf_ab`, `ausverkauft`, `abgesagt`, `veranstalter`, `rubrik`,
`beschreibung`, `link` sowie

- `in_ausgabe`: steht schon in `events.json` (gleiche Eventfrog-ID, oder gleiches Datum mit gleichem Club bzw. Namen)
- `neu_seit_gestern`: war beim letzten Lauf noch nicht dabei

Skript: `tools/sammeln_eventfrog.py` (nur Python-Standardbibliothek).
Von Hand testen: `python tools/sammeln_eventfrog.py --rubrik house-techno-partys --max-seiten 1`
