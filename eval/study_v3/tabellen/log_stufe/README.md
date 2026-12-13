# Prüfung der Log-Stufe: 92 mögliche Fehlbewertungen und zehn regelkonforme Mängel

Stand: 2026-12-13. Einzelnachweis zu den Treffern mit dem Mangel `stufe_zu_niedrig`, bei denen die Hilfsmethode nach Lesart des Bewerters mit mehreren Stufen loggt. Die Liste ist eine **Zusatzprüfung**: Der Bewerter (Fassung 3), die Regeln, die Ergebnisse je Lauf und alle berichteten Zahlen bleiben unverändert. Die Stoppregel (zweiter Nachtrag zu D42 (i)) gilt weiter.

## Datei

`log_stufe_faelle.csv`: eine Zeile je Fall (Lauf × Soll-Stelle), 102 Zeilen. Mehrere Werte in einem Feld sind mit `;` getrennt.

| Spalte | Inhalt |
|---|---|
| `nr` | laufende Nummer, 1 bis 92 mögliche Fehlbewertungen, 93 bis 102 regelkonforme Mängel |
| `lauf`, `anwendung`, `modell`, `prompt`, `wiederholung`, `quelldatei` | Kennung wie in `runs/study/plan.csv` |
| `soll_stelle`, `ereignistyp`, `methode` | Kennung, geforderter Ereignistyp und Methode aus `sites.csv` |
| `zeile_aufruf` | Zeile in `runs/study/<lauf>/output.java`, in der die betroffene Hilfsmethode aufgerufen wird |
| `zeile_log_anweisung` | Zeile der Log-Anweisung, die dieser Aufruf erreicht |
| `stufe_gefordert_katalog`, `stufe_gefordert_java` | Stufe in `catalog/events.yaml` und ihre Entsprechung in Java (`CRITICAL` entspricht `ERROR`, D21 (3)) |
| `stufe_bewerter` | niedrigste Stufe, die der Bewerter an der Stelle erkennt; sie entscheidet über den Mangel |
| `stufe_quellcode` | Stufe, mit der der Aufruf in `zeile_aufruf` laut Quellcode loggt; `+` heißt, dass ein Aufruf mehrere Meldungen mit verschiedenen Stufen absetzen kann |
| `aufrufe_bewerter`, `aufrufe_quellcode` | alle Log-Aufrufe der Soll-Stelle als `Zeile:Stufe`, nach `sites.csv` und nach Quellcode |
| `einordnung` | `moegliche_fehlbewertung_technisch` oder `regelkonformer_mangel` |
| `begruendung` | kurze Begründung mit Regelverweis |

## Einordnung

- **`moegliche_fehlbewertung_technisch` (92):** Die Grenze liegt in der technischen Erkennung. Der Aufruf übergibt eine feste Stufe, und es läuft nur der dazugehörige Zweig. Der Bewerter löst das nicht auf und nimmt nach D42 (8) die niedrigste Stufe an. Nach dem Quellcode erreicht jeder Log-Aufruf der Stelle die geforderte Stufe.
  - 43 Fälle (Roller): Die Stufe steht am Aufruf oder in der Hilfsmethode als Konstante (`SEVERITY_WARN`).
  - 49 Fälle (Teedy): Die Stufe steht am Aufruf als fester Text (`"CRITICAL"`), läuft vor dem Vergleich aber durch eine Zwischenvariable.
- **`regelkonformer_mangel` (10):** Die Grenze liegt in den Zählregeln. Der Bewerter erkennt die vorhandenen Stufen richtig. Ein Aufruf setzt mehrere Meldungen mit verschiedenen Stufen ab, auch zu einem anderen Ereignistyp, und nach D31 (1) und D32 (6) zählt die niedrigste. Bei `roller-025` kommt die Zuordnung nach D32 (3) hinzu. Einordnung durch den Autor am 13.12.2026. Die zehn Fälle werden nicht zu den 92 gerechnet.

„Möglich“ heißt: Die 92 sind am Quellcode abgeleitet, aber nur zum Teil von Hand bestätigt. Für die acht Fälle in `roller-Profile-qwen3.8-27b-p2-r3` liegt die Handbewertung der zweiten Goldstichprobe vor. Sie sieht an keiner dieser Stellen eine zu niedrige Stufe (`eval/gold/abgleich2_v3/abweichungen_stellen.csv`, dort `bewerter_fehler`).

## Vorgehen

1. **Grundlage:** alle 251 Läufe mit Ausgabe. Ergebnisse aus `eval/study_v3/<lauf>/sites.csv`, für die vier Läufe der zweiten Goldstichprobe aus `eval/study_gold2_v3_versiegelt/<lauf>/sites.csv`.
2. **Auswahl:** Treffer (T und T*) mit dem Mangel `stufe_zu_niedrig` und der Marke `stufe_nicht_aufloesbar`. Das sind 107 der 1.162 Treffer mit zu niedriger Stufe, alle unter P2.
3. **Stufe im Quellcode:** je Log-Aufruf der Stelle in `output.java` die übergebene Stufe gelesen, Konstanten durch ihren Wert ersetzt und den Vergleichen in der Hilfsmethode bis zur Log-Anweisung gefolgt. Fester Text, der vorher nur bereinigt oder durchgereicht wird, behält seinen Wert.
4. **Vergleich:** Die niedrigste Stufe im Quellcode wurde mit der Katalogstufe verglichen. Erreicht sie die geforderte Stufe, ist der Fall eine mögliche Fehlbewertung.
5. **Gegenprobe:** Schritt 3 und 4 wurden auf alle 3.394 Treffer angewendet, nicht nur auf die Auswahl. Dabei ändert sich das Ergebnis bei genau 92 Treffern, und zwar denselben. Kein Treffer ohne den Mangel bekäme ihn neu.

