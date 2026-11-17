# Studie: Fortschritt

Stand 2026-11-17T09:08:47+00:00 (UTC). Nur Zählungen, keine Bewertung.

| Modell | Zustand | fertig | offen | Abbrüche (abgelegt) | Kosten USD | geschätzte Restzeit |
|---|---|---|---|---|---|---|
| claude-opus-5-5 | fertig | 84 / 84 | 0 | 0 | nicht angegeben; rechnerisch 17.37 | – |
| gpt-6.1-sol | fertig | 84 / 84 | 0 | 0 | 4.89 (laut Anbieter) | – |
| qwen3.8-27b | fertig | 84 / 84 | 0 | 2 | 3.92 (laut Anbieter) | – |

Ergebnisse der fertigen Läufe (Modellfehler zählen als Ergebnis):

- claude-opus-5-5: abgeschnitten 0, kein Codeblock 0, kompiliert nicht 2, Tests rot 0, Zeitlimit beim Bau 0
- gpt-6.1-sol: abgeschnitten 0, kein Codeblock 0, kompiliert nicht 3, Tests rot 0, Zeitlimit beim Bau 0
- qwen3.8-27b: abgeschnitten 1, kein Codeblock 0, kompiliert nicht 20, Tests rot 0, Zeitlimit beim Bau 0

Die Restzeit rechnet je Modell mit der mittleren Dauer seiner fertigen Läufe je Anwendung. Fortsetzen nach einer Unterbrechung: `python pipeline/study.py weiter`.
