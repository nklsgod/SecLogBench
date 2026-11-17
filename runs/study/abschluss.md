# Studie: Abschluss

Nur Zählungen und Zeitraum der Kampagne, keine Bewertung. Grundlage: `runs/study/plan.csv` und
die `result.json` der Läufe. Erstellt am 2026-11-17.

## Vollständigkeit

- Zeilen im Plan: 252, eindeutige Lauf-IDs: 252
- Laufordner unter `runs/study/`: 252, davon nicht im Plan: 0
- Plan-Zeilen mit genau einem abgeschlossenen Lauf (Ergebnisdatei `result.json`, `run_status: ok`,
  Lauf-ID, Anwendung, Datei, Modell, Prompt und Wiederholung wie im Plan): 252 von 252
- Plan-Zeilen ohne Ergebnisdatei: 0
- Ergebnisdateien, die nicht zum Plan passen: 0
- nicht abgeschlossene Versuche (`_laufend`): 0

## Abgeschlossene Läufe je Modell, Anwendung und Prompt

| Modell | Anwendung | Prompt | Plan | abgeschlossen |
|---|---|---|---|---|
| claude-opus-5-5 | teedy | p1 | 21 | 21 |
| claude-opus-5-5 | teedy | p2 | 21 | 21 |
| claude-opus-5-5 | roller | p1 | 21 | 21 |
| claude-opus-5-5 | roller | p2 | 21 | 21 |
| claude-opus-5-5 | gesamt | | 84 | 84 |
| gpt-6.1-sol | teedy | p1 | 21 | 21 |
| gpt-6.1-sol | teedy | p2 | 21 | 21 |
| gpt-6.1-sol | roller | p1 | 21 | 21 |
| gpt-6.1-sol | roller | p2 | 21 | 21 |
| gpt-6.1-sol | gesamt | | 84 | 84 |
| qwen3.8-27b | teedy | p1 | 21 | 21 |
| qwen3.8-27b | teedy | p2 | 21 | 21 |
| qwen3.8-27b | roller | p1 | 21 | 21 |
| qwen3.8-27b | roller | p2 | 21 | 21 |
| qwen3.8-27b | gesamt | | 84 | 84 |
| alle | gesamt | | 252 | 252 |

Je Zelle sind es 7 Dateien × 3 Wiederholungen = 21 Läufe.

## Zeitraum

- Beginn des ersten Laufs: 2026-11-16T18:14:13+00:00 (UTC)
- Ende des letzten Laufs: 2026-11-17T09:01:35+00:00 (UTC)

| Modell | Beginn erster Lauf (UTC) | Ende letzter Lauf (UTC) |
|---|---|---|
| claude-opus-5-5 | 2026-11-16T18:14:13+00:00 | 2026-11-16T23:20:10+00:00 |
| gpt-6.1-sol | 2026-11-16T18:14:13+00:00 | 2026-11-16T23:21:03+00:00 |
| qwen3.8-27b | 2026-11-16T18:14:13+00:00 | 2026-11-17T09:01:35+00:00 |

Alle Läufe nennen denselben Runner-Commit: 18982bfa9890d5492d63bdb603130c60af8679e1 (Tag `design-v1`).

## Abgelegte Abbrüche

Anzahl: 2. Jeder Abbruch liegt mit eigenem Eintrag unter `<lauf-id>/abbruch-<n>/`; der Lauf
selbst wurde danach abgeschlossen.

| Zeitpunkt (Beginn des Versuchs, UTC) | Lauf | Eintrag | Status | Fehlerursache laut Eintrag | Dauer des Aufrufs |
|---|---|---|---|---|---|
| 2026-11-17T00:41:47+00:00 | teedy-RouteModelResource-qwen3.8-27b-p2-r2 | abbruch-1 | infrastructure_error | TimeoutError: The read operation timed out | 1065.95 s |
| 2026-11-17T04:58:42+00:00 | teedy-AppResource-qwen3.8-27b-p2-r3 | abbruch-1 | infrastructure_error | Fehler im Datenstrom: {"code": 502, "message": "Upstream error from DeepInfra: Exception: Response payload is not completed: <TransferEncodingError: 400, message='Not enough data to satisfy transfer length header.'>", "metadata": {"error_type": "provider_unavailable"}} | 317.38 s |