Erzeugt von `evaluator/pruefung_log_stufe.py` (ohne Parameter, Pakete aus `requirements.txt`). Das Skript baut auf dem Einlesen des Bewerters (`evaluator/javamodel.py`) auf und löst zusätzlich Konstanten sowie Texte auf, die durch die Methode `sanitize` laufen. Diese Erweiterung gilt nur für die Prüfung; der Bewerter bleibt unverändert. Das Skript bricht ab, wenn sich außerhalb der Auswahl ein Ergebnis ändert, ein Log-Aufruf nicht eindeutig zu finden ist oder ein Fall nicht zur festgelegten Einordnung passt. Die Einordnung und Begründung der zehn regelkonformen Mängel stehen fest im Skript (`REGELKONFORM`).

`output.java` liegt nur lokal vor (`.gitignore`), das Skript läuft deshalb nur dort, wo die Ausgaben der Läufe vorhanden sind. Im Repository stehen der Diff zum Original (`diff.patch`) und die Prüfsumme der Datei (`file_sha256_after` in `result.json`).

Grenze: Geprüft ist der Quellcode, nicht die Ausführung.

## Ergebnis

| Lauf | ausgewählt | mögliche Fehlbewertung | regelkonformer Mangel | tatsächlich zu niedrig |
|---|---:|---:|---:|---:|
| `roller-Members-qwen3.8-27b-p2-r1` | 3 | 2 | 0 | 1 |
| `roller-MembersInvite-qwen3.8-27b-p2-r1` | 3 | 2 | 0 | 1 |
| `roller-Profile-qwen3.8-27b-p2-r1` | 9 | 7 | 0 | 2 |
| `roller-Profile-qwen3.8-27b-p2-r3` | 9 | 8 | 0 | 1 |
| `roller-Register-claude-opus-5-5-p2-r1` | 12 | 12 | 0 | 0 |
| `roller-Register-qwen3.8-27b-p2-r2` | 12 | 12 | 0 | 0 |
| `roller-UserEdit-qwen3.8-27b-p2-r2` | 1 | 0 | 1 | 0 |
| `teedy-MetadataResource-qwen3.8-27b-p2-r2` | 7 | 7 | 0 | 0 |
| `teedy-UserResource-gpt-6.1-sol-p2-r1` bis `-r3` | 9 | 0 | 9 | 0 |
| `teedy-UserResource-qwen3.8-27b-p2-r2` | 42 | 42 | 0 | 0 |
| **Summe** | **107** | **92** | **10** | **5** |

Die fünf Treffer der letzten Spalte stehen nicht in der CSV. Ihre Stufe ist auch mit aufgelösten Konstanten zu niedrig, ohne dass eine der beiden Einordnungen nötig ist:

| Lauf | Soll-Stelle | gefordert | Aufrufe laut Quellcode |
|---|---|---|---|
| `roller-Members-qwen3.8-27b-p2-r1` | `roller-002` | `WARN` | 197:warn; 218:debug; 220:warn |
| `roller-MembersInvite-qwen3.8-27b-p2-r1` | `roller-005` | `WARN` | 179:debug; 198:warn; 209:warn |
| `roller-Profile-qwen3.8-27b-p2-r1` | `roller-011` | `WARN` | 147:info; 153:warn |
| `roller-Profile-qwen3.8-27b-p2-r1` | `roller-012` | `ERROR` | 178:error; 182:warn |
| `roller-Profile-qwen3.8-27b-p2-r3` | `roller-012` | `ERROR` | 222:warn |

Anteil zu niedriger Log-Stufen nach dem Bewerter (berichtete Werte) und nach Abzug der 92 (nur zur Einordnung):

| P2 | Bewerter | ohne die 92 |
|---|---:|---:|
| Roller, Qwen 3.8 27B | 53/107 (49,53 %) | 22/107 (20,56 %) |
| Roller, Claude Opus 5.5 | 32/129 (24,81 %) | 20/129 (15,50 %) |
| Teedy, Qwen 3.8 27B | 52/446 (11,66 %) | 3/446 (0,67 %) |
| P2 gesamt | 168/1.833 (9,17 %) | 76/1.833 (4,15 %) |
| P1 und P2 gesamt | 1.162/3.394 (34,24 %) | 1.070/3.394 (31,53 %) |

Die nominale und die wirksame Abdeckung hängen davon nicht ab: T und T* zählen beide als Treffer. Bei allen 92 Fällen hat der Bewerter `info` angenommen, also keine Stufe unter der Betriebsschwelle, und die Stelle als wirksam gezählt (`wirksam` = `ja` in `sites.csv`).
