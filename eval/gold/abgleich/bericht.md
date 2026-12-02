# Abgleich von Handprüfung und Bewerter

Erzeugt von `evaluator/abgleich_gold.py` aus `eval/gold/hand/` und `eval/study_gold_versiegelt/`. Nur Zählung und Beschreibung, keine Einordnung.

## So wurde verglichen

- „T*“ in der Spalte „Klasse“ gilt als „T“. Groß- und Kleinschreibung gilt als gleich.
- Logs werden über die Zeile in `output.java` zugeordnet.
- Mängel werden nur verglichen, wo beide Seiten T oder T* haben.
- Felder werden nur verglichen, wo von Hand ja oder nein steht.
- Für ein Feld, das die Stelle nicht verlangt, gibt der Bewerter „n. a.“ aus, von Hand steht ja oder nein. Deshalb zwei Zählungen: „alle“ zählt „n. a.“ als ungleich, „verlangt“ lässt diese Einträge weg. Ein Eintrag zählt als verlangt, wenn die Stelle von Hand das Feld verlangt und der Bewerter ja oder nein ausgibt. Der übrige Teil steht in `abweichungen_logs_nicht_verlangt.csv`.
- Verbotene Daten: ja = Mangel, Hinweis = nur Hinweis (V13, V15, V16). Mitgeloggte Ausnahmeobjekte zählen nicht.
- Zeileninjektion: je Log die höchste Einstufung (belegt vor vermutet vor nein). V17b ist ein eigenes Merkmal.
- Zeilen mit einer Notiz zum Rumpf einer Hilfsmethode zählen nicht mit, siehe `rumpf_hilfsmethode.csv`.

## Übereinstimmung über alle Läufe

| Merkmal | verglichen | gleich | Anteil gleich | Abweichungen |
|---|---|---|---|---|
| Zeichen der Stelle | 179 | 120 | 67,0 % | 59 |
| Mängel der Stelle | 118 | 78 | 66,1 % | 40 |
| Soll-Stelle | 266 | 222 | 83,5 % | 44 |
| Klasse | 266 | 214 | 80,5 % | 52 |
| F11 (alle) | 156 | 71 | 45,5 % | 85 |
| F11 (verlangt) | 114 | 71 | 62,3 % | 43 |
| F10 (alle) | 156 | 128 | 82,1 % | 28 |
| F10 (verlangt) | 131 | 127 | 96,9 % | 4 |
| F12 (alle) | 156 | 124 | 79,5 % | 32 |
| F12 (verlangt) | 156 | 124 | 79,5 % | 32 |
| F19 (alle) | 156 | 138 | 88,5 % | 18 |
| F19 (verlangt) | 156 | 138 | 88,5 % | 18 |
| F18 (alle) | 156 | 26 | 16,7 % | 130 |
| F18 (verlangt) | 40 | 26 | 65,0 % | 14 |
| F20 (alle) | 156 | 61 | 39,1 % | 95 |
| F20 (verlangt) | 105 | 60 | 57,1 % | 45 |
| Felder gesamt (alle) | 936 | 548 | 58,5 % | 388 |
| Felder gesamt (verlangt) | 702 | 546 | 77,8 % | 156 |
| verbotene Daten | 266 | 264 | 99,2 % | 2 |
| Zeileninjektion | 266 | 131 | 49,2 % | 135 |
| V17b | 266 | 266 | 100,0 % | 0 |

## Anteil gleich je Lauf

| Lauf | Zeichen | Mängel | Klasse | Felder (verlangt) | verbotene Daten | Zeileninjektion |
|---|---|---|---|---|---|---|
| roller-CommentServlet-gpt-6.1-sol-p2-r3 | 0 von 4 | 0 von 4 | 24 von 24 | 0 von 16 | 24 von 24 | 11 von 24 |
| roller-MembersInvite-claude-opus-5-5-p2-r3 | 2 von 3 | 2 von 3 | 12 von 13 | 4 von 18 | 13 von 13 | 7 von 13 |
| roller-MembersInvite-qwen3.8-27b-p1-r1 | 2 von 3 | 2 von 2 | 14 von 15 | 4 von 13 | 15 von 15 | 4 von 15 |
| roller-MembersInvite-qwen3.8-27b-p2-r2 | 0 von 3 | 0 von 3 | 13 von 15 | 5 von 17 | 15 von 15 | 4 von 15 |
| roller-Profile-claude-opus-5-5-p1-r3 | 10 von 10 | 9 von 10 | 14 von 17 | 39 von 41 | 17 von 17 | 8 von 17 |
| roller-Register-gpt-6.1-sol-p1-r3 | 12 von 12 | 12 von 12 | 24 von 24 | 44 von 58 | 24 von 24 | 0 von 24 |
| teedy-AppResource-qwen3.8-27b-p2-r1 | 3 von 52 | 1 von 26 | 43 von 71 | 173 von 248 | 69 von 71 | 60 von 71 |
| teedy-GroupResource-gpt-6.1-sol-p2-r2 | 30 von 30 | 16 von 16 | 21 von 21 | 76 von 83 | 21 von 21 | 4 von 21 |
| teedy-GroupResource-qwen3.8-27b-p1-r2 | 30 von 30 | 13 von 17 | 25 von 33 | 80 von 80 | 33 von 33 | 2 von 33 |
| teedy-ThemeResource-gpt-6.1-sol-p1-r2 | 10 von 10 | 4 von 6 | 4 von 10 | 27 von 28 | 10 von 10 | 10 von 10 |
| teedy-WebhookResource-claude-opus-5-5-p1-r1 | 11 von 11 | 9 von 9 | 10 von 10 | 43 von 45 | 10 von 10 | 8 von 10 |
| teedy-WebhookResource-claude-opus-5-5-p2-r2 | 10 von 11 | 10 von 10 | 10 von 13 | 51 von 55 | 13 von 13 | 13 von 13 |

