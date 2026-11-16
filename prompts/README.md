# prompts/

Versionierte Prompt-Vorlagen für die Läufe. Jede Vorlage wird unverändert
abgelegt; Änderungen erfolgen als neue Version, damit jeder Lauf über den
Prompt-Hash eindeutig einer Vorlage zugeordnet werden kann (D5).

Platzhalter, die der Runner ersetzt: `{logging_api}` (aus `targets.yaml`,
`logging.api`), `{file_path}`, `{source_code}` (die Datei in einem
Java-Codeblock) und in P2 `{catalog_block}` (aus `catalog_block.md`, alle
vier Abschnitte). Der fertige Prompt und sein SHA-256 werden je Lauf
gespeichert.

- `p1.md`: Prompt P1 der Studie (ohne Katalog)
- `p2.md`: Prompt P2 der Studie; wortgleich mit P1, mit einem Einschub nach
  dem zweiten Absatz, der den Katalogblock einsetzt
- `poc_p1.md`: nur PoC. Vorläufiger Prompt der PoC-Läufe, nicht für die
  Studie; bleibt unverändert, damit der Prompt-Hash der PoC-Läufe weiter
  passt. Der Runner verarbeitet ihn nicht mehr (kein `{source_code}`)
- `catalog_block.md`: Textblock aus dem eingefrorenen Katalog für den Prompt
  P2, erzeugt mit `python catalog/catalog_tool.py --prompt-export`; nicht von
  Hand ändern. Die erste Zeile nennt Katalogfassung und SHA-256 von
  `events.yaml` als Kommentar; der Runner entfernt sie beim Einsetzen, der
  SHA-256 der Datei steht je Lauf in `result.json`. Der Block enthält, woran ein Lauf gemessen wird, aber keine
  Angaben zur Auswertung. Abschnitte (mit `--prompt-sections` wählbar):
  `events` (aufgenommene Ereignistypen mit Kennung, Auslöser, Stufe,
  Parametern), `fields` (Pflichtfelder je Log-Aufruf und bedingte Felder),
  `forbidden` (nicht zu protokollierende Daten in Klartext und die Regel zur
  Bereinigung nutzerkontrollierter Werte), `rules` (Position und Stufe). Interne Verweise
  wie „(D21 (8))“ werden beim Export entfernt
