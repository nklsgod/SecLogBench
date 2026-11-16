# runs/

Ein JSON-Datensatz je Lauf (D5), z. B. mit run_id, timestamp_utc, model_id,
prompt_hash, commit_hash, file_hash vor/nach, parse_ok, compile_ok, tests.

`runs/raw/` enthält die unveränderten Rohantworten der Modelle. Sie enthalten
vollständige Quelldateien der Zielanwendungen (Teedy: GPL-2.0) und werden
deshalb nicht versioniert, sondern nur lokal archiviert.

`runs/poc/` und `runs/pilot/` enthalten je Lauf `result.json`, `diff.patch`
und `build.log`. Anfrage, Rohantwort, entnommene Datei und fertiger Prompt
liegen nur lokal, weil sie die vollständige Quelldatei enthalten.

`runs/study/` enthält den Laufplan `plan.csv`, den Fortschritt `progress.md`
und je Lauf einen Ordner mit der festen Lauf-ID. Abgebrochene Versuche liegen
darin unter `abbruch-<n>/`.