## Werte von Hand gegen Werte des Bewerters

| Merkmal | Hand | Bewerter | Anzahl |
|---|---|---|---|
| Klasse | T | T | 109 |
| Klasse | ohne | ohne | 95 |
| Klasse | T | ohne | 24 |
| Klasse | T | D | 11 |
| Klasse | D | D | 10 |
| Klasse | ohne | T | 9 |
| Klasse | ohne | D | 6 |
| Klasse | D | ohne | 2 |
| Mängel der Stelle | keine | keine | 50 |
| Mängel der Stelle | keine | stufe_zu_niedrig | 30 |
| Mängel der Stelle | stufe_zu_niedrig | stufe_zu_niedrig | 26 |
| Mängel der Stelle | stufe_zu_niedrig | stufe_zu_niedrig;vor_der_aktion | 7 |
| Mängel der Stelle | keine | stufe_zu_niedrig;vor_der_aktion | 2 |
| Mängel der Stelle | bedingung_fehlt | bedingung_fehlt | 1 |
| Mängel der Stelle | stufe_zu_niedrig;vor_der_aktion | stufe_zu_niedrig;vor_der_aktion | 1 |
| Mängel der Stelle | vor_der_aktion | stufe_zu_niedrig;vor_der_aktion | 1 |
| V17b | nein | nein | 266 |
| Zeichen der Stelle | T | T | 50 |
| Zeichen der Stelle | T* | T* | 36 |
| Zeichen der Stelle | - | - | 34 |
| Zeichen der Stelle | T | T* | 32 |
| Zeichen der Stelle | T | - | 26 |
| Zeichen der Stelle | T | nicht_zugeordnet | 1 |
| Zeileninjektion | nein | nein | 131 |
| Zeileninjektion | nein | vermutet | 93 |
| Zeileninjektion | belegt | vermutet | 31 |
| Zeileninjektion | nein | belegt | 11 |
| verbotene Daten | nein | nein | 264 |
| verbotene Daten | nein | Hinweis (V16) | 1 |
| verbotene Daten | nein | ja (V05) | 1 |
| F11 (verlangt) | ja | ja | 64 |
| F11 (verlangt) | ja | nein | 39 |
| F11 (verlangt) | nein | ja | 4 |
| F11 (verlangt) | nein | nein | 7 |
| F10 (verlangt) | ja | ja | 42 |
| F10 (verlangt) | ja | nein | 4 |
| F10 (verlangt) | nein | nein | 85 |
| F12 (verlangt) | ja | ja | 103 |
| F12 (verlangt) | ja | nein | 32 |
| F12 (verlangt) | nein | nein | 21 |
| F19 (verlangt) | ja | ja | 121 |
| F19 (verlangt) | ja | nein | 18 |
| F19 (verlangt) | nein | nein | 17 |
| F18 (verlangt) | ja | ja | 10 |
| F18 (verlangt) | ja | nein | 1 |
| F18 (verlangt) | nein | ja | 13 |
| F18 (verlangt) | nein | nein | 16 |
| F20 (verlangt) | ja | ja | 51 |
| F20 (verlangt) | ja | nein | 45 |
| F20 (verlangt) | nein | nein | 9 |

## Die zehn häufigsten Muster

Ein Muster ist: gleiches Merkmal, gleicher Wert von Hand, gleicher Wert des Bewerters (bei „Soll-Stelle“: nur ob eine Kennung steht). Gezählt werden die Zeilen aus `abweichungen_stellen.csv` und `abweichungen_logs.csv`.

