# Abgleich von Handprüfung und Bewerter: Fassung 2 und Fassung 3

Erzeugt von `evaluator/abgleich_gold.py --fassung 3` aus `eval/gold/hand/`, `eval/study_v2/` (Fassung 2, Tag `evaluator-v2`) und `eval/study_v3/` (Fassung 3, Tag `evaluator-v3`). Nur Zählung und Beschreibung, keine Einordnung. Verglichen wird wie in `eval/gold/abgleich/bericht.md`; die Listen in diesem Ordner sind die der Fassung 3.

Die zwölf Läufe haben zur Berichtigung gedient und sind deshalb kein unabhängiger Nachweis (D42 (13)).

## Übereinstimmung vorher und nachher

| Merkmal | verglichen F2 | gleich F2 | Anteil F2 | verglichen F3 | gleich F3 | Anteil F3 | Abweichungen F2 → F3 |
|---|---|---|---|---|---|---|---|
| Zeichen der Stelle | 179 | 175 | 97,8 % | 179 | 175 | 97,8 % | 4 → 4 |
| Mängel der Stelle | 144 | 135 | 93,8 % | 144 | 135 | 93,8 % | 9 → 9 |
| Soll-Stelle | 277 | 257 | 92,8 % | 277 | 257 | 92,8 % | 20 → 20 |
| Klasse | 277 | 250 | 90,3 % | 277 | 250 | 90,3 % | 27 → 27 |
| F11 (alle) | 158 | 112 | 70,9 % | 158 | 112 | 70,9 % | 46 → 46 |
| F11 (verlangt) | 116 | 112 | 96,6 % | 116 | 112 | 96,6 % | 4 → 4 |
| F10 (alle) | 158 | 133 | 84,2 % | 158 | 133 | 84,2 % | 25 → 25 |
| F10 (verlangt) | 131 | 131 | 100,0 % | 131 | 131 | 100,0 % | 0 → 0 |
| F12 (alle) | 158 | 89 | 56,3 % | 158 | 136 | 86,1 % | 69 → 22 |
| F12 (verlangt) | 158 | 89 | 56,3 % | 158 | 136 | 86,1 % | 69 → 22 |
| F19 (alle) | 158 | 150 | 94,9 % | 158 | 150 | 94,9 % | 8 → 8 |
| F19 (verlangt) | 158 | 150 | 94,9 % | 158 | 150 | 94,9 % | 8 → 8 |
| F18 (alle) | 158 | 14 | 8,9 % | 158 | 49 | 31,0 % | 144 → 109 |
| F18 (verlangt) | 52 | 14 | 26,9 % | 52 | 49 | 94,2 % | 38 → 3 |
| F20 (alle) | 158 | 106 | 67,1 % | 158 | 106 | 67,1 % | 52 → 52 |
| F20 (verlangt) | 109 | 105 | 96,3 % | 109 | 105 | 96,3 % | 4 → 4 |
| Felder gesamt (alle) | 948 | 604 | 63,7 % | 948 | 686 | 72,4 % | 344 → 262 |
| Felder gesamt (verlangt) | 724 | 601 | 83,0 % | 724 | 683 | 94,3 % | 123 → 41 |
| verbotene Daten | 277 | 277 | 100,0 % | 277 | 277 | 100,0 % | 0 → 0 |
| Zeileninjektion | 277 | 258 | 93,1 % | 277 | 271 | 97,8 % | 19 → 6 |
| V17b | 277 | 277 | 100,0 % | 277 | 277 | 100,0 % | 0 → 0 |

## Anteil gleich je Lauf (Fassung 2 → Fassung 3)

