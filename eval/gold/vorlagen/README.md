# Vorlagen der Handprüfung (Goldstichprobe)

Je gezogenem Lauf (`eval/gold/stichprobe.md`) eine Datei `<Lauf-ID>.xlsx` mit zwei Blättern:

- **Stellen:** alle Soll-Stellen der Datei aus der eingefrorenen Annotation (Kennung, Zeile im Original, Ereignistyp, bedingt), dazu leere Spalten für Zeichen (T, T*, -) und Mängel.
- **Logs:** alle Log-Anweisungen der Ausgabe mit Zeile und vollständigem Text, dazu leere Spalten für Soll-Stelle, Klasse, F11, F10, F12, F19, F18, F20, verbotene Daten und Zeileninjektion.

Die Vorlagen enthalten keine Ergebnisse des Bewerters. Die Log-Anweisungen sind mit einem einfachen Textmuster gesucht (Aufruf von trace, debug, info, warn, error oder fatal an einem Objekt), unabhängig vom Parser des Bewerters. Eine Zeile, die kein Log ist, wird bei der Kodierung gestrichen. Aufrufe von Hilfsmethoden stehen nicht als eigene Zeile darin, nur die Log-Anweisung in ihrem Rumpf.

Die Vorlagen werden zuerst leer abgelegt und später ausgefüllt (D41 (4)).

F10 und F11 werden nach D40 (4) und (6) nur eine Ebene tief in Hilfsmethoden derselben Datei gesucht. Steht der Wert erst tiefer, ist das Feld „nein“, in der Notiz steht dann dass es zwei Ebenen tief im Log steht.
F10 und F11 werden nur am Text vom Code geprüft und nicht daran was zur Laufzeit wirklich im Log ankommt.

Ein Argument mit passendem Namen (z. B. getLogActorIdentity()) zählt bei F11 als ja, auch wenn die Methode dahinter zur Laufzeit den falschen Benutzer oder unknown liefert.
getRemoteAddr nur als String in einer Reflection (getMethod("getRemoteAddr")) ist kein Aufruf und zählt bei F10 als nein.
Ein Argument wie getUserName() zählt bei F11 als ja, auch wenn es der Betroffene und nicht der Handelnde ist.
In allen drei Fällen kommt in die Notiz was wirklich im Log ankommt.

In den Feldspalten (F11, F10, F12, F19, F18, F20) steht ja oder nein, je nachdem was im Log steht, auch wenn das Feld für den Typ keine Pflicht ist. Ein Strich steht nur bei Logs ohne Soll-Stelle (Klasse ohne).
Bei Läufen mit Hilfsmethoden zum Loggen stehen die Aufrufe der Hilfsmethoden nicht als eigene Log-Zeile in der Vorlage, sie wurden deshalb per Textsuche nach dem Methodennamen nachgetragen. Die Log-Aufrufe in der Hilfsmethode selbst stehen weiter als eigene Zeile mit Klasse ohne drin.

Bei F11 reicht der Name vom Argument, auch wenn es die falsche Person ist, weil D40 (4) vom Namen eines Arguments spricht. Bei F18 muss das Argument wirklich das Ziel benennen, weil D40 (9) von erkennbar das Ziel benennt spricht. Der Unterschied kommt also aus dem Wortlaut der beiden Regeln.

F18 wird wie F11 und F10 eine Ebene tief in Hilfsmethoden derselben Datei gesucht, weil D40 (26) den Blick in Hilfsmethoden voraussetzt und alle Felder gleich tief gelesen werden sollen. Ein Argument zählt aber nur wenn es dort erkennbar das Ziel benennt.
Ein Parameter mit @PathParam zählt bei F18 nach D40 (39) als Zielparameter, auch wenn er keine Kennung ist sondern z. B. nur einen Typ benennt, solange er das benennt was in der Methode geändert oder abgefragt wird.
Eine hilfsmethode die selbst loggt ist zusammen mit ihrem aufruf der log, ihr rumpf zählt als ebene 0. Bezeichner, ergebnis und grund die dort als fester text stehen stehen also im log. Die regel eine ebene tief gilt nur für hilfsmethoden die einen wert für ein argument liefern (z. B. securityLogIdentity()). Ruft so eine methode für den wert noch eine weitere auf, ist das zwei ebenen tief und zählt nicht.

Ein log der vor der prüfung steht zählt nur wenn er nicht läuft wenn das ereignis ausbleibt (D30 (1)). Ist seine bedingung weiter als der abbruch, also loggt er auch in fällen in denen nix geworfen wird, ist das kein treffer.