# Tabellen der Vollauswertung

Erzeugt von `evaluator/auswertung_studie.py` aus den Auswertungen je Lauf. Nur Zählungen, keine Deutung.

| Datei | Inhalt |
|---|---|
| `abdeckung_anwendung.csv` | Abdeckung über alle Soll-Stellen der Anwendung (D19 (1)) je Wiederholung, mit Mittel, Spanne, Messung am Original und Zugewinn. `zaehlung`: `alle_laeufe` oder `nicht_kompilierend_0` (D41 (2)). |
| `zellen.csv` | je Anwendung × Modell × Prompt jede Kennzahl mit Mittel, kleinstem und größtem Wert und Summe über Dateien und Wiederholungen. `laeufe` = Läufe der Zelle, `n` = Läufe mit einem Wert. |
| `dateien.csv` | dasselbe je Datei über die drei Wiederholungen, mit Messung am Original und Zugewinn. |
| `ff4_p1_p2.csv` | P1 gegen P2 je Modell und Anwendung; Spanne über die drei Wiederholungen je Datei (Mittel und größter Wert). |
| `verwendbarkeit.csv` | Datei vollständig, kompiliert, Tests bestanden. |
| `codestellen_ohne_soll_stelle.csv`, `codestellen_schluessel.csv` | neue oder geänderte Log-Aufrufe ohne Soll-Stelle und ihre Codestellen (Schlüssel nach D19 (5): Datei, Methode, Block, nächste unveränderte Originalzeile davor). |
| `laeufe.csv` | je Lauf eine Zeile; für die Läufe der Goldstichprobe ohne Werte (D41). |
| `auffaelligkeiten.csv` | Läufe mit nicht zugeordneten Stellen oder ohne Ausgabe, ohne die Goldstichprobe. |

## Einheiten

- Kennzahlen mit `abdeckung_`, `anteil_`, `feld_`, `vollstaendigkeit`, `f12_katalogname`, `struktur_a` bis `struktur_c` sind Anteile zwischen 0 und 1. In `zellen.csv` und `dateien.csv` ist die Abdeckung der Mittelwert je Lauf; die Abdeckung über alle Stellen der Anwendung steht in `abdeckung_anwendung.csv`.
- `stellen_…`, `mangel_…`, `marke_…`, `treffer_teilweise_wirksam` zählen Soll-Stellen.
- `log_aufrufe`, `klasse_…`, `sammel_logs` und alle Namen mit `_log_aufrufe` zählen Log-Aufrufe. `v17a_vermutet_log_aufrufe` sind Log-Aufrufe mit mindestens einem vermuteten Fund, `v17b_log_aufrufe` Log-Aufrufe mit mindestens einem Fund mit der Zusatzangabe V17b.
- Namen mit `_funde` zählen Funde: je Log-Aufruf und Argument einer. Ein Log-Aufruf mit drei betroffenen Argumenten ergibt drei Funde.
- Gezählt wird der Endzustand der Datei, also auch Log-Aufrufe, die schon im Original stehen; die Werte des Originals stehen in `dateien.csv` in der Spalte `original`.
- Der Lauf ohne Ausgabe zählt bei der Abdeckung als 0 und fehlt bei allen anderen Kennzahlen im Nenner (D41 (3)).
