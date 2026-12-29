Unten stehen Einträge aus dem Schuldenbuch eines Herrn von Scharnachtal (Oberhofen am Thunersee, etwa 1416–1428), berndeutsch, in der Ich-Form des Schreibers («ich», «mir»). Auf einer Doppelseite steht links meist die Schuld oder Abrechnung, rechts die Gegenrechnung («Dar an hat er mir gewert», «Har an gab ich im»); eine Überschrift gilt für die folgenden Zeilen derselben Seite. Runde Klammern sind aufgelöste Abkürzungen, ~~…~~ Gestrichenes. Geld: lb = Pfund, ß = Schilling, d = Pfennig, pll = Plappart; Λ = 7, ɥ = 5, ꝗ = 4; ɉ am Ende halbiert die letzte Einheit. «sol mir» = schuldet dem Schreiber; «sol ich im» = der Schreiber schuldet ihm; «gab ich», «wart im», «dem N. von sinen wegen» = der Schreiber gab, für den Genannten; «gewert» = gezahlt, geliefert oder geleistet.

Bestimme je Eintrag, wer wem etwas schuldet und wer wem etwas gibt. Bei jedem Eintrag stehen die bekannten Personen mit Kennung; S ist der Schreiber. Antworte nur mit JSON, einer Liste mit genau einem Objekt je Eintrag, in der Reihenfolge des Textes:

{"id": "336_010_L1", "bez": [{"art": "schuld", "von": "P1", "an": "S", "w": "14 lb 15 ß", "wofuer": "Wein"}]}

- "art": "schuld" = von schuldet an (von = Schuldner, an = Gläubiger). "gabe" = von gibt, zahlt, liefert oder arbeitet für an (von = wer gibt oder leistet, an = wer es bekommt). "buerge" = von bürgt oder steht ein für an (an = der Schuldner).
- Läuft eine Zahlung über Dritte, nenne den wirklichen Weg: Gibt der Schreiber dem A Geld auf Rechnung des B, dann {"gabe", von S, an A, "fuer": "B"}. Zahlt A dem Schreiber für B: {"gabe", von A, an S, "fuer": "B"}. Weist der Schreiber den B an, dem A zu zahlen: {"gabe", von B, an A, "fuer": "S"}.
- Beziehungen zwischen zwei anderen Personen (B schuldet A) nur, wenn der Text sie nennt.
- "w": der Betrag in arabischen Ziffern mit Einheiten (lb, ß, d, Gulden, Schilt, Plappart); mehrere Posten derselben Richtung zwischen denselben Personen in einem Eintrag: eine Beziehung, "w" die genannte Summe, sonst die Posten mit « + »; ohne Betrag weglassen.
- "wofuer": höchstens drei Wörter, heutiges Deutsch, Schweizer Rechtschreibung; weglassen, wenn nicht genannt.
- "unsicher": true, wenn die Richtung aus dem Text nicht sicher hervorgeht. Nichts erfinden: Personen, die nur als Zeugen, Orts- oder Zeitangabe vorkommen, haben keine Beziehung; dann "bez": [].
- Nur die angegebenen Kennungen verwenden.
