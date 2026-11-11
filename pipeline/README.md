# pipeline/

Code für die Durchführung der Läufe: Datei an das Modell übergeben, Antwort
archivieren, Kompilierung und Tests ausführen, Ergebnis als Datensatz nach
`runs/` schreiben.

Die Läufe arbeiten nicht in einem Checkout im Repository, sondern in einem
eigenen git worktree neben dem Messbaum (ext4):
`~/repos/Teedy_LogSecBench-runs`, detached auf 59597e96 (v1.11). Der Messbaum
`~/repos/Teedy_LogSecBench` (D10) wird von den Läufen nicht berührt.

Inhalt:

- `ff3_taxonomy.yaml`: vorläufige Zuordnung der verbotenen Daten zur
  Taxonomie von Yuan et al., noch nicht gegen die Quelle geprüft
- `poc_notes.md`: Bau- und Testdauer Teedy für den PoC (Befehl, Zeiten je
  Lauf, Auffälligkeiten)
- `runner.py`: ein Lauf je Aufruf (`--dry-run` ohne Modellaufruf). Ablage
  unter `runs/poc/<lauf-id>/`
- `tests/`: Tests für das Entnehmen der Datei aus der Antwort
  (`~/.venvs/seclogbench/bin/python -m pytest pipeline/tests`)

Python-Umgebung: venv auf ext4 unter `~/.venvs/seclogbench`
(`python3 -m venv ~/.venvs/seclogbench && ~/.venvs/seclogbench/bin/pip install -r requirements.txt`).
Eine venv unter `/mnt/c` (NTFS) braucht allein für `import anthropic` rund 130 s
statt rund 2 s.
- `poc_summary.py`: Übersicht über die PoC-Läufe und loggende Hilfsmethoden
  (nur Zählungen)
- `poc_runs.md`: Ergebnis der drei PoC-Läufe auf `UserResource.java`
