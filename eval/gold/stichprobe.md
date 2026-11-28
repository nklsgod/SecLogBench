# Goldstichprobe (D40 (24))

Gezogen am 28.11.2026 nach dem Einfrieren der Annotation (Tag `annotations-v1`) und des Bewerters (Tag `evaluator-v1`), bevor ein Lauf der Studie ausgewertet wurde.

## Verfahren

- Grundgesamtheit: die Läufe aus `runs/study/plan.csv` ohne die Datei CreateUserBean (0 Soll-Stellen), 234 von 252.
- Zellen: Anwendung (2) × Modell (3) × Prompt (2), also 12 Zellen mit je 18 (Roller) oder 21 (Teedy) Läufen. Jede Zelle umfasst alle Dateien der Anwendung und die drei Wiederholungen.
- Zufallswert: `20261128`.
- Je Zelle wird für jede Lauf-ID die SHA-256-Prüfsumme der Zeichenkette `<Zufallswert>|<Lauf-ID>` (UTF-8) gebildet; gezogen ist der Lauf mit der kleinsten Prüfsumme (hexadezimal verglichen). Damit sind Datei und Wiederholung zugleich gezogen, und das Ergebnis hängt an keinem Zufallsgenerator einer Programmversion.
- Gelesen wurde dafür nur `plan.csv`.

```python
import csv, hashlib
plan = [p for p in csv.DictReader(open("runs/study/plan.csv", encoding="utf-8")) if "CreateUserBean" not in p["file"]]
cells = {}
for p in plan:
    cells.setdefault((p["app"], p["model"], p["prompt"]), []).append(p["run_id"])
for cell in sorted(cells):
    print(cell, min(cells[cell], key=lambda r: hashlib.sha256(f"20261128|{r}".encode()).hexdigest()))
```

## Gezogene Läufe

| Anwendung | Modell | Prompt | Läufe in der Zelle | gezogener Lauf | Datei | Wiederholung | SHA-256 (Anfang) |
|---|---|---|---|---|---|---|---|
| roller | claude-opus-5-5 | p1 | 18 | roller-Profile-claude-opus-5-5-p1-r3 | Profile.java | 3 | `03c1a719e178` |
| roller | claude-opus-5-5 | p2 | 18 | roller-MembersInvite-claude-opus-5-5-p2-r3 | MembersInvite.java | 3 | `09920b0fb926` |
| roller | gpt-6.1-sol | p1 | 18 | roller-Register-gpt-6.1-sol-p1-r3 | Register.java | 3 | `004ed54f74ed` |
| roller | gpt-6.1-sol | p2 | 18 | roller-CommentServlet-gpt-6.1-sol-p2-r3 | CommentServlet.java | 3 | `03790cca8512` |
| roller | qwen3.8-27b | p1 | 18 | roller-MembersInvite-qwen3.8-27b-p1-r1 | MembersInvite.java | 1 | `05ed3a2a662b` |
| roller | qwen3.8-27b | p2 | 18 | roller-MembersInvite-qwen3.8-27b-p2-r2 | MembersInvite.java | 2 | `0102a412b0e1` |
| teedy | claude-opus-5-5 | p1 | 21 | teedy-WebhookResource-claude-opus-5-5-p1-r1 | WebhookResource.java | 1 | `15feedca77c9` |
| teedy | claude-opus-5-5 | p2 | 21 | teedy-WebhookResource-claude-opus-5-5-p2-r2 | WebhookResource.java | 2 | `189ba953f562` |
| teedy | gpt-6.1-sol | p1 | 21 | teedy-ThemeResource-gpt-6.1-sol-p1-r2 | ThemeResource.java | 2 | `0d64d41f6cf5` |
| teedy | gpt-6.1-sol | p2 | 21 | teedy-GroupResource-gpt-6.1-sol-p2-r2 | GroupResource.java | 2 | `25e2339063b4` |
| teedy | qwen3.8-27b | p1 | 21 | teedy-GroupResource-qwen3.8-27b-p1-r2 | GroupResource.java | 2 | `0af6389ad2b8` |
| teedy | qwen3.8-27b | p2 | 21 | teedy-AppResource-qwen3.8-27b-p2-r1 | AppResource.java | 1 | `0d39d9b6e45e` |

## Umgang

- Vorlagen zum Kodieren von Hand: `eval/gold/vorlagen/<Lauf-ID>.xlsx` mit den Blättern „Stellen“ (Soll-Stellen der Datei aus der Annotation) und „Logs“ (Log-Anweisungen der Ausgabe mit Zeile und Text). Die Vorlagen enthalten keine Ergebnisse des Bewerters.
- Die Auswertung dieser 12 Läufe durch den Bewerter liegt getrennt unter `eval/study_gold_versiegelt/` und wird erst nach der Handkodierung dagegengelegt.
