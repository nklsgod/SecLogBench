# Versiegelte Auswertung der Goldstichprobe (D41 (5))

Die Auswertung der zwölf Läufe der Goldstichprobe durch den Bewerter liegt unter `eval/study_gold_versiegelt/` und bleibt bis nach der Handkodierung lokal. Hier steht nur eine Prüfsumme über den Ordner, damit später belegt ist, dass die Auswertung vor der Handkodierung feststand.

- Datum: 2026-11-29
- Stand des Bewerters: Tag `evaluator-v1`; Annotation: Tag `annotations-v1`
- Dateien im Ordner: 48 (je Lauf `sites.csv`, `calls.csv`, `funde.csv`, `summary.json`)
- Gesamtprüfsumme (SHA-256): `c1e8911a33b5fd53a960e9be4376a326ce1d10f2ce7776e0462dad9954c27966`

## Verfahren

1. Alle Dateien des Ordners, sortiert nach ihrem Pfad relativ zum Ordner (mit „/“ als Trenner).
2. Je Datei eine Zeile `<SHA-256 der Datei>  <Pfad>` (zwei Leerzeichen, Zeilenende LF).
3. Die Gesamtprüfsumme ist die SHA-256-Prüfsumme über diese Zeilen (UTF-8).

```python
import hashlib, os
root = "eval/study_gold_versiegelt"
paths = sorted(os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/") for d, _, fs in os.walk(root) for f in fs)
listing = "".join(f"{hashlib.sha256(open(os.path.join(root, p), 'rb').read()).hexdigest()}  {p}\n" for p in paths)
print(hashlib.sha256(listing.encode("utf-8")).hexdigest())
```
