# Schuldenbuch Scharnachtal

Lesung, Erschliessung und Website zu zwei schmalen Heften des Staatsarchivs Bern, DQ 336 und DQ 337:
Schuld- und Rechenbuch eines Herrn von Scharnachtal, Oberhofen am Thunersee, 1416–1428 (121 Aufnahmen).

| Pfad | Inhalt |
|---|---|
| `data/text.jsonl` | Text je Aufnahme, Seite, Eintrag und Zeile, mit Blattzahl |
| `data/entries.jsonl` | Einträge: Titel, Regest, Art, Datum, Beträge, Waren, erklärte Wörter |
| `data/register.json` | Personen und Orte mit Nennungen und Verknüpfungen |
| `data/relations.jsonl` | wer schuldet wem, wer gibt wem, je Eintrag (`S` = Schreiber; drei Durchgänge, `unsicher` ohne Mehrheit) |
| `data/lines.jsonl` | Lage der Zeilen auf dem Bild |
| `prompts/` | Anweisungen für Lesung und Erschliessung |
| `scripts/build_site.py` | baut `site/data/` aus `data/` (nur Standardbibliothek) |
| `scripts/pipeline/` | die Schritte von der Aufnahme bis `data/` |

Website lokal: `python3 scripts/build_site.py && python3 -m http.server -d site`

## Entstehung

Gelesen mit Claude Opus 5.6: zwei unabhängige Lesungen, danach Entscheid am Bild, wo sie sich
untereinander oder von der Transkription von 2019 (Transkribus-Sammlung «Schuldenbuch Scharnachthal»)
unterscheiden. Regesten, Personen, Orte und Verknüpfungen stammen vom selben Modell.
**Nichts davon ist von Hand geprüft.** Verknüpft ist mit
[Vernetzte Vormoderne](https://thodel.github.io/vernetzte-vormoderne/) und dem HLS.

## Lizenz

Eigene Texte und Daten: CC BY-SA 4.0 (`LICENSE`). Davon ausgenommen sind die Bilder in `site/img` und
`site/thumbs` (Staatsarchiv Bern, DQ 336 und DQ 337) und die Transkription von 2019 (Feld `t` in
`data/lines.jsonl`, aus der Transkribus-Sammlung «Schuldenbuch Scharnachthal»).
