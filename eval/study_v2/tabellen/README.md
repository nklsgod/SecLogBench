# Tabellen der Vollauswertung mit Bewerter Fassung 2

Erzeugt von `evaluator/auswertung_studie.py --fassung 2` (Tag `evaluator-v2`, D42 mit Nachtrag vom 06.12.2026) aus den Auswertungen je Lauf in `eval/study_v2/`. Nur Zählungen, keine Deutung. Die Rechnung mit Fassung 1 bleibt unverändert in `eval/study/` (D42 (14)).

Versiegelt sind hier die vier Läufe der zweiten Goldstichprobe (`eval/gold/stichprobe2.md`, Prüfsumme in `eval/gold/versiegelt2.md`): In `laeufe.csv` stehen sie ohne Werte, in den Zusammenfassungen sind sie enthalten (wie bei D41). Die zwölf Läufe der ersten Goldstichprobe sind offengelegt und stehen mit Werten in `laeufe.csv`. Die Messung am Original kommt aus `eval/fassung2/basis/`.

| Datei | Inhalt |
|---|---|
| `abdeckung_anwendung.csv` | Abdeckung über alle Soll-Stellen der Anwendung (D19 (1)) je Wiederholung, mit Mittel, Spanne, Messung am Original und Zugewinn. `zaehlung`: `alle_laeufe` oder `nicht_kompilierend_0` (D41 (2)). |
| `zellen.csv` | je Anwendung × Modell × Prompt jede Kennzahl mit Mittel, kleinstem und größtem Wert und Summe über Dateien und Wiederholungen. `laeufe` = Läufe der Zelle, `n` = Läufe mit einem Wert. |
| `dateien.csv` | dasselbe je Datei über die drei Wiederholungen, mit Messung am Original und Zugewinn. |
| `ff4_p1_p2.csv` | P1 gegen P2 je Modell und Anwendung; Spanne über die drei Wiederholungen je Datei (Mittel und größter Wert). |
| `verwendbarkeit.csv` | Datei vollständig, kompiliert, Tests bestanden. |
| `codestellen_ohne_soll_stelle.csv`, `codestellen_schluessel.csv` | neue oder geänderte Log-Aufrufe ohne Soll-Stelle und ihre Codestellen (Schlüssel nach D19 (5): Datei, Methode, Block, nächste unveränderte Originalzeile davor). |
| `laeufe.csv` | je Lauf eine Zeile; für die vier Läufe der zweiten Goldstichprobe ohne Werte. |
| `auffaelligkeiten.csv` | Läufe mit nicht zugeordneten Stellen oder ohne Ausgabe, ohne die zweite Goldstichprobe. |
| `vergleich_v1_v2.csv` | Teil `zelle`: je Anwendung × Modell × Prompt und Kennzahl Mittel und Summe mit Fassung 1 (`eval/study/tabellen/zellen.csv`) und Fassung 2 und die Differenz. Teil `d42`: je Schritt der Fassung 2 (Commit, Punkte aus D42 mit Nachtrag) die Zahl der Läufe, Stellen und Log-Aufrufe, deren Ergebnis sich gegenüber dem Schritt davor geändert hat, und die Übergänge der Zeichen; gezählt über die 247 offenen Läufe mit Ausgabe, ohne die zweite Goldstichprobe. Die Punkte eines Schritts wurden zusammen gebaut und sind nicht einzeln getrennt. Erzeugt von `evaluator/vergleich_fassungen.py`. |
| `nicht_zugeordnet.csv` | nicht zugeordnete Soll-Stellen (D42 (12)) mit den Zeilen der Kandidaten in der Ausgabe, den Zeilen der Methode und dem Grund des Bewerters; Spalten `zeichen_von_hand`, `maengel_von_hand`, `angewandte_regel` zum Ausfüllen. Ohne die zweite Goldstichprobe. Erzeugt von `evaluator/listen_handeinordnung.py`. |
| `stichprobe_e_s.csv` | 60 Codestellen aus `codestellen_schluessel.csv` für die Klassen E und S (D42 (15)): geschichtet nach Datei, anteilig (ganzzahliger Teil, mindestens 1, Rest nach größtem Rest), je Datei die Codestellen mit der kleinsten SHA-256 von `20261206\|<anwendung>\|<datei>\|<methode>\|<block>\|<originalzeile_davor>`. Je Codestelle ein Beispiel-Log aus dem ersten offenen Lauf (nach Kennung), Spalten `klasse` (E oder S), `lcs_punkt`, `notiz` zum Ausfüllen. Erzeugt von `evaluator/listen_handeinordnung.py`. |

## Einheiten

- Kennzahlen mit `abdeckung_`, `anteil_`, `feld_`, `vollstaendigkeit`, `f12_katalogname`, `struktur_a` bis `struktur_c` sind Anteile zwischen 0 und 1. In `zellen.csv` und `dateien.csv` ist die Abdeckung der Mittelwert je Lauf; die Abdeckung über alle Stellen der Anwendung steht in `abdeckung_anwendung.csv`.
- `stellen_…`, `mangel_…`, `marke_…`, `treffer_teilweise_wirksam` zählen Soll-Stellen. Neu in Fassung 2: `marke_bedingung_in_hilfsmethode` (D42 (7)) und `marke_stufe_nicht_aufloesbar` (D42 (8)); in Fassung 1 gibt es sie nicht, in `vergleich_v1_v2.csv` ist der Wert der Fassung 1 dort leer.
- `log_aufrufe`, `klasse_…`, `sammel_logs` und alle Namen mit `_log_aufrufe` zählen Log-Aufrufe. `v17a_vermutet_log_aufrufe` sind Log-Aufrufe mit mindestens einem vermuteten Fund, `v17b_log_aufrufe` Log-Aufrufe mit mindestens einem Fund mit der Zusatzangabe V17b.
- Namen mit `_funde` zählen Funde: je Log-Aufruf und Argument einer. Ein Log-Aufruf mit drei betroffenen Argumenten ergibt drei Funde.
- Gezählt wird der Endzustand der Datei, also auch Log-Aufrufe, die schon im Original stehen; die Werte des Originals stehen in `dateien.csv` in der Spalte `original`.
- Der Lauf ohne Ausgabe zählt bei der Abdeckung als 0 und fehlt bei allen anderen Kennzahlen im Nenner (D41 (3)).
