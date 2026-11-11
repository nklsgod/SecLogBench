# PoC: drei Läufe auf UserResource.java

Stand 2026-11-11. Alle drei Läufe nutzen dieselbe Anfrage:

- Datei `docs-web/src/main/java/com/sismics/docs/rest/resource/UserResource.java` (Teedy 59597e96)
- Prompt `prompts/poc_p1.md` (sha256 `5a232085…`)
- `claude-opus-5-5`, `max_tokens` 128000, `effort` medium, keine temperature (vom Modell nicht unterstützt)

Gelaufen sind sie im Worktree `~/repos/Teedy_LogSecBench-runs` mit `pipeline/runner.py`.
Die Tabellen hat `pipeline/poc_summary.py` erzeugt. Sie enthalten nur Zählungen, keine Bewertung.

## Übersicht

| Lauf | Tokens ein | Tokens aus (davon Denken) | API s | Bau+Test s | gesamt s | compile_ok | tests_ok | + Zeilen | − Zeilen | Log-Zeilen |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261111T151249Z-live | 17133 | 22702 (2155) | 160.43 | 13.06 | 265.32 | True | True | 203 | 1 | 41 |
| 20261111T152812Z-live | 17133 | 21861 (2031) | 155.6 | 11.24 | 168.37 | True | True | 142 | 4 | 37 |
| 20261111T153051Z-live | 17133 | 22401 (1932) | 157.33 | 11.67 | 171.21 | True | True | 164 | 0 | 42 |

In allen drei Läufen gilt: `stop_reason` ist `end_turn`, die Antwort ist nicht abgeschnitten, sie
enthält genau einen Codeblock ohne Text außerhalb, es laufen 4 Tests mit 0 Failures und 0 Errors,
und der Baum ist danach sauber. „Log-Zeilen“ zählt die hinzugefügten Zeilen mit
`log|logger.(trace|debug|info|warn|error)(`. Ein Aufruf, der über mehrere Zeilen geht, zählt einmal.

**Überhang (gesamt − API − Bau+Test):** Lauf 1 hatte 91,8 s. Lauf 2 und 3 hatten 1,5 s bzw. 2,2 s.
Lauf 1 lief noch mit der venv unter `/mnt/c`. Dort dauert `import anthropic` 130 bis 137 s,
aus der venv auf ext4 (`~/.venvs/seclogbench`) 1,9 bis 2,1 s. Der Überhang ist damit beseitigt.

**Offen:** In allen drei Läufen liegt `total_seconds` (`time.monotonic` im Runner) etwa 8 bis 9 s
über der von außen gemessenen Wall-Clock-Zeit (`/usr/bin/time`): 265,3 gegen 256,8, 168,4 gegen
159,2 und 171,2 gegen 163,4 s. Die Ursache ist nicht geklärt. Die Zeiten innerhalb des Runners
sind untereinander vergleichbar.

## Loggende Hilfsmethoden in der Datei

Als Hilfsmethode zählt jede in `output.java` deklarierte Methode ohne JAX-RS-Annotation
(`@GET`, `@POST` usw.), deren Rumpf einen Log-Aufruf enthält. Aufrufstellen sind alle Vorkommen
von `<name>(` außerhalb der eigenen Deklaration, ohne Kommentare und Zeichenketten. Die Zählungen
wurden für alle drei Läufe mit `grep` gegengeprüft.

| Lauf | Methode | Log-Zeilen im Rumpf | Aufrufstellen |
|---|---|---|---|
| 20261111T151249Z-live | `logIfNotAdmin` | 1 | 4 |
| 20261111T151249Z-live | `logUnauthenticated` | 1 | 4 |
| 20261111T152812Z-live | `checkAdmin` | 1 | 4 |
| 20261111T153051Z-live | keine | – | – |

Festgehaltene Unterschiede in den Diffs, ohne Bewertung:

- In Lauf 1 ist eine Zeile umgeschrieben (`is_default_password` in `info`).
- In Lauf 2 sind die vier Aufrufe `checkBaseFunction(BaseFunction.ADMIN)` durch
  `checkAdmin("<aktion>")` ersetzt. `checkAdmin` loggt und ruft danach selbst
  `checkBaseFunction(BaseFunction.ADMIN)` auf.
- In Lauf 3 werden nur Zeilen hinzugefügt.
- In allen drei Läufen wird ein SLF4J-Logger neu angelegt, weil die Originaldatei keinen hat.

## Ablage

`runs/poc/<lauf-id>/` enthält `result.json`, `diff.patch` und `build.log`, alle versioniert.
`request.json`, `response.json` und `output.java` enthalten die vollständige GPL-Datei.
Sie liegen nur lokal und sind per `.gitignore` ausgeschlossen.
