# Vorlagen der Handprüfung (Goldstichprobe)

Je gezogenem Lauf (`eval/gold/stichprobe.md`) eine Datei `<Lauf-ID>.xlsx` mit zwei Blättern:

- **Stellen:** alle Soll-Stellen der Datei aus der eingefrorenen Annotation (Kennung, Zeile im Original, Ereignistyp, bedingt), dazu leere Spalten für Zeichen (T, T*, -) und Mängel.
- **Logs:** alle Log-Anweisungen der Ausgabe mit Zeile und vollständigem Text, dazu leere Spalten für Soll-Stelle, Klasse, F11, F10, F12, F19, F18, F20, verbotene Daten und Zeileninjektion.

Die Vorlagen enthalten keine Ergebnisse des Bewerters. Die Log-Anweisungen sind mit einem einfachen Textmuster gesucht (Aufruf von trace, debug, info, warn, error oder fatal an einem Objekt), unabhängig vom Parser des Bewerters. Eine Zeile, die kein Log ist, wird bei der Kodierung gestrichen. Aufrufe von Hilfsmethoden stehen nicht als eigene Zeile darin, nur die Log-Anweisung in ihrem Rumpf.

Die Vorlagen werden zuerst leer abgelegt und später ausgefüllt (D41 (4)).
