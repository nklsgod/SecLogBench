# annotations/

Soll-Zustand je Anwendung: an welchen Stellen im unveränderten Quellcode ein
Ereignis aus dem Katalog (`catalog/events.yaml`) protokolliert werden muss.
Eine Datei je Anwendung (`teedy.yaml`, `roller.yaml`). Der Katalog selbst ist
anwendungsunabhängig; Codeanker stehen ausschließlich hier.

Format: siehe `schema.md`. Prüfung: `python annotations/annotation_tool.py --check`.

## Kandidatenliste (keine Soll-Stellen)

`candidates.py` durchsucht die Messbäume (nur lesend) mit festen Suchmustern
und schreibt `candidates_<app>.csv` (eine Zeile je Codezeile und Muster) sowie
`candidates_<app>_files.csv` (Kandidaten je Ereignistyp und Zeilenzahl je Datei).
Die Einträge sind **Kandidaten**: Treffer von Suchmustern, keine Soll-Stellen
und keine Aussage über die Anwendbarkeit eines Ereignistyps. Methode, Schicht
und Unterart (anon/perm) sind Näherungen bzw. Vorschläge. Import- und
package-Zeilen sowie Kommentare werden nicht gewertet.

```
python annotations/candidates.py          # beide Anwendungen
python annotations/candidates.py teedy
```
