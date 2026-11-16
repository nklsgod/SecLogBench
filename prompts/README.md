# prompts/

Versionierte Prompt-Vorlagen für die Läufe. Jede Vorlage wird unverändert
abgelegt; Änderungen erfolgen als neue Version, damit jeder Lauf über den
Prompt-Hash eindeutig einer Vorlage zugeordnet werden kann (D5).

- `poc_p1.md`: vorläufiger Prompt, nur für den PoC
- `catalog_block.md`: Textblock aus dem eingefrorenen Katalog für den Prompt
  P2, erzeugt mit `python catalog/catalog_tool.py --prompt-export`; nicht von
  Hand ändern. Die erste Zeile nennt Katalogfassung und SHA-256 von
  `events.yaml`. Abschnitte (mit `--prompt-sections` wählbar): `events`
  (aufgenommene Ereignistypen mit Kennung, Auslöser, Stufe), `fields`
  (Pflichtfelder je Log-Aufruf), `forbidden` (verbotene Daten;
  `--prompt-forbidden-check` ergänzt die Spalte Prüfung). Interne Verweise
  wie „(D21 (8))“ werden beim Export entfernt