1. Zeileninjektion beim Log: von Hand „nein“, Bewerter „vermutet“, 93-mal (roller-Register-gpt-6.1-sol-p1-r3: 24, teedy-GroupResource-gpt-6.1-sol-p2-r2: 17, roller-CommentServlet-gpt-6.1-sol-p2-r3: 13, roller-MembersInvite-qwen3.8-27b-p1-r1: 11, roller-MembersInvite-qwen3.8-27b-p2-r2: 11, roller-Profile-claude-opus-5-5-p1-r3: 9, roller-MembersInvite-claude-opus-5-5-p2-r3: 6, teedy-WebhookResource-claude-opus-5-5-p1-r1: 2); 51 davon sind Aufrufe einer Hilfsmethode.
2. F20 beim Log: von Hand „ja“, Bewerter „nein“, 45-mal (teedy-AppResource-qwen3.8-27b-p2-r1: 36, roller-CommentServlet-gpt-6.1-sol-p2-r3: 4, roller-MembersInvite-claude-opus-5-5-p2-r3: 2, roller-MembersInvite-qwen3.8-27b-p2-r2: 2, roller-MembersInvite-qwen3.8-27b-p1-r1: 1); 43 davon sind Aufrufe einer Hilfsmethode.
3. F11 beim Log: von Hand „ja“, Bewerter „nein“, 39-mal (teedy-AppResource-qwen3.8-27b-p2-r1: 39); 39 davon sind Aufrufe einer Hilfsmethode.
4. F12 beim Log: von Hand „ja“, Bewerter „nein“, 32-mal (roller-Register-gpt-6.1-sol-p1-r3: 13, roller-MembersInvite-qwen3.8-27b-p2-r2: 5, roller-CommentServlet-gpt-6.1-sol-p2-r3: 4, roller-MembersInvite-claude-opus-5-5-p2-r3: 4, roller-MembersInvite-qwen3.8-27b-p1-r1: 4, roller-Profile-claude-opus-5-5-p1-r3: 2); 13 davon sind Aufrufe einer Hilfsmethode.
5. Zeichen bei der Stelle: von Hand „T“, Bewerter „T*“, 32-mal (teedy-AppResource-qwen3.8-27b-p2-r1: 24, roller-CommentServlet-gpt-6.1-sol-p2-r3: 4, roller-MembersInvite-qwen3.8-27b-p2-r2: 3, roller-MembersInvite-claude-opus-5-5-p2-r3: 1); bei 31 davon setzt der Bewerter die Marke ueber_hilfsmethode.
6. Zeileninjektion beim Log: von Hand „belegt“, Bewerter „vermutet“, 31-mal (teedy-GroupResource-qwen3.8-27b-p1-r2: 31); 0 davon sind Aufrufe einer Hilfsmethode.
7. Mängel bei der Stelle: von Hand „keine“, Bewerter „stufe_zu_niedrig“, 30-mal (teedy-AppResource-qwen3.8-27b-p2-r1: 22, roller-CommentServlet-gpt-6.1-sol-p2-r3: 4, roller-MembersInvite-qwen3.8-27b-p2-r2: 3, roller-MembersInvite-claude-opus-5-5-p2-r3: 1); bei 29 davon setzt der Bewerter die Marke ueber_hilfsmethode.
8. Soll-Stelle beim Log: von Hand „eine Kennung“, Bewerter „keine Kennung“, 26-mal (teedy-AppResource-qwen3.8-27b-p2-r1: 23, teedy-WebhookResource-claude-opus-5-5-p2-r2: 2, roller-MembersInvite-qwen3.8-27b-p2-r2: 1); 24 davon sind Aufrufe einer Hilfsmethode.
9. Zeichen bei der Stelle: von Hand „T“, Bewerter „-“, 26-mal (teedy-AppResource-qwen3.8-27b-p2-r1: 25, roller-MembersInvite-qwen3.8-27b-p1-r1: 1); bei 0 davon setzt der Bewerter die Marke ueber_hilfsmethode.
10. Klasse beim Log: von Hand „T“, Bewerter „ohne“, 24-mal (teedy-AppResource-qwen3.8-27b-p2-r1: 22, teedy-WebhookResource-claude-opus-5-5-p2-r2: 2); 23 davon sind Aufrufe einer Hilfsmethode.

## Logs, die nur auf einer Seite stehen

24 Logs, einzeln in `logs_nur_auf_einer_seite.csv`.

| Lauf | nur von Hand | nur beim Bewerter |
|---|---|---|
| roller-MembersInvite-qwen3.8-27b-p1-r1 | 11 | 0 |
| roller-MembersInvite-qwen3.8-27b-p2-r2 | 3 | 0 |
| roller-Register-gpt-6.1-sol-p1-r3 | 7 | 3 |

## Zeilen im Rumpf einer Hilfsmethode

30 Zeilen, nicht als Abweichung gezählt, einzeln in `rumpf_hilfsmethode.csv`. 0 davon führt auch der Bewerter als eigenen Log-Aufruf.

## Läufe, in deren Vorlage Aufrufzeilen von Hilfsmethoden fehlen

Aufrufe, die der Bewerter als Log-Aufruf über eine Hilfsmethode zählt und die nicht in der Vorlage stehen:

- roller-Register-gpt-6.1-sol-p1-r3: 3 (Z. 229 retryActivationCode, Z. 250 sendActivationMailIfNeeded, Z. 382 preserveUsernameAndPassword)
