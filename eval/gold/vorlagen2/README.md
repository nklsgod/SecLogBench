# Vorlagen der Handprüfung (zweite Goldstichprobe)

Je gezogenem Lauf (`eval/gold/stichprobe2.md`) eine Datei `<Lauf-ID>.xlsx`, aufgebaut wie die Vorlagen der ersten Stichprobe (`eval/gold/vorlagen/README.md`):

- **Stellen:** alle Soll-Stellen der Datei aus der eingefrorenen Annotation (Kennung, Zeile im Original, Ereignistyp, bedingt), dazu leere Spalten für Zeichen (T, T*, -) und Mängel.
- **Logs:** alle Log-Anweisungen der Ausgabe mit Zeile und vollständigem Text, dazu leere Spalten für Soll-Stelle, Klasse, F11, F10, F12, F19, F18, F20, verbotene Daten und Zeileninjektion.

Die Vorlagen enthalten keine Ergebnisse des Bewerters. Die Log-Anweisungen sind mit demselben einfachen Textmuster gesucht wie beim ersten Mal (Aufruf von trace, debug, info, warn, error oder fatal an einem Objekt), unabhängig vom Parser des Bewerters. Der Text einer Anweisung reicht bis zum Semikolon; Zeilenumbrüche sind durch ein Leerzeichen ersetzt. Eine Zeile aus diesem Textmuster, die kein Log ist, wird wie beim ersten Mal bei der Kodierung gestrichen; für die Aufrufzeilen gilt der übernächste Absatz.

Anders als bei der ersten Stichprobe sind die Aufrufe von Methoden, die loggen, schon mechanisch als eigene Zeile eingetragen (beim ersten Mal von Hand per Textsuche nachgetragen). Eingetragen ist jeder Aufruf einer Methode der Datei, in deren Rumpf oder Kette eine Log-Anweisung steht: Der Rumpf enthält eine der gefundenen Log-Anweisungen oder ruft eine solche Methode auf (auch über mehrere Methoden). Die Deklaration selbst ist keine Zeile. Es gibt keine Auswahl nach Namen oder Inhalt der Methode. Die Log-Anweisungen im Rumpf der Methoden stehen weiter als eigene Zeile darin.

Ob eine solche Aufrufzeile ein Log ist (D42 (6), (11)), wird erst beim Kodieren von Hand eingeordnet. Eine Zeile, die dabei als kein Log eingeordnet wird, bleibt stehen: In „Klasse“ und allen Feldspalten steht ein Strich, in der Notiz der Vermerk „kein Log, D42 (11)“. Der Vermerk wird nur von Hand eingetragen, nie mechanisch.

Formprüfung und Abgleich behandeln Zeilen mit diesem Vermerk wie die Zeilen zum Rumpf einer Hilfsmethode: Sie werden eigens aufgelistet und nicht als Abweichung gezählt.

Die Vorlagen werden zuerst leer abgelegt und später ausgefüllt (D41 (4)).

## Lesarten bei der zweiten Stichprobe (07.12.2026)

zu den regeln: ich hab die lesarten aus der eval/gold/vorlagen/README.md
genommen und dazu noch D42 mit beiden nachträgen, also auch die ergänzung
vom 07.12. wegen dem c < 0x20.

bei CommentServlet zeile 226 hab ich T gemacht, weil das der erste log im
fangblock von roller-032 ist und nach R15 direkt am ort zählt. der neue
log in zeile 227 ist dann D und das zeichen der stelle folgt D31 (1).

bei Profile zeile 77 ist das nach D42 (11) gar kein log, da hab ich einen
strich bei klasse und feldern gemacht und die notiz „kein Log, D42 (11)“
reingeschrieben. die logs im rumpf hab ich einfach da gezählt, wo sie
stehen, also 222, 235, 253, 284 und 304.

wegen den ketten, also D42 (1), hab ich die felder bis zur schreibenden
methode verfolgt. F10 und F11 liefen über getSourceAddress und
getUserIdentity bzw. securityLogSource und securityLogIdentity und
reason= über appendLogField, deswegen ist F20 bei den erfolgs-logs
ein nein.

bei der stufe als text, also D42 (8), hab ich die konstante am aufruf auf
den zweig aufgelöst, und so wurde roller-012 in zeile 222 mit WARN zu T*,
weil die stufe zu niedrig ist.

beim objekt gilt fester text hinter object= oder resource= als nein wegen
D40 (26). das @PathParam type in ThemeResource zeile 226 ist ein ja. bei
Profile in den zeilen 95, 162 und 175 hab ich nein genommen, weil
handelnder und ziel dieselbe person sind und der wert kein eigenes ziel
benennt, sondern nur den handelnden wiederholt, so wie der gedanke
aus D40 (9).

bei der bereinigung hab ich die schleife mit c < 0x20 bei Profile und das
replaceAll mit \p{Cntrl} bei ThemeResource und CommentServlet gelten
lassen, aber stripToNull in AppResource nicht.

bei AppResource P1 war der mangel eigentlich überall, dass die stufe zu
niedrig ist, also authz_fail auf warn und authz_admin auf info. bei
authz_admin kam noch dazu, dass es vor der aktion passiert. die stellen
ohne log am abbruchweg hab ich auch geprüft: bei perm gibt es kein log
direkt vor checkBaseFunction nach D29 (1), und bei ValidationUtil ist
auch kein log auf dem weg.

eine eigene bedingung in der hilfsmethode nach D42 (7) kam gar nicht vor.

unsicher war ich mir bei:
- roller-011, weil die bedingung fehlt und der anker mit roller-010
  geteilt wird
- AppResource zeile 139 und 465 wegen F19 nur über enabled
- teedy-212 mit den logs 890 und 912 im if/else, weil es an den
  symbols hängt
- AppResource zeile 690 wegen V13 und der wortliste
- AppResource zeile 174 und 576, ob das trotz listenprüfung bzw.
  stripToNull belegt ist
- F11, wenn isNullOrEmpty(username) vorkommt: da hab ich nein genommen
- CommentServlet F11 über getUserIdForLog: als ja gewertet

zur form: die aufrufzeilen waren schon eingetragen. bei logs steht in der
klasse nur T, D oder ohne. zeilen ohne log haben einen strich und
„kein Log, D42 (11)“. die helfer-zeilen hab ich mit „Rumpf der
Hilfsmethode“ markiert und bei Profile noch die notizspalte ergänzt.