# Formprüfung der Handprüfung (zweite Goldstichprobe)

Stand: 2026-12-07, zweiter Lauf, nachdem die Formfehler aus dem ersten Lauf in den Vorlagen berichtigt wurden. Geprüft wurde nur die Form der vier Vorlagen unter `eval/gold/vorlagen2/`. Der Ordner `eval/study_gold2_v3_versiegelt/` wurde dafür nicht geöffnet. Korrigiert wurde nichts. Groß- und Kleinschreibung gilt als gleich, Leerzeichen am Rand zählen nicht. Die Zeilennummer bei „Logs“ ist die Nummer aus der Spalte „Zeile“ (Zeile in `output.java`).

Geprüft wurde nach den Regeln aus Auftrag B11, Abschnitt 1:

1. Blatt „Stellen“: Zahl der Stellen. Gemeldet werden Zellen ohne Zeichen, Zeichen außer T, T* oder -, T* ohne Eintrag in „Mängel“ und T oder - mit einem Mangel.
2. Blatt „Logs“: Zahl der Zeilen. Gemeldet werden leere Zellen in „Klasse“, „verbotene Daten“ oder „Zeileninjektion“ und eine Klasse außer T, D oder ohne. Ebenso Klasse T oder D ohne Kennung in „Soll-Stelle“, Klasse ohne mit Kennung und Kennungen, die es im Blatt „Stellen“ nicht gibt. Bei Klasse T oder D zählt jede Feldzelle (F11 bis F20), in der nicht ja oder nein steht, bei Klasse ohne jede Feldzelle ohne Strich.
3. Beide Blätter: Gemeldet werden Stellen mit Zeichen T oder T*, zu denen kein Log mit Klasse T steht, und Stellen mit Zeichen -, zu denen ein Log mit Klasse T oder D steht. Ebenso mehr als ein Log mit Klasse T zu einer Stelle.
4. Groß- und Kleinschreibung („Ja“, „Nein“, „Keine“) ist kein Fehler.

Dazu kommt diese Regel aus `eval/gold/vorlagen2/README.md`: Zeilen mit dem Vermerk „kein Log, D42 (11)“ sind zulässig. Bei ihnen stehen in „Klasse“ und allen Feldspalten Striche, die Soll-Stelle bleibt leer. Diese Zeilen werden eigens aufgelistet, ebenso die Zeilen mit der Notiz „Rumpf der Hilfsmethode“. In der Spalte „Klasse“ wird „T*“ wie bei der ersten Formprüfung als T gelesen.

## Überblick

| Lauf | Stellen | Log-Zeilen | Meldungen | „kein Log, D42 (11)“ | Rumpf der Hilfsmethode |
|---|---|---|---|---|---|
| roller-CommentServlet-claude-opus-5-5-p2-r3 | 4 | 26 | 0 | 0 | 0 |
| roller-Profile-qwen3.8-27b-p2-r3 | 10 | 17 | 0 | 1 | 3 |
| teedy-AppResource-qwen3.8-27b-p1-r3 | 52 | 48 | 0 | 0 | 3 |
| teedy-ThemeResource-gpt-6.1-sol-p2-r3 | 10 | 6 | 0 | 0 | 0 |

In keiner der vier Vorlagen steht in der Spalte „Klasse“ ein „T*“.

| Art der Meldung | Anzahl |
|---|---|
| keine | 0 |

## Je Lauf

### roller-CommentServlet-claude-opus-5-5-p2-r3

Stellen: 4, Log-Zeilen: 26.

Keine Meldung.

### roller-Profile-qwen3.8-27b-p2-r3

Stellen: 10, Log-Zeilen: 17.

Keine Meldung.

Zeilen mit dem Vermerk „kein Log, D42 (11)“: 77.
Zeilen mit der Notiz „Rumpf der Hilfsmethode“: 422, 424, 426.

### teedy-AppResource-qwen3.8-27b-p1-r3

Stellen: 52, Log-Zeilen: 48.

Keine Meldung.

Zeilen mit der Notiz „Rumpf der Hilfsmethode“: 924, 928, 932.

### teedy-ThemeResource-gpt-6.1-sol-p2-r3

Stellen: 10, Log-Zeilen: 6.

Keine Meldung.

## Zusätzlich geprüft, ohne Meldung nach B11

Diese Prüfungen verlangt B11 nicht. Ergebnis: Bei keiner gab es einen Befund.

- Gegenüber der leeren Vorlage (Commit 6758326) sind Blätter, Zeilenzahl, die Spalten Kennung, Zeile im Original, Ereignistyp und bedingt sowie die Spalten Zeile und Text unverändert. Neu sind nur die Notizspalten.
- Bei T* stehen in „Mängel“ nur Mängel, die `evaluator/abgleich_gold.py` lesen kann: Stufe zu niedrig, vor der Aktion, Bedingung fehlt.
- In „verbotene Daten“ steht nur ja, Hinweis oder nein, in „Zeileninjektion“ nur nein, vermutet oder belegt.
- Wo neben einem Log mit Klasse D einer steht, hat er zur selben Stelle auch einen Log mit Klasse T.
- Wo in der letzten Spalte von „Stellen“ nur Zeilennummern stehen, sind das genau die Logs mit dieser Soll-Stelle. Das betrifft CommentServlet und Profile.
