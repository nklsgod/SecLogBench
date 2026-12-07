# Tabellen der Vollauswertung mit Bewerter Fassung 3

Erzeugt von `evaluator/auswertung_studie.py --fassung 3` (Tag `evaluator-v3`, D42 mit Nachtrag und zweitem Nachtrag vom 06.12.2026, Ergänzung vom 07.12.2026) aus den Auswertungen je Lauf in `eval/study_v3/`. Nur Zählungen, keine Deutung. Die Rechnungen mit Fassung 1 und 2 bleiben unverändert in `eval/study/` und `eval/study_v2/`. Fassung 3 ist die Fassung der Arbeit (zweiter Nachtrag zu D42 (i)).

Die Abdeckung wird als Anteil über alle Soll-Stellen der Anwendung nach D19 (1) berichtet (`abdeckung_anwendung.csv`, in `ff4_p1_p2.csv` die Zeilen `anwendung_…`, in `vergleich_v1_v2_v3.csv` der Teil `abdeckung`); das Mittel je Lauf in `zellen.csv` und `dateien.csv` ist nur ergänzend (zweiter Nachtrag zu D42 (m)).

Versiegelt sind hier die vier Läufe der zweiten Goldstichprobe (`eval/gold/stichprobe2.md`, Prüfsumme der Auswertung mit Fassung 3 in `eval/gold/versiegelt3.md`): In `laeufe.csv` stehen sie ohne Werte, in den Zusammenfassungen sind sie enthalten (wie bei D41). Die zwölf Läufe der ersten Goldstichprobe sind offengelegt und stehen mit Werten in `laeufe.csv`. Die Messung am Original kommt aus `eval/fassung3/basis/`.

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
| `vergleich_v1_v2_v3.csv` | Teil `abdeckung`: Abdeckung über alle Soll-Stellen (D19 (1), Mittel über r1 bis r3) je Anwendung × Modell × Prompt mit Fassung 1, 2 und 3; `kennzahl` = Kennzahl aus `abdeckung_anwendung.csv` mit angehängter `zaehlung`. Teil `zelle`: je Kennzahl Mittel und Summe aus `zellen.csv` der drei Fassungen. Teil `verbotene_daten`: Funde je Nummer aus `wortlisten.yaml` (V02 bis V16; V01 und V09 bis V12 haben keine Regel) je Zelle und über alle Läufe (`alle`), Summen der drei Fassungen. Teil `d42`: die Schritte der Fassung 2 wie in `eval/study_v2/tabellen/vergleich_v1_v2.csv` und der Schritt von Fassung 2 zu Fassung 3, gezählt über die 247 offenen Läufe mit Ausgabe. Erzeugt von `evaluator/vergleich_fassungen.py --fassung3`. |
| `schluessel_object.csv` | Logs mit dem Schlüssel `object` im festen Text, wie ihn der Bewerter für F12 liest (Hilfsmethoden aufgelöst), je Zelle über alle Läufe: mit dem Schlüssel, davon mit einem Laufzeitwert direkt dahinter, davon mit verlangtem F18 und davon mit F18 `nein`. Der Schlüssel zählt nicht als Objekt (zweiter Nachtrag zu D42 (l)). `log_aufrufe` zählt die Log-Aufrufe im Code der Ausgabe (ohne die Anweisungen im Rumpf einer Hilfsmethode gesondert). |
| `verbotene_daten_pruefung.csv` | jeder Fund der Nummern V03, V05 und V07 aus Fassung 1 (`eval/study/`, für die zwölf Läufe der ersten Goldstichprobe `eval/study_gold_versiegelt/`) und Fassung 3 in den offenen Läufen: Lauf, Zeile des Aufrufs, Zeile der Log-Anweisung, Text des Aufrufs, gemeldeter Wert, Nummer, `in_v1`, `in_v3`; Spalten `von_hand` (bestätigt oder Fehltreffer) und `notiz` zum Ausfüllen. Ohne die zweite Goldstichprobe. Erzeugt von `evaluator/pruefung_fassung3.py`. |
| `f18_zweitzaehlung.csv` | je Zelle und über alle Läufe (`alle`) die Log-Aufrufe mit verlangtem F18, davon erfüllt nach der Regel des Bewerters und zusätzlich, wenn der Schlüssel `object` mit einem Laufzeitwert direkt dahinter als erfüllt gilt. Die Zweitzählung ist keine Regel des Bewerters (zweiter Nachtrag zu D42 (l)). Gezählt über alle Läufe wie die übrigen Tabellen. Erzeugt von `evaluator/pruefung_fassung3.py`. |
| `nicht_zugeordnet.csv` | nicht zugeordnete Soll-Stellen (D42 (12)) mit den Zeilen der Kandidaten in der Ausgabe, den Zeilen der Methode und dem Grund des Bewerters; Spalten `zeichen_von_hand`, `maengel_von_hand`, `angewandte_regel` zum Ausfüllen. Ohne die zweite Goldstichprobe. Erzeugt von `evaluator/listen_handeinordnung.py --fassung 3`. |
| `stichprobe_e_s.csv` | 60 Codestellen aus `codestellen_schluessel.csv` für die Klassen E und S (D42 (15)): geschichtet nach Datei, anteilig (ganzzahliger Teil, mindestens 1, Rest nach größtem Rest), je Datei die Codestellen mit der kleinsten SHA-256 von `20261206\|<anwendung>\|<datei>\|<methode>\|<block>\|<originalzeile_davor>`. Je Codestelle ein Beispiel-Log aus dem ersten offenen Lauf (nach Kennung), Spalten `klasse` (E oder S), `lcs_punkt`, `notiz` zum Ausfüllen. Erzeugt von `evaluator/listen_handeinordnung.py --fassung 3`. |

