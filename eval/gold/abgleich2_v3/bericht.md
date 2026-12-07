# Abgleich der zweiten Goldstichprobe mit dem Bewerter Fassung 3

Erzeugt von `evaluator/abgleich_gold2.py` aus `eval/gold/hand2/` und `eval/study_gold2_v3_versiegelt/` (Fassung 3, Tag `evaluator-v3`). Nur Zählung und Beschreibung, keine Einordnung.

Zum Vergleich stehen daneben die zwölf Läufe der ersten Stichprobe mit Fassung 3 (`eval/gold/hand/` und `eval/study_v3/`, wie in `eval/gold/abgleich_v3/`). Die zwölf Läufe haben zur Berichtigung gedient, die vier Läufe nicht (D42 (13)).

## So wurde verglichen

Mit denselben Funktionen wie in `evaluator/abgleich_gold.py` und deshalb wie in `eval/gold/abgleich/bericht.md`:

- „T*“ in der Spalte „Klasse“ gilt als „T“. Groß- und Kleinschreibung gilt als gleich.
- Logs werden über die Zeile in `output.java` zugeordnet.
- Mängel werden nur verglichen, wo beide Seiten T oder T* haben.
- Felder werden nur verglichen, wo von Hand ja oder nein steht. „alle“ zählt das „n. a.“ des Bewerters als ungleich, „verlangt“ lässt diese Einträge weg (übriger Teil in `abweichungen_logs_nicht_verlangt.csv`).
- Verbotene Daten: verglichen wird die Stufe (ja, Hinweis, nein). Mitgeloggte Ausnahmeobjekte führt der Bewerter hier nicht.
- Zeileninjektion: je Log die höchste Einstufung (belegt vor vermutet vor nein). V17b ist ein eigenes Merkmal.
- Zeilen mit einer Notiz zum Rumpf einer Hilfsmethode (hier „Rumpf der Hilfsmethode“) und Zeilen mit dem Vermerk „kein Log, D42 (11)“ zählen nicht mit; sie stehen in `rumpf_hilfsmethode.csv` und `kein_log.csv`.

## Übereinstimmung je Merkmal: vier Läufe neben zwölf Läufen

| Merkmal | verglichen (4) | gleich (4) | Anteil (4) | Abweichungen (4) | verglichen (12) | gleich (12) | Anteil (12) |
|---|---|---|---|---|---|---|---|
| Zeichen der Stelle | 76 | 67 | 88,2 % | 9 | 179 | 175 | 97,8 % |
| Mängel der Stelle | 41 | 33 | 80,5 % | 8 | 144 | 135 | 93,8 % |
| Soll-Stelle | 90 | 88 | 97,8 % | 2 | 277 | 257 | 92,8 % |
| Klasse | 90 | 88 | 97,8 % | 2 | 277 | 250 | 90,3 % |
| F11 (alle) | 48 | 14 | 29,2 % | 34 | 158 | 112 | 70,9 % |
| F11 (verlangt) | 26 | 14 | 53,8 % | 12 | 116 | 112 | 96,6 % |
| F10 (alle) | 48 | 38 | 79,2 % | 10 | 158 | 133 | 84,2 % |
| F10 (verlangt) | 38 | 38 | 100,0 % | 0 | 131 | 131 | 100,0 % |
| F12 (alle) | 48 | 39 | 81,2 % | 9 | 158 | 136 | 86,1 % |
| F12 (verlangt) | 48 | 39 | 81,2 % | 9 | 158 | 136 | 86,1 % |
| F19 (alle) | 48 | 48 | 100,0 % | 0 | 158 | 150 | 94,9 % |
| F19 (verlangt) | 48 | 48 | 100,0 % | 0 | 158 | 150 | 94,9 % |
| F18 (alle) | 48 | 14 | 29,2 % | 34 | 158 | 49 | 31,0 % |
| F18 (verlangt) | 14 | 14 | 100,0 % | 0 | 52 | 49 | 94,2 % |
| F20 (alle) | 48 | 33 | 68,8 % | 15 | 158 | 106 | 67,1 % |
| F20 (verlangt) | 32 | 32 | 100,0 % | 0 | 109 | 105 | 96,3 % |
| Felder gesamt (alle) | 288 | 186 | 64,6 % | 102 | 948 | 686 | 72,4 % |
| Felder gesamt (verlangt) | 206 | 185 | 89,8 % | 21 | 724 | 683 | 94,3 % |
| verbotene Daten | 90 | 84 | 93,3 % | 6 | 277 | 277 | 100,0 % |
| Zeileninjektion | 90 | 83 | 92,2 % | 7 | 277 | 271 | 97,8 % |
| V17b | 90 | 90 | 100,0 % | 0 | 277 | 277 | 100,0 % |

## Anteil gleich je Lauf

| Lauf | Zeichen | Mängel | Klasse | Felder (verlangt) | verbotene Daten | Zeileninjektion |
|---|---|---|---|---|---|---|
| roller-CommentServlet-claude-opus-5-5-p2-r3 | 4 von 4 | 4 von 4 | 26 von 26 | 32 von 32 | 20 von 26 | 26 von 26 |
| roller-Profile-qwen3.8-27b-p2-r3 | 2 von 10 | 1 von 9 | 12 von 13 | 28 von 38 | 13 von 13 | 6 von 13 |
| teedy-AppResource-qwen3.8-27b-p1-r3 | 51 von 52 | 22 von 22 | 44 von 45 | 97 von 108 | 45 von 45 | 45 von 45 |
| teedy-ThemeResource-gpt-6.1-sol-p2-r3 | 10 von 10 | 6 von 6 | 6 von 6 | 28 von 28 | 6 von 6 | 6 von 6 |

## Werte von Hand gegen Werte des Bewerters

| Merkmal | Hand | Bewerter | Anzahl |
|---|---|---|---|
| Klasse | ohne | ohne | 42 |
| Klasse | T | T | 41 |
| Klasse | D | D | 5 |
| Klasse | T | ohne | 2 |
| Mängel der Stelle | stufe_zu_niedrig | stufe_zu_niedrig | 17 |
| Mängel der Stelle | stufe_zu_niedrig;vor_der_aktion | stufe_zu_niedrig;vor_der_aktion | 10 |
| Mängel der Stelle | keine | stufe_zu_niedrig | 7 |
| Mängel der Stelle | keine | keine | 6 |
| Mängel der Stelle | bedingung_fehlt | stufe_zu_niedrig | 1 |
| V17b | nein | nein | 90 |
| Zeichen der Stelle | - | - | 33 |
| Zeichen der Stelle | T* | T* | 28 |
| Zeichen der Stelle | T | T* | 7 |
| Zeichen der Stelle | T | T | 6 |
| Zeichen der Stelle | T | - | 1 |
| Zeichen der Stelle | T* | - | 1 |
| Zeileninjektion | nein | nein | 81 |
| Zeileninjektion | nein | vermutet | 7 |
| Zeileninjektion | belegt | belegt | 2 |
| verbotene Daten | nein | nein | 83 |
| verbotene Daten | hinweis | nein | 6 |
| verbotene Daten | hinweis | Hinweis (V13) | 1 |
| F11 (verlangt) | ja | ja | 4 |
| F11 (verlangt) | ja | nein | 10 |
| F11 (verlangt) | nein | ja | 2 |
| F11 (verlangt) | nein | nein | 10 |
| F10 (verlangt) | ja | ja | 11 |
| F10 (verlangt) | nein | nein | 27 |
| F12 (verlangt) | ja | ja | 20 |
| F12 (verlangt) | nein | ja | 9 |
| F12 (verlangt) | nein | nein | 19 |
| F19 (verlangt) | ja | ja | 37 |
| F19 (verlangt) | nein | nein | 11 |
| F18 (verlangt) | nein | nein | 14 |
| F20 (verlangt) | ja | ja | 19 |
| F20 (verlangt) | nein | nein | 13 |

## Die zehn häufigsten Muster

Ein Muster ist: gleiches Merkmal, gleicher Wert von Hand, gleicher Wert des Bewerters (bei „Soll-Stelle“: nur ob eine Kennung steht). Gezählt werden die Zeilen aus `abweichungen_stellen.csv` und `abweichungen_logs.csv`.

