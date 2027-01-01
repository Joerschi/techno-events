# Eventprüfung

Kurze Kontrolle der Ausgabe, nachdem sie am Donnerstag online gegangen ist und bevor die Leute losfahren.
Grund: Falsche Zeiten, Adressen oder ein fehlendes Mindestalter treffen echte Leute vor der Tür.

## Ablauf

1. `python3 tools/pruefe_events.py --bis <Sonntag>` ausführen. Das Skript ändert nichts.
   - **FEHLER** immer korrigieren.
   - **fehlt** ist oft normal, weil viele Quellen nichts angeben. Trotzdem nachschauen: zuerst Mindestalter, dann Line-up und Preis.
2. Die Top 3 mit der Event-Seite des Clubs vergleichen: Datum, Startzeit, Ort, Line-up, Mindestalter.
3. Fünf weitere Partys des Wochenendes stichprobenartig mit der Quelle vergleichen.
4. Neue Locations: Gibt es eine Adresse mit Strasse und Hausnummer?
5. Korrekturen als Pull Request vorschlagen. Online gehen sie erst nach dem OK von Joerschi.

## Regeln

- Nur eintragen, was eine Quelle ausdrücklich nennt. Nichts raten, im Zweifel leer lassen.
- Widersprechen sich Quellen, gilt die Seite des Clubs vor Portalen.
- `id` und `datum` nie ändern, daran hängen Favoriten und Crew-Zusagen.
- Korrigierte Adressen und Koordinaten auch in `venues.json` eintragen, sonst kommt der Fehler nächste Woche wieder.

## Protokoll

### 01.01.2027 (Ausgabe vom 31.12.2026)

Alle 158 Events auf Lücken geprüft, 6 der 10 Schweizer Partys vom 1. bis 3. Januar mit Quellen verglichen.
Datum, Startzeit und Club stimmten bei allen sechs.

| Party | Ergänzt | Quelle |
| --- | --- | --- |
| Kobosil, 1.1. | ab 20, Ende 06:00 | https://ra.co/events/2586992 |
| GameBoys, 2.1. | ab 23, CHF 15, Ende 05:00 | https://weekendly.ch/event/gameboys-all-players-welcome-02-01-2027 |
| Fly on Acid, 2.1. | Line-up | https://www.technoairlines.com/event/acid-town-supermarket-2026-11-06 |
| Kinker Loves Techno, 2.1. | Line-up | https://eventfrog.ch/de/p/partys/house-techno/kinker-loves-techno-muenchenstein-7541222608571744003.html |
| Schranz is Back, 9.1. | Zuchwilerstrasse 23, Koordinaten, Navi-Link | https://www.swissactivities.com/en-ch/events/solothurn/schranz-is-back/ |
| Umkippen, 16.1. | Sedelhof 2, Navi-Link | https://www.guidle.com/de/veranstaltungen/alternativ/emmenbruecke/rummelsnuff_AwMaCPW |

Geprüft und unverändert:
- Kobosil: Portale nennen MARCISM als Support, die Nordstern-Seite NHU und Megix. Die Club-Seite gilt.
- Fly on Acid: Der Link enthält ein Datum vom November, die Seite zeigt richtig den 2. Januar.
