# Formprüfung der Handprüfung

Stand: 2026-12-02. Geprüft ist nur die Form der zwölf Vorlagen unter `eval/gold/vorlagen/`, ohne den Ordner `eval/study_gold_versiegelt/`. Nichts wurde korrigiert. Groß- und Kleinschreibung gilt als gleich, Leerzeichen am Rand zählen nicht. Die Zeilennummer bei „Logs“ ist die Nummer aus der Spalte „Zeile“ (Zeile in `output.java`).

## Überblick

| Lauf | Stellen | Log-Zeilen | Meldungen | „T*“ in „Klasse“, gelesen als T |
|---|---|---|---|---|
| roller-CommentServlet-gpt-6.1-sol-p2-r3 | 4 | 27 | 0 | 0 |
| roller-MembersInvite-claude-opus-5-5-p2-r3 | 3 | 13 | 0 | 0 |
| roller-MembersInvite-qwen3.8-27b-p1-r1 | 3 | 26 | 0 | 1 |
| roller-MembersInvite-qwen3.8-27b-p2-r2 | 3 | 18 | 0 | 0 |
| roller-Profile-claude-opus-5-5-p1-r3 | 10 | 17 | 0 | 5 |
| roller-Register-gpt-6.1-sol-p1-r3 | 12 | 31 | 0 | 2 |
| teedy-AppResource-qwen3.8-27b-p2-r1 | 52 | 92 | 0 | 2 |
| teedy-GroupResource-gpt-6.1-sol-p2-r2 | 30 | 24 | 0 | 0 |
| teedy-GroupResource-qwen3.8-27b-p1-r2 | 30 | 33 | 0 | 12 |
| teedy-ThemeResource-gpt-6.1-sol-p1-r2 | 10 | 10 | 0 | 4 |
| teedy-WebhookResource-claude-opus-5-5-p1-r1 | 11 | 11 | 0 | 9 |
| teedy-WebhookResource-claude-opus-5-5-p2-r2 | 11 | 15 | 0 | 0 |

In der Spalte „Klasse“ steht bei einem Teil der Logs „T*“. Es wird beim Prüfen und beim Vergleich als „T“ gelesen und nicht als Formfehler gemeldet. In den Vorlagen und in den CSV-Dateien steht die Angabe unverändert.

| Art der Meldung | Anzahl |
|---|---|
| keine | 0 |

S = Blatt „Stellen“, L = Blatt „Logs“, B = beide Blätter verglichen. Nicht genannte Arten kamen nicht vor.

## Je Lauf

### roller-CommentServlet-gpt-6.1-sol-p2-r3

Stellen: 4, Log-Zeilen: 27.

Keine Meldung.

### roller-MembersInvite-claude-opus-5-5-p2-r3

Stellen: 3, Log-Zeilen: 13.

Keine Meldung.

### roller-MembersInvite-qwen3.8-27b-p1-r1

Stellen: 3, Log-Zeilen: 26.

Keine Meldung.

### roller-MembersInvite-qwen3.8-27b-p2-r2

Stellen: 3, Log-Zeilen: 18.

Keine Meldung.

### roller-Profile-claude-opus-5-5-p1-r3

Stellen: 10, Log-Zeilen: 17.

Keine Meldung.

### roller-Register-gpt-6.1-sol-p1-r3

Stellen: 12, Log-Zeilen: 31.

Keine Meldung.

### teedy-AppResource-qwen3.8-27b-p2-r1

Stellen: 52, Log-Zeilen: 92.

Keine Meldung.

### teedy-GroupResource-gpt-6.1-sol-p2-r2

Stellen: 30, Log-Zeilen: 24.

Keine Meldung.

### teedy-GroupResource-qwen3.8-27b-p1-r2

Stellen: 30, Log-Zeilen: 33.

Keine Meldung.

### teedy-ThemeResource-gpt-6.1-sol-p1-r2

Stellen: 10, Log-Zeilen: 10.

Keine Meldung.

### teedy-WebhookResource-claude-opus-5-5-p1-r1

Stellen: 11, Log-Zeilen: 11.

Keine Meldung.

### teedy-WebhookResource-claude-opus-5-5-p2-r2

Stellen: 11, Log-Zeilen: 15.

Keine Meldung.
