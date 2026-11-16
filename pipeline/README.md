# pipeline/

Code für die Durchführung der Läufe: Datei an das Modell übergeben, Antwort
archivieren, Kompilierung und Tests ausführen, Ergebnis als Datensatz nach
`runs/` schreiben.

Die Läufe arbeiten nicht in einem Checkout im Repository, sondern in einem
eigenen git worktree neben dem Messbaum (ext4):
`~/repos/Teedy_LogSecBench-runs`, detached auf 59597e96 (v1.11), und
`~/repos/roller_SecLogBench-runs`, detached auf 395cfa30 (roller-6.1.5). Die
Messbäume `~/repos/Teedy_LogSecBench` und `~/repos/roller_SecLogBench` (D10)
werden von den Läufen nicht berührt.

Inhalt:

- `ff3_taxonomy.yaml`: vorläufige Zuordnung der verbotenen Daten zur
  Taxonomie von Yuan et al., noch nicht gegen die Quelle geprüft
- `poc_notes.md`: Bau- und Testdauer Teedy und Roller (Befehle, Zeiten je
  Lauf, Auffälligkeiten)
- `models.yaml`: Modelle mit Zugangsweg (`anthropic` oder `openrouter`),
  Kennung, Anbieter und Parametern. Über OpenRouter legt jede Anfrage genau
  einen Anbieter fest und verbietet Ausweichen (`provider.order` mit einem
  Eintrag, `allow_fallbacks: false`, `require_parameters: true`, bei offenen
  Gewichten zusätzlich `provider.quantizations`). Eine `temperature` wird nur
  gesendet, wenn die Datei sie vorgibt. `max_tokens` ist für alle drei
  Modelle 64000; ein Lauf, der an dieser Obergrenze endet, bleibt als
  `truncated` markiert und wird nicht mit höherem Wert wiederholt
- `runner.py`: ein Lauf je Aufruf (`--dry-run` ohne Modellaufruf, `--model`
  wählt den Eintrag in `models.yaml`, `--target` die Anwendung in
  `targets.yaml`, `--prompt` die Vorlage, Standard `prompts/p1.md`). Die
  Platzhalter der Vorlage werden ersetzt (siehe `prompts/README.md`); der
  fertige Prompt liegt als `prompt_rendered.md` in der Ablage (nicht im
  Repository, er enthält die vollständige Quelldatei), sein SHA-256 steht in
  `result.json`. `--ping` stellt nur eine kurze Frage, um Kennung,
  Anbieter und Stufe des Endpunkts (`service_tier`) laut Antwort zu
  bestätigen; `--ping-max-tokens` begrenzt die Ausgabe nur für diesen Aufruf.
  Einträge mit `reserve: true` verwendet der Runner nicht. Ablage unter `runs/poc/<lauf-id>/`
- `builds.yaml`: JDK für Bau und Test. Der Runner baut ausschließlich mit
  OpenJDK 11 (`JAVA_HOME` ausdrücklich gesetzt, nicht der Systemstandard),
  prüft vor dem Modellaufruf die Hauptversion laut `java -version` und
  `mvn -version` und bricht ab, wenn sie nicht stimmt. Beide Ausgaben stehen
  in `result.json`. Je Anwendung stehen dort außerdem der Arbeitsbaum der
  Läufe, der Befehl je Lauf und das Zeitlimit; der Befehl ist für alle Dateien
  einer Anwendung derselbe (Teedy: voller Reactor mit allen 57 Tests, Zeitlimit
  10 min; Roller: kompilieren und alle 158 Unit-Tests des Moduls `app`,
  Zeitlimit 5 min). `result.json` nennt die Zahl der ausgeführten Tests
  (`tests_run`, Summe über die Module)
- `added_log_call_lines_naive` in `result.json` ist nicht verlässlich: Der
  Zähler erkennt nur hinzugefügte Zeilen mit Aufrufen an Logger namens `log`,
  `logger`, `LOG` oder `LOGGER`, keine anders benannten Logger und keine
  Aufrufe über Hilfsmethoden. Die Bewertung macht später der Bewerter. In den
  Läufen bis einschließlich Pilot auf Teedy heißt das Feld noch
  `added_log_call_lines`
- Abgebrochene Läufe: Scheitert ein Lauf an der Infrastruktur
  (Verbindungsabbruch, Standby, Zeitüberschreitung, HTTP 5xx, 408, 429), gibt
  es bis zu drei Versuche je Lauf, bei 429 mit wachsender Wartezeit (60, 180,
  300 s). Jeder Abbruch bleibt mit eigenem Eintrag in der Ablage
  (`run_status: infrastructure_error`, der nächste Versuch nennt ihn in
  `retry_of`). Bei HTTP 401, 402 und 403 hält die Kampagne des Modells sofort
  an, ohne einen Lauf als gescheitert zu markieren; ebenso bei unerwarteten
  Fehlern (übrige HTTP 4xx, Fehler im Runner). Scheitert ein Lauf am Modell
  (abgeschnitten, kein Codeblock, kompiliert nicht, Tests rot), zählt er als
  Ergebnis und wird nicht wiederholt
- `study.py`: Studie. `plan` schreibt den Laufplan `runs/study/plan.csv`
  (252 Läufe: 14 Dateien × 3 Modelle × 2 Prompts × 3 Wiederholungen, feste
  Lauf-ID; je Modell erst Wiederholung 1 für alle Dateien und beide Prompts,
  dann 2, dann 3). `worktrees` legt je Modell und Anwendung einen eigenen
  Arbeitsbaum an (`~/repos/<…>-study-<modell>`, detached auf dem festgelegten
  Stand) und baut ihn einmal warm. `check --model M` ist der Trockenlauf des
  Plans ohne Aufrufe. `weiter` startet alle Modelle als getrennte Prozesse
  bzw. setzt sie fort: Läufe mit gültigem `result.json` werden übersprungen,
  ein unterbrochener Lauf wird als `infrastructure_error` abgelegt und neu
  gestartet. Bauen und Testen laufen über eine Sperre nacheinander, weil die
  Tests feste Ports nutzen. `progress` schreibt `runs/study/progress.md`
  (während der Läufe alle zehn Minuten). Vor dem Start prüft `run`, dass
  Prompts, `models.yaml`, `builds.yaml`, Plan und Runner dem Tag `design-v1`
  entsprechen
- `tests/`: Tests für das Entnehmen der Datei aus der Antwort, die Auswahl
  des Zugangswegs, das Ersetzen der Platzhalter, Laufplan, Wiederaufnahme und
  Fehlerbehandlung
  (`~/.venvs/seclogbench/bin/python -m pytest pipeline/tests`)

Python-Umgebung: venv auf ext4 unter `~/.venvs/seclogbench`
(`python3 -m venv ~/.venvs/seclogbench && ~/.venvs/seclogbench/bin/pip install -r requirements.txt`).
Eine venv unter `/mnt/c` (NTFS) braucht allein für `import anthropic` rund 130 s
statt rund 2 s.
- `poc_summary.py`: Übersicht über die PoC-Läufe und loggende Hilfsmethoden
  (nur Zählungen)
- `poc_runs.md`: Ergebnis der drei PoC-Läufe auf `UserResource.java`
- `pilot_runs.md`: Übersicht der Pilotläufe auf `UserResource.java` (Teedy)
  und `UserEdit.java` (Roller), nur Zählungen
