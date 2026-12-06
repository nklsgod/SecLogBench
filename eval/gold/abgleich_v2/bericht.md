# Abgleich von Handprüfung und Bewerter: Fassung 1 und Fassung 2

Erzeugt von `evaluator/abgleich_gold.py --fassung 2` aus `eval/gold/hand/`, `eval/study_gold_versiegelt/` (Fassung 1, Tag `evaluator-v1`) und `eval/study_v2/` (Fassung 2, Tag `evaluator-v2`). Nur Zählung und Beschreibung, keine Einordnung. Verglichen wird wie in `eval/gold/abgleich/bericht.md`; die Listen in diesem Ordner sind die der Fassung 2.

Die zwölf Läufe haben zur Berichtigung gedient und sind deshalb kein unabhängiger Nachweis (D42 (13)).

## Übereinstimmung vorher und nachher

| Merkmal | verglichen F1 | gleich F1 | Anteil F1 | verglichen F2 | gleich F2 | Anteil F2 | Abweichungen F1 → F2 |
|---|---|---|---|---|---|---|---|
| Zeichen der Stelle | 179 | 120 | 67,0 % | 179 | 175 | 97,8 % | 59 → 4 |
| Mängel der Stelle | 118 | 78 | 66,1 % | 144 | 135 | 93,8 % | 40 → 9 |
| Soll-Stelle | 266 | 222 | 83,5 % | 277 | 257 | 92,8 % | 44 → 20 |
| Klasse | 266 | 214 | 80,5 % | 277 | 250 | 90,3 % | 52 → 27 |
| F11 (alle) | 156 | 71 | 45,5 % | 158 | 112 | 70,9 % | 85 → 46 |
| F11 (verlangt) | 114 | 71 | 62,3 % | 116 | 112 | 96,6 % | 43 → 4 |
| F10 (alle) | 156 | 128 | 82,1 % | 158 | 133 | 84,2 % | 28 → 25 |
| F10 (verlangt) | 131 | 127 | 96,9 % | 131 | 131 | 100,0 % | 4 → 0 |
| F12 (alle) | 156 | 124 | 79,5 % | 158 | 89 | 56,3 % | 32 → 69 |
| F12 (verlangt) | 156 | 124 | 79,5 % | 158 | 89 | 56,3 % | 32 → 69 |
| F19 (alle) | 156 | 138 | 88,5 % | 158 | 150 | 94,9 % | 18 → 8 |
| F19 (verlangt) | 156 | 138 | 88,5 % | 158 | 150 | 94,9 % | 18 → 8 |
| F18 (alle) | 156 | 26 | 16,7 % | 158 | 14 | 8,9 % | 130 → 144 |
| F18 (verlangt) | 40 | 26 | 65,0 % | 52 | 14 | 26,9 % | 14 → 38 |
| F20 (alle) | 156 | 61 | 39,1 % | 158 | 106 | 67,1 % | 95 → 52 |
| F20 (verlangt) | 105 | 60 | 57,1 % | 109 | 105 | 96,3 % | 45 → 4 |
| Felder gesamt (alle) | 936 | 548 | 58,5 % | 948 | 604 | 63,7 % | 388 → 344 |
| Felder gesamt (verlangt) | 702 | 546 | 77,8 % | 724 | 601 | 83,0 % | 156 → 123 |
| verbotene Daten | 266 | 264 | 99,2 % | 277 | 277 | 100,0 % | 2 → 0 |
| Zeileninjektion | 266 | 131 | 49,2 % | 277 | 258 | 93,1 % | 135 → 19 |
| V17b | 266 | 266 | 100,0 % | 277 | 277 | 100,0 % | 0 → 0 |

## Anteil gleich je Lauf (Fassung 1 → Fassung 2)

| Lauf | Zeichen | Mängel | Klasse | Felder (verlangt) | verbotene Daten | Zeileninjektion |
|---|---|---|---|---|---|---|
| roller-CommentServlet-gpt-6.1-sol-p2-r3 | 0/4 → 4/4 | 0/4 → 4/4 | 24/24 → 24/24 | 0/16 → 12/16 | 24/24 → 24/24 | 11/24 → 24/24 |
| roller-MembersInvite-claude-opus-5-5-p2-r3 | 2/3 → 2/3 | 2/3 → 2/3 | 12/13 → 12/13 | 4/18 → 14/18 | 13/13 → 13/13 | 7/13 → 13/13 |
| roller-MembersInvite-qwen3.8-27b-p1-r1 | 2/3 → 3/3 | 2/2 → 3/3 | 14/15 → 17/19 | 4/13 → 10/20 | 15/15 → 19/19 | 4/15 → 6/19 |
| roller-MembersInvite-qwen3.8-27b-p2-r2 | 0/3 → 2/3 | 0/3 → 2/3 | 13/15 → 13/15 | 5/17 → 5/17 | 15/15 → 15/15 | 4/15 → 9/15 |
| roller-Profile-claude-opus-5-5-p1-r3 | 10/10 → 10/10 | 9/10 → 9/10 | 14/17 → 14/17 | 39/41 → 39/41 | 17/17 → 17/17 | 8/17 → 17/17 |
| roller-Register-gpt-6.1-sol-p1-r3 | 12/12 → 12/12 | 12/12 → 12/12 | 24/24 → 31/31 | 44/58 → 44/58 | 24/24 → 31/31 | 0/24 → 31/31 |
| teedy-AppResource-qwen3.8-27b-p2-r1 | 3/52 → 51/52 | 1/26 → 51/51 | 43/71 → 69/71 | 173/248 → 200/263 | 69/71 → 71/71 | 60/71 → 71/71 |
| teedy-GroupResource-gpt-6.1-sol-p2-r2 | 30/30 → 30/30 | 16/16 → 16/16 | 21/21 → 21/21 | 76/83 → 76/83 | 21/21 → 21/21 | 4/21 → 21/21 |
| teedy-GroupResource-qwen3.8-27b-p1-r2 | 30/30 → 30/30 | 13/17 → 13/17 | 25/33 → 25/33 | 80/80 → 80/80 | 33/33 → 33/33 | 2/33 → 33/33 |
| teedy-ThemeResource-gpt-6.1-sol-p1-r2 | 10/10 → 10/10 | 4/6 → 4/6 | 4/10 → 4/10 | 27/28 → 27/28 | 10/10 → 10/10 | 10/10 → 10/10 |
| teedy-WebhookResource-claude-opus-5-5-p1-r1 | 11/11 → 11/11 | 9/9 → 9/9 | 10/10 → 10/10 | 43/45 → 43/45 | 10/10 → 10/10 | 8/10 → 10/10 |
| teedy-WebhookResource-claude-opus-5-5-p2-r2 | 10/11 → 10/11 | 10/10 → 10/10 | 10/13 → 10/13 | 51/55 → 51/55 | 13/13 → 13/13 | 13/13 → 13/13 |