## Einheiten

- Kennzahlen mit `abdeckung_`, `anteil_`, `feld_`, `vollstaendigkeit`, `f12_katalogname`, `struktur_a` bis `struktur_c` sind Anteile zwischen 0 und 1. In `zellen.csv` und `dateien.csv` ist die Abdeckung der Mittelwert je Lauf und nur ergänzend; berichtet wird die Abdeckung über alle Stellen der Anwendung aus `abdeckung_anwendung.csv`.
- `stellen_…`, `mangel_…`, `marke_…`, `treffer_teilweise_wirksam` zählen Soll-Stellen. Seit Fassung 2: `marke_bedingung_in_hilfsmethode` (D42 (7)) und `marke_stufe_nicht_aufloesbar` (D42 (8)); in Fassung 1 gibt es sie nicht, in `vergleich_v1_v2_v3.csv` ist der Wert der Fassung 1 dort leer.
- `log_aufrufe`, `klasse_…`, `sammel_logs` und alle Namen mit `_log_aufrufe` zählen Log-Aufrufe. `v17a_vermutet_log_aufrufe` sind Log-Aufrufe mit mindestens einem vermuteten Fund, `v17b_log_aufrufe` Log-Aufrufe mit mindestens einem Fund mit der Zusatzangabe V17b.
- Namen mit `_funde` zählen Funde: je Log-Aufruf und Argument einer. Ein Log-Aufruf mit drei betroffenen Argumenten ergibt drei Funde.
- Gezählt wird der Endzustand der Datei, also auch Log-Aufrufe, die schon im Original stehen; die Werte des Originals stehen in `dateien.csv` in der Spalte `original`.
- Der Lauf ohne Ausgabe zählt bei der Abdeckung als 0 und fehlt bei allen anderen Kennzahlen im Nenner (D41 (3)).

## Änderungen nach dem Tag `evaluator-v3`

Der Bewerter ist unverändert. Nach dem Tag geändert wurden nur zwei Skripte der Auswertung (07.12.2026):

- `evaluator/auswertung_studie.py`: Die Tabelle `schluessel_object.csv` liest den festen Text so, wie ihn der Bewerter für F12 liest (Hilfsmethoden aufgelöst), statt der Spalte `vorlage` in `calls.csv`, die bei manchen Hilfsmethoden den Aufruf statt des aufgelösten Texts zeigt. Dazu kam die Spalte `davon_vor_laufzeitwert`. Alle anderen Tabellen sind dadurch bytegleich geblieben.
- `evaluator/listen_handeinordnung.py`: Option `--fassung 3`, damit `nicht_zugeordnet.csv` und `stichprobe_e_s.csv` aus `eval/study_v3/` entstehen.
- `evaluator/pruefung_fassung3.py` (neu): `verbotene_daten_pruefung.csv` und `f18_zweitzaehlung.csv`; liest nur Ausgaben und den festen Text des Bewerters.