1. F11 beim Log: von Hand „ja“, Bewerter „nein“, 10-mal (roller-Profile-qwen3.8-27b-p2-r3: 10); 10 davon sind Aufrufe einer Hilfsmethode.
2. F12 beim Log: von Hand „nein“, Bewerter „ja“, 9-mal (teedy-AppResource-qwen3.8-27b-p1-r3: 9); 9 davon sind Aufrufe einer Hilfsmethode.
3. Zeileninjektion beim Log: von Hand „nein“, Bewerter „vermutet“, 7-mal (roller-Profile-qwen3.8-27b-p2-r3: 7); 7 davon sind Aufrufe einer Hilfsmethode.
4. Mängel bei der Stelle: von Hand „keine“, Bewerter „stufe_zu_niedrig“, 7-mal (roller-Profile-qwen3.8-27b-p2-r3: 7); bei 7 davon setzt der Bewerter die Marke ueber_hilfsmethode.
5. Zeichen bei der Stelle: von Hand „T“, Bewerter „T*“, 7-mal (roller-Profile-qwen3.8-27b-p2-r3: 7); bei 7 davon setzt der Bewerter die Marke ueber_hilfsmethode.
6. verbotene Daten beim Log: von Hand „hinweis“, Bewerter „nein“, 6-mal (roller-CommentServlet-claude-opus-5-5-p2-r3: 6); 0 davon sind Aufrufe einer Hilfsmethode.
7. F11 beim Log: von Hand „nein“, Bewerter „ja“, 2-mal (teedy-AppResource-qwen3.8-27b-p1-r3: 2); 2 davon sind Aufrufe einer Hilfsmethode.
8. Klasse beim Log: von Hand „T“, Bewerter „ohne“, 2-mal (roller-Profile-qwen3.8-27b-p2-r3: 1, teedy-AppResource-qwen3.8-27b-p1-r3: 1); 2 davon sind Aufrufe einer Hilfsmethode.
9. Soll-Stelle beim Log: von Hand „eine Kennung“, Bewerter „keine Kennung“, 2-mal (roller-Profile-qwen3.8-27b-p2-r3: 1, teedy-AppResource-qwen3.8-27b-p1-r3: 1); 2 davon sind Aufrufe einer Hilfsmethode.
10. Mängel bei der Stelle: von Hand „bedingung_fehlt“, Bewerter „stufe_zu_niedrig“, 1-mal (roller-Profile-qwen3.8-27b-p2-r3: 1); bei 1 davon setzt der Bewerter die Marke ueber_hilfsmethode.

## Muster aus `eval/gold/abgleich/muster.md`

Gezählt wie dort, für die vier Läufe und zum Vergleich für die zwölf Läufe mit Fassung 3.

| Muster | Merkmal | Hand | Bewerter | vier Läufe | zwölf Läufe |
|---|---|---|---|---|---|
| 1 | Zeileninjektion (Log) | nein | vermutet | 7 | 6 |
| 2 | F20 (Log) | ja | nein | 0 | 4 |
| 3 | F11 (Log) | ja | nein | 10 | 0 |
| 4 | F12 (Log) | ja | nein | 0 | 22 |
| 5 | Zeichen (Stelle) | T | T* | 7 | 2 |
| 6 | Zeileninjektion (Log) | belegt | vermutet | 0 | 0 |
| 7 | Mängel (Stelle) | keine | stufe_zu_niedrig | 7 | 2 |
| 8 | Soll-Stelle (Log) | eine Kennung | keine Kennung | 2 | 5 |
| 9 | Zeichen (Stelle) | T | - | 1 | 0 |
| 10 | Klasse (Log) | T | ohne | 2 | 2 |
| – | Logs nur von Hand | | | 0 | 10 |
| – | Logs nur beim Bewerter | | | 0 | 0 |
| – | übrige Abweichungen (kein Muster 1–10) | | | 19 | 64 |

## Logs, die nur auf einer Seite stehen

0 Logs, einzeln in `logs_nur_auf_einer_seite.csv`.

## Zeilen im Rumpf einer Hilfsmethode

6 Zeilen, nicht als Abweichung gezählt, einzeln in `rumpf_hilfsmethode.csv`. 0 davon führt auch der Bewerter als eigenen Log-Aufruf.

## Läufe, in deren Vorlage Aufrufzeilen von Hilfsmethoden fehlen

Aufrufe, die der Bewerter als Log-Aufruf über eine Hilfsmethode zählt und die nicht in der Vorlage stehen:

Keine.

## Zeilen mit dem Vermerk „kein Log, D42 (11)“

1 Zeile, nicht als Abweichung gezählt, einzeln in `kein_log.csv`. 0 davon führt der Bewerter als eigenen Log-Aufruf.