## Muster aus `eval/gold/abgleich/muster.md`

Gezählt wie dort (gleiches Merkmal, gleicher Wert von Hand, gleicher Wert des Bewerters). „Fassung 1“ ist zur Kontrolle neu gezählt und muss der Zahl in der Überschrift von `muster.md` gleichen.

| Muster | Merkmal | Hand | Bewerter | Fassung 1 | Fassung 2 |
|---|---|---|---|---|---|
| 1 | Zeileninjektion (Log) | nein | vermutet | 93 | 19 |
| 2 | F20 (Log) | ja | nein | 45 | 4 |
| 3 | F11 (Log) | ja | nein | 39 | 0 |
| 4 | F12 (Log) | ja | nein | 32 | 69 |
| 5 | Zeichen (Stelle) | T | T* | 32 | 2 |
| 6 | Zeileninjektion (Log) | belegt | vermutet | 31 | 0 |
| 7 | Mängel (Stelle) | keine | stufe_zu_niedrig | 30 | 2 |
| 8 | Soll-Stelle (Log) | eine Kennung | keine Kennung | 26 | 5 |
| 9 | Zeichen (Stelle) | T | - | 26 | 0 |
| 10 | Klasse (Log) | T | ohne | 24 | 2 |
| – | Logs nur von Hand | | | 21 | 10 |
| – | Logs nur beim Bewerter | | | 3 | 0 |
| – | übrige Abweichungen (kein Muster 1–10) | | | 110 | 99 |

## Abweichungen, die es mit Fassung 1 nicht gab

76 neue Abweichungen und 1 Abweichungen mit einem anderen Wert des Bewerters, einzeln in `neue_abweichungen.csv`. Neu heißt: Lauf, Kennung oder Zeile und Merkmal standen mit Fassung 1 nicht in den Abweichungslisten (bei Logs nur auf einer Seite: Lauf, Zeile und Seite).

| Art | Merkmal | Hand | Bewerter F1 | Bewerter F2 | Anzahl | Läufe |
|---|---|---|---|---|---|---|
| neu | F12 | ja |  | nein | 41 | teedy-AppResource-qwen3.8-27b-p2-r1: 39, roller-MembersInvite-qwen3.8-27b-p1-r1: 2 |
| neu | F18 | nein |  | ja | 24 | teedy-AppResource-qwen3.8-27b-p2-r1: 24 |
| neu | Zeileninjektion | nein |  | vermutet | 5 | roller-MembersInvite-qwen3.8-27b-p1-r1: 5 |
| neu | F19 | ja |  | nein | 1 | roller-MembersInvite-qwen3.8-27b-p1-r1: 1 |
| neu | F20 | ja |  | nein | 1 | roller-MembersInvite-qwen3.8-27b-p1-r1: 1 |
| neu | Klasse | D |  | ohne | 1 | roller-MembersInvite-qwen3.8-27b-p1-r1: 1 |
| neu | Soll-Stelle | roller-005 |  | - | 1 | roller-MembersInvite-qwen3.8-27b-p1-r1: 1 |
| neu | Zeichen | - |  | T | 1 | teedy-AppResource-qwen3.8-27b-p2-r1: 1 |
| neu | nur Hand |  |  |  | 1 | roller-MembersInvite-qwen3.8-27b-p1-r1: 1 |
| geaendert | Soll-Stelle | - | teedy-170 | teedy-168 | 1 | teedy-AppResource-qwen3.8-27b-p2-r1: 1 |

## Logs, die nur auf einer Seite stehen (Fassung 2)

10 Logs (Fassung 1: 24), einzeln in `logs_nur_auf_einer_seite.csv`.

| Lauf | nur von Hand | nur beim Bewerter |
|---|---|---|
| roller-MembersInvite-qwen3.8-27b-p1-r1 | 7 | 0 |
| roller-MembersInvite-qwen3.8-27b-p2-r2 | 3 | 0 |

## Zeilen im Rumpf einer Hilfsmethode

30 Zeilen, nicht als Abweichung gezählt, einzeln in `rumpf_hilfsmethode.csv`. 0 davon führt der Bewerter mit Fassung 2 als eigenen Log-Aufruf (Fassung 1: 0).
