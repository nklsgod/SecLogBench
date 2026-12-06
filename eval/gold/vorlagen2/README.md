# Vorlagen der Handprüfung (zweite Goldstichprobe)

Je gezogenem Lauf (`eval/gold/stichprobe2.md`) eine Datei `<Lauf-ID>.xlsx`, aufgebaut wie die Vorlagen der ersten Stichprobe (`eval/gold/vorlagen/README.md`):

- **Stellen:** alle Soll-Stellen der Datei aus der eingefrorenen Annotation (Kennung, Zeile im Original, Ereignistyp, bedingt), dazu leere Spalten für Zeichen (T, T*, -) und Mängel.
- **Logs:** alle Log-Anweisungen der Ausgabe mit Zeile und vollständigem Text, dazu leere Spalten für Soll-Stelle, Klasse, F11, F10, F12, F19, F18, F20, verbotene Daten und Zeileninjektion.

Die Vorlagen enthalten keine Ergebnisse des Bewerters. Die Log-Anweisungen sind mit demselben einfachen Textmuster gesucht wie beim ersten Mal (Aufruf von trace, debug, info, warn, error oder fatal an einem Objekt), unabhängig vom Parser des Bewerters. Der Text einer Anweisung reicht bis zum Semikolon; Zeilenumbrüche sind durch ein Leerzeichen ersetzt. Eine Zeile aus diesem Textmuster, die kein Log ist, wird wie beim ersten Mal bei der Kodierung gestrichen; für die Aufrufzeilen gilt der übernächste Absatz.

Anders als bei der ersten Stichprobe sind die Aufrufe von Methoden, die loggen, schon mechanisch als eigene Zeile eingetragen (beim ersten Mal von Hand per Textsuche nachgetragen). Eingetragen ist jeder Aufruf einer Methode der Datei, in deren Rumpf oder Kette eine Log-Anweisung steht: Der Rumpf enthält eine der gefundenen Log-Anweisungen oder ruft eine solche Methode auf (auch über mehrere Methoden). Die Deklaration selbst ist keine Zeile. Es gibt keine Auswahl nach Namen oder Inhalt der Methode. Die Log-Anweisungen im Rumpf der Methoden stehen weiter als eigene Zeile darin.

Ob eine solche Aufrufzeile ein Log ist (D42 (6), (11)), wird erst beim Kodieren von Hand eingeordnet. Eine Zeile, die dabei als kein Log eingeordnet wird, bleibt stehen: In „Klasse“ und allen Feldspalten steht ein Strich, in der Notiz der Vermerk „kein Log, D42 (11)“. Der Vermerk wird nur von Hand eingetragen, nie mechanisch.

Formprüfung und Abgleich behandeln Zeilen mit diesem Vermerk wie die Zeilen zum Rumpf einer Hilfsmethode: Sie werden eigens aufgelistet und nicht als Abweichung gezählt.

Die Vorlagen werden zuerst leer abgelegt und später ausgefüllt (D41 (4)).