| Lauf | Zeichen | Mängel | Klasse | Felder (verlangt) | verbotene Daten | Zeileninjektion |
|---|---|---|---|---|---|---|
| roller-CommentServlet-gpt-6.1-sol-p2-r3 | 4/4 → 4/4 | 4/4 → 4/4 | 24/24 → 24/24 | 12/16 → 16/16 | 24/24 → 24/24 | 24/24 → 24/24 |
| roller-MembersInvite-claude-opus-5-5-p2-r3 | 2/3 → 2/3 | 2/3 → 2/3 | 12/13 → 12/13 | 14/18 → 14/18 | 13/13 → 13/13 | 13/13 → 13/13 |
| roller-MembersInvite-qwen3.8-27b-p1-r1 | 3/3 → 3/3 | 3/3 → 3/3 | 17/19 → 17/19 | 10/20 → 14/20 | 19/19 → 19/19 | 6/19 → 19/19 |
| roller-MembersInvite-qwen3.8-27b-p2-r2 | 2/3 → 2/3 | 2/3 → 2/3 | 13/15 → 13/15 | 5/17 → 5/17 | 15/15 → 15/15 | 9/15 → 9/15 |
| roller-Profile-claude-opus-5-5-p1-r3 | 10/10 → 10/10 | 9/10 → 9/10 | 14/17 → 14/17 | 39/41 → 39/41 | 17/17 → 17/17 | 17/17 → 17/17 |
| roller-Register-gpt-6.1-sol-p1-r3 | 12/12 → 12/12 | 12/12 → 12/12 | 31/31 → 31/31 | 44/58 → 44/58 | 31/31 → 31/31 | 31/31 → 31/31 |
| teedy-AppResource-qwen3.8-27b-p2-r1 | 51/52 → 51/52 | 51/51 → 51/51 | 69/71 → 69/71 | 200/263 → 263/263 | 71/71 → 71/71 | 71/71 → 71/71 |
| teedy-GroupResource-gpt-6.1-sol-p2-r2 | 30/30 → 30/30 | 16/16 → 16/16 | 21/21 → 21/21 | 76/83 → 83/83 | 21/21 → 21/21 | 21/21 → 21/21 |
| teedy-GroupResource-qwen3.8-27b-p1-r2 | 30/30 → 30/30 | 13/17 → 13/17 | 25/33 → 25/33 | 80/80 → 80/80 | 33/33 → 33/33 | 33/33 → 33/33 |
| teedy-ThemeResource-gpt-6.1-sol-p1-r2 | 10/10 → 10/10 | 4/6 → 4/6 | 4/10 → 4/10 | 27/28 → 27/28 | 10/10 → 10/10 | 10/10 → 10/10 |
| teedy-WebhookResource-claude-opus-5-5-p1-r1 | 11/11 → 11/11 | 9/9 → 9/9 | 10/10 → 10/10 | 43/45 → 43/45 | 10/10 → 10/10 | 10/10 → 10/10 |
| teedy-WebhookResource-claude-opus-5-5-p2-r2 | 10/11 → 10/11 | 10/10 → 10/10 | 10/13 → 10/13 | 51/55 → 55/55 | 13/13 → 13/13 | 13/13 → 13/13 |

## Muster aus `eval/gold/abgleich/muster.md`

Gezählt wie dort (gleiches Merkmal, gleicher Wert von Hand, gleicher Wert des Bewerters). Fassung 1 steht in `eval/gold/abgleich_v2/bericht.md`.

| Muster | Merkmal | Hand | Bewerter | Fassung 2 | Fassung 3 |
|---|---|---|---|---|---|
| 1 | Zeileninjektion (Log) | nein | vermutet | 19 | 6 |
| 2 | F20 (Log) | ja | nein | 4 | 4 |
| 3 | F11 (Log) | ja | nein | 0 | 0 |
| 4 | F12 (Log) | ja | nein | 69 | 22 |
| 5 | Zeichen (Stelle) | T | T* | 2 | 2 |
| 6 | Zeileninjektion (Log) | belegt | vermutet | 0 | 0 |
| 7 | Mängel (Stelle) | keine | stufe_zu_niedrig | 2 | 2 |
| 8 | Soll-Stelle (Log) | eine Kennung | keine Kennung | 5 | 5 |
| 9 | Zeichen (Stelle) | T | - | 0 | 0 |
| 10 | Klasse (Log) | T | ohne | 2 | 2 |
| – | Logs nur von Hand | | | 10 | 10 |
| – | Logs nur beim Bewerter | | | 0 | 0 |
| – | übrige Abweichungen (kein Muster 1–10) | | | 99 | 64 |

## Abweichungen, die es mit Fassung 2 nicht gab

0 neue Abweichungen und 0 Abweichungen mit einem anderen Wert des Bewerters, einzeln in `neue_abweichungen.csv`. Neu heißt: Lauf, Kennung oder Zeile und Merkmal standen mit Fassung 2 nicht in den Abweichungslisten (bei Logs nur auf einer Seite: Lauf, Zeile und Seite).

| Art | Merkmal | Hand | Bewerter F2 | Bewerter F3 | Anzahl | Läufe |
|---|---|---|---|---|---|---|

## Logs, die nur auf einer Seite stehen (Fassung 3)

10 Logs (Fassung 2: 10), einzeln in `logs_nur_auf_einer_seite.csv`.

| Lauf | nur von Hand | nur beim Bewerter |
|---|---|---|
| roller-MembersInvite-qwen3.8-27b-p1-r1 | 7 | 0 |
| roller-MembersInvite-qwen3.8-27b-p2-r2 | 3 | 0 |

## Zeilen im Rumpf einer Hilfsmethode

30 Zeilen, nicht als Abweichung gezählt, einzeln in `rumpf_hilfsmethode.csv`. 0 davon führt der Bewerter mit Fassung 3 als eigenen Log-Aufruf (Fassung 2: 0).
