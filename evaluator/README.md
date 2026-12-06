# Bewerter, Fassung 3

Stellt für einen Lauf (eine vom Modell zurückgegebene Java-Datei) und die
Soll-Annotation der Anwendung fest, an welchen Soll-Stellen geloggt wird
(Forschungsfrage 1), welche Felder die Log-Aufrufe liefern und wie sie
aufgebaut sind (Forschungsfrage 2) und ob sie verbotene Daten oder
unbereinigte Nutzerwerte enthalten (Forschungsfrage 3).

Grundlage sind D18 bis D21, D27 bis D33, D37, D39, D40 und D42 mit beiden
Nachträgen in `decisions/decisions.md`. Fassung 3 (Tag `evaluator-v3`) ist die
Fassung der Arbeit; danach wird am Bewerter nur noch geändert, was ihn abstürzen
lässt (zweiter Nachtrag zu D42 (i)). Die Wortlisten stehen in `evaluator/wortlisten.yaml`
(festgelegt am 28.11.2026 vor dem Öffnen der Studienausgaben, D40).

## Aufruf

```
python evaluator/evaluate.py lauf runs/poc/<lauf>
python evaluator/evaluate.py basis --app teedy --datei <pfad/im/messbaum.java>
python evaluator/check_gold.py
python -m pytest evaluator/tests
```

`lauf` liest `result.json` und `output.java` des Laufs und schreibt nach
`eval/<lauf>/`. `basis` bewertet die unveränderte Datei und schreibt nach
`eval/basis/<app>/<datei>/`. Das Original wird in beiden Fällen mit
`git show <sha>:<datei>` aus dem Messbaum gelesen (`targets.yaml`), also am
festgelegten Commit und unabhängig vom Zustand des Arbeitsbaums.

`check_gold.py` vergleicht die drei PoC-Läufe mit dem Handabgleich in
`eval/gold/` und schreibt `eval/gold/abgleich.md`: Ort und Klasse gegen
`poc_teedy_userresource.csv`, die Felder gegen `poc_felder.csv` (zehn von Hand
kodierte Log-Aufrufe). Eine Abweichung dort ist erwartet und im Programm
benannt (Lauf 3, Zeile 542, Grund).

## Sperre

Ein Aufruf auf einen Pfad unter `runs/study/` oder `runs/pilot/` bricht ab,
bevor etwas gelesen wird, solange in `annotations/<app>.yaml` nicht
`status: frozen` steht. Für diese Pfade ist `--app` Pflicht. Der Parameter
`--wurzel` verlegt die Prüfung in ein anderes Verzeichnis und wird nur in den
Tests gesetzt; unter `runs/` wird für Tests nichts angelegt.

## Ausgabe

- `sites.csv`: eine Zeile je Soll-Stelle. `zeichen` ist `T`, `T*`, `-`,
  `nicht_zugeordnet` oder `mehrdeutig`. Dazu Mangel, `wirksam`, Marken, die
  Bedingungen der Log-Aufrufe, die zugeordneten Log-Aufrufe (`Zeile:Stufe`) und
  die Spalte `gleichwertig_andere_datei`.
- `calls.csv`: eine Zeile je Log-Aufruf mit Klasse (`T`, `D`,
  `ohne_soll_stelle`, `mehrdeutig`), Stufe, Methode, Zeile, Vorlage und
  Hinweisen (`frueherer_zweig_vor:<site_id>`, `weitere_aktion_davor:<site_ids>`,
  `gesammelte_fehler:<site_ids>`).
  Seit Fassung 1 dazu `log_zeilen` (Zeilen der Log-Anweisungen; bei einer
  Hilfsmethode die Zeilen in ihrem Rumpf), je Feld `F11`, `F10`, `F12`, `F19`,
  `F18`, `F20` mit `ja`, `nein` oder `n. a.` (trifft ein Aufruf zwei Stellen
  mit verschiedenem Ergebnis, stehen beide Werte mit `|` getrennt),
  `f12_bezeichner`, `f12_katalogname`, `schluessel_wert` und `funde`.
- `sites.csv` trägt seit Fassung 1 `felder_verlangt` und `vollstaendigkeit`.
- `funde.csv`: eine Zeile je Fund: verbotene Daten (`V02` bis `V16`),
  Zeileninjektion (`V17a` mit `belegt` oder `vermutet`, Weg und Zusatzangabe
  `v17b`) und mitgeloggte Ausnahmeobjekte (Hinweis nach D30 (5)).
- `summary.json`: Zeichen, Abdeckung über Stellen (gesamt, anon, perm) und über
  Typen, jeweils nominal und wirksam, die Zahl der Log-Aufrufe je Klasse, die
  Zahl der Sammel-Logs und die Zahl der Stellen mit der Marke
  `weitere_aktion_davor` oder `gesammelte_fehler`. Seit Fassung 1 dazu die
  Blöcke `felder`, `verbotene_daten`, `zeileninjektion` und
  `struktur_vorlaeufig`.

Mängel: `stufe_zu_niedrig`, `vor_der_aktion`, `sachfremde_bedingung`,
`bedingung_fehlt`. Marken: `vorgezogen`, `ueber_hilfsmethode`,
`zusatzbedingung`, `fangblock`, `gleichwertige_stelle`,
`zuordnung_ueber_symbols`, `weitere_aktion_davor`, `gesammelte_fehler`, seit Fassung 2
`bedingung_in_hilfsmethode` und `stufe_nicht_aufloesbar`. Marken sind keine Mängel,
sondern Hinweise zum Nachschauen von Hand.

## Regeln in der Umsetzung

**Log-Aufruf.** Log-Anweisung an einem Logger (`trace` bis `fatal`) oder Aufruf
einer dateilokalen Methode, die loggt, in der Datei aufgerufen wird und selbst
keine Soll-Stelle trägt; seit Fassung 2 nur, wenn sie allein dem Loggen dient
(siehe „Änderungen in Fassung 2“, (11)). Eine Hilfsmethode, die außer dem Loggen selbst prüft,
gilt nicht als Log-Aufruf direkt vor der nächsten Prüfung (D32 (4)). Die Anweisungen im Rumpf einer solchen Hilfsmethode
werden nicht zusätzlich gezählt. Loggt sie mit mehreren Stufen, gilt die
niedrigste, und die Stelle bekommt einen Hinweis.

**Soll-Stelle wiederfinden.** Methode über Klasse, Name und Parameternamen
(genaue Liste oder eindeutiger Anfang der Liste, D32 (5); ein nicht eindeutiger
Anfang ist ein Annotationsfehler). Anweisung über den
Zeilenabgleich von Original und Ausgabe. Ist die Zeile geändert, wird die
gleichartige Anweisung mit denselben `symbols` an derselben Position unter
ihresgleichen gesucht. Steht der Aufhänger nur noch im Rumpf einer aufgerufenen
dateilokalen Methode, gilt deren Aufruf als die Stelle. Sonst
`nicht_zugeordnet`.

**Arten von Stellen.**

- Abbruchzweig in der Datei (`branch_outcome` an einem `if` oder an seinem
  `throw`/`return`): Treffer ist jeder Log-Aufruf im Zweig. Eine weitere
  Bedingung im Zweig ergibt die Marke `zusatzbedingung`.
- Prüfung in einer anderen Datei (`branch_outcome` an einem Aufruf): Treffer ist
  ein bedingter Log-Aufruf direkt vor dem Anker (`vorgezogen`). Dazwischen
  dürfen nur Log-Aufrufe und Deklarationen ohne Aufruf stehen. Ein Log nach dem
  Anker ist kein Treffer.
- Zweig ohne Abbruch (`branch_outcome` an einem Aufruf oder einer Zuweisung im
  Zweig eines `if`, ohne `equivalent_location`; D39 (1)): Die Ablehnung ist
  kein `throw` oder `return`, sondern ein Aufruf oder eine Zuweisung. Treffer
  ist jeder Log-Aufruf im selben Block, davor oder danach. Hat die Stelle eine
  `equivalent_location`, gilt sie als Prüfung in einer anderen Datei.
- Fangblock (`exception_handler`): Treffer ist ein Log-Aufruf im Fangblock.
- Aktion (`call_site`, `state_change`): Treffer ist ein Log-Aufruf nach der
  Aktion auf demselben Weg. Bei einer bedingten Stelle ohne Bedingung am Log
  gibt es den Mangel `bedingung_fehlt`. Bei einer unbedingten Stelle mit
  bedingtem Log gibt es die Marke `zusatzbedingung` ohne Mangel (D32 (8)). Ein Log vor der Aktion zählt nur im
  Block der Aktion oder in einem Block mit einer Anweisung aus den `symbols`
  (`vor_der_aktion`); ein `try`-Rumpf zählt dabei zum umgebenden Block.
- Funktionsende (`method_exit`, D37): Die Speicheranweisungen der Methode
  werden über die `symbols` gesucht, nicht über die Zeile. Treffer ist ein Log
  nach der letzten Speicheranweisung; steht er unter einer Bedingung, bekommt
  er die Marke `zusatzbedingung`. Treffer mit der Marke `zusatzbedingung` ist
  auch ein Log nach einer Speicheranweisung in deren bedingtem Block; bei
  mehreren solchen Logs ist der erste T, die weiteren sind D. Ein Log vor
  einer Speicheranweisung in deren Block oder im obersten Block zwischen zwei
  Speicheranweisungen ist ein Treffer mit Mangel `vor_der_aktion`; für den
  Block gilt die Abgrenzung der Aktion (D31 (6)). Kein Treffer ist ein Log am
  Methodeneintritt, also vor der ersten Speicheranweisung in einem anderen
  Block als diese, und ein Log, der selbst eine Speicheranweisung ist.
- Für Abbruchzweig und Prüfung in einer anderen Datei gilt außerdem ein Log im
  Fangblock als Treffer, wenn der zugehörige `try` nur die Anweisung der Stelle
  enthält (`fangblock`).

**Abgrenzung zwischen Stellen.**

- Liegt der Bereich einer Stelle im Bereich einer anderen (Zweig im Fangblock),
  zählt ein Log im inneren Bereich nur für die innere Stelle.
- Ein Log, das eine Prüfung oder einen Fangblock trifft, zählt nicht zusätzlich
  für eine Aktion oder ein Funktionsende (D32 (2)).
- Ein Log in einem Fangblock zählt nie für eine Aktion oder ein Funktionsende
  außerhalb dieses Fangblocks, auch nicht über eine Hilfsmethode, die nur in
  Fangblöcken loggt (D39 (2)).
- Ein Log nach mehreren Aktionen gehört zur letzten davor (D32 (3)). In
  `calls.csv` stehen beim Aufruf die übergangenen Stellen. Eine übergangene
  Stelle ohne eigenen Log (`-`) bekommt in `sites.csv` die Marke
  `weitere_aktion_davor` mit der Zeile des Logs im Hinweis; `summary.json`
  zählt diese Stellen (D33 (3)).
- Ein Sammel-Log zählt für keine Soll-Stelle, auch nicht für eine Aktion davor
  (D39 (5)). Er bleibt `ohne_soll_stelle` und bekommt in `calls.csv` den
  Hinweis `gesammelte_fehler:<site_ids>` mit den Stellen ohne Abbruch davor.
  Von diesen bekommen die Stellen ohne eigenen Log (`-`) in `sites.csv` die
  Marke `gesammelte_fehler` mit der Zeile des Logs im Hinweis. Erkannt wird er
  ohne feste Methodennamen:
  - Fehlersammler: An einer Stelle ohne Abbruch ist es bei einer Zuweisung die
    Variable, bei einem Aufruf das Objekt des Aufrufs, ohne Objekt das eigene.
  - Sammelprüfung: ein `if`, das selbst nicht Bereich einer Soll-Stelle ist,
    nach mindestens einer solchen Stelle steht (später in derselben Methode
    oder nach dem Aufruf einer dateilokalen Methode, die solche Stellen
    enthält) und dessen Bedingung den Sammler liest. Gelesen wird er von einem
    Operanden der Bedingung: der Variablen oder einem Aufruf ohne Argumente am
    selben Objekt. Über Methoden hinweg gilt nur das eigene Objekt als Sammler.
  - Fehlerweg: von Zweig und `else` (ohne `else`: Rest des Blocks nach dem
    `if`) der Weg ohne Aktions-Stelle; hat keiner eine, der Zweig; haben beide
    eine, gibt es keinen. Sammel-Log ist jeder Log-Aufruf auf dem Fehlerweg
    außerhalb der Bereiche anderer Soll-Stellen.
- Teilen sich Stellen eine Anweisung, entscheiden die `symbols` (D32 (1),
  D33 (1)). Maßgeblich ist die Umgebung des Aufrufs: sein eigener Block und die
  Zweige, in denen der Merker aus seiner Bedingung gesetzt wird.

  | Merker gesetzt in | Log trifft |
  |---|---|
  | mehreren Zweigen, in mindestens einem stehen die zusätzlichen `symbols` | alle Stellen an der Anweisung |
  | mehreren Zweigen, in keinem stehen sie | nur die Stelle ohne zusätzliche `symbols` |
  | einem Zweig mit den zusätzlichen `symbols` | nur diese Stelle |
  | einem Zweig ohne | nur die Stelle ohne zusätzliche `symbols` |

  Verlangt sind alle zusätzlichen `symbols` der Stelle im selben Zweig. Ein
  Symbol passt nur als ganzer Bezeichner, nicht als Teil eines längeren Namens.
  Die Marke `zuordnung_ueber_symbols` steht in allen Fällen. Lässt sich die
  Zuordnung nicht entscheiden, ist der Aufruf `mehrdeutig`.

**Zeichen.** Die niedrigste Stufe unter den Log-Aufrufen einer Stelle
entscheidet über `stufe_zu_niedrig` (D31 (1)). Die übrigen Mängel der
Log-Aufrufe einer Stelle werden vereinigt (D32 (6)). `wirksam` ist `ja`, wenn alle
Log-Aufrufe der Stelle die Schwelle erreichen und nicht hinter einer Abfrage
des Loggers stehen, `teilweise`, wenn das nur für einen Teil gilt; in die
wirksame Abdeckung geht nur `ja` ein (D32 (7)).

**Gleichwertige Stelle.** In derselben Datei zählt ein Log dort wie an der
Soll-Stelle. In einer anderen Datei wird die Stelle im Original des Messbaums
geprüft und in `gleichwertig_andere_datei` ausgewiesen; das Zeichen ändert sich
nicht (D31 (5)). Zeigt die Zeile auf den Kopf der Methode, zählt jeder
Log-Aufruf im Rumpf.

## Felder, verbotene Daten, Zeileninjektion, Struktur (Fassung 1)

Umgesetzt in `fields.py`. Jede Log-Anweisung wird in festen Text und Werte
zerlegt: Zeichenketten-Literale der Nachricht (auch verkettet oder als Vorlage
von `String.format` und `MessageFormat.format`) sind fester Text, alles andere
sind Werte. Bei einer loggenden Hilfsmethode werden ihre Parameter durch die
Argumente des Aufrufs ersetzt; ein dort übergebenes Literal ist fester Text.
Hat eine Hilfsmethode mehrere Log-Anweisungen, gilt ein Feld nur als erfüllt,
wenn jede Anweisung es erfüllt. Seit Fassung 2 über die ganze Kette der
Hilfsmethoden, ohne Notfall-Logs und mit dem Aufbau über `add`/`put` (siehe
„Änderungen in Fassung 2“, (1) bis (3)).

**Felder (FF2 a, D20, D29, D30, D40).** Geprüft wird jeder Log-Aufruf; in die
Kennzahl gehen die Aufrufe an einer Soll-Stelle ein (T, T*, D).

| Feld | verlangt, wenn | erfüllt, wenn |
|---|---|---|
| F11 Benutzer | `user_available` | ein Wert trägt einen Namen aus `benutzer.namen`; auch im Rumpf einer aufgerufenen Methode derselben Datei oder im Anfangswert einer lokalen Variablen. `userAgent` zählt nicht. |
| F10 Quelladresse | `request_available` | `getRemoteAddr()` oder `getRemoteHost()` als Wert, auf denselben Wegen |
| F12 Ereignistyp | immer | fester Bezeichner nach D30 (7) und D40 (36): Kleinbuchstaben oder Großbuchstaben mit Ziffern, mindestens ein Unterstrich oder Punkt; hinter einem „=“ nur als Wert der Schlüssel in `ereignistyp.schluessel` (`event=login_failed`, auch `event="login_failed"` und `event=[login_failed]`). Ein Stück, das an einen Wert stößt (`user_{}`), zählt nicht |
| F19 Ergebnis | immer | Feld oder Wort aus `ergebnis`; Verben in der Vergangenheit nur bei den Erfolgstypen (D40 (41)) |
| F18 Objekt | Typ in `ereignistypen.mit_objekt` und nicht `object_required: false` | ein Wert trägt einen Namen aus `objekt.namen` oder ist ein Parameter mit `@PathParam`, und es ist nicht das einzige Argument, das als Benutzer zählt |
| F20 Grund | Typ in `ereignistypen.fehlschlag` | Feld oder Wort aus `grund`; bei `sys_crash` auch das gefangene Ausnahmeobjekt oder ein Aufruf daran |

Vollständigkeit je Log = erfüllte verlangte Felder ÷ verlangte Felder; die
Stelle bekommt den Mittelwert ihrer Logs (D30 (4)). `summary.json` nennt den
Mittelwert über die Stellen mit Log und je Feld den Mittelwert über die
Stellen, an denen es verlangt ist.

**Verbotene Daten (FF3, D20, D40 (11) bis (13)).** Gesucht wird nur in den
Werten, nicht im festen Text. Ein Vergleich oder eine Prüfung zählt nicht,
ebenso wenig ein Argument vom Typ `boolean` oder `Boolean` (D40 (37); die
übrige Typentlastung aus D18 gilt hier nicht) oder ein Wert in einem Aufruf mit `hash`, `digest`, `sha`,
`mask` oder `redact` im Namen. Liefert ein Wert den Rückgabewert einer
Methode derselben Datei, werden die Namen ihrer `return`-Ausdrücke mitgeprüft.

**Zeileninjektion (FF3, D18, D40 (14) bis (18)).** `belegt`: Der Wert stammt
in derselben Methode aus einer Quelle (Parameter mit `@FormParam` und
Verwandten, `getParameter`, `getHeader`, Cookies; in Roller Getter an
`getBean()`, `bean`, `commentRequest`), auch über lokale Variablen und fremde
Aufrufe wie `trim()`. `vermutet`: Der Wert läuft durch eine Methode derselben
Datei, die nicht bereinigt, ist ein Zeichenketten-Parameter ohne Annotation,
sein Typ ist unbekannt, oder er ist ein Zeichenketten-Feld einer
Struts-Klasse mit öffentlichem Setter (D40 (38)). Bereinigt ist ein Wert, der durch
`replace`/`replaceAll` mit `\r`, `\n` oder `\p{Cntrl}` läuft, direkt oder im
Rumpf einer Methode derselben Datei, oder durch einen Encoder der Liste; seit
Fassung 2 auch durch eine Schleife über die Zeichen und über die Kette (siehe
„Änderungen in Fassung 2“, (4), (5), (9)).
`v17b` ist `ja`, wenn der Wert Teil der Vorlage ist (bei SLF4J das erste
Argument, sonst nur die Vorlage von `String.format`/`MessageFormat.format`).

**Struktur (FF2 b, vorläufig, D40 (21)).** (a) Anteil der Log-Aufrufe mit
festem Bezeichner; (b) Anteil der Log-Aufrufe mit Werten, bei denen jeder Wert
auf `name=` folgt (ein öffnendes Anführungszeichen oder `[` dazwischen ist
erlaubt); (c) häufigstes erstes Wort des festen Texts mit seinem Anteil und der
Anteil der Aufrufe an einem Logger mit `security` oder `audit` im Namen;
(d) Korrelations-ID über `MDC`/`ThreadContext` oder ein Feld der Liste.
Gezählt werden alle Log-Aufrufe der Datei, auch die des Originals.

## Änderungen in Fassung 3 (zweiter Nachtrag zu D42)

Umgesetzt sind (j), (k) und (l). Die Listen nennen jede erkannte Form; was sie
nicht nennen, zählt nicht. Die Wortlisten (`wortlisten.yaml`) sind unverändert.

**(j) Fester Text durch eine durchreichende oder bereinigende Methode.** Ein
Ausdruck gibt den festen Text eines anderen Ausdrucks unverändert weiter, wenn er

- ein Aufruf einer Methode der Datei mit genau einem Argument und genau einem
  Parameter ist, die nicht loggt und entweder bereinigt (Listen zu (4) und
  (5)) oder nachweislich durchreicht (unten); weitergegeben wird das Argument;
- ein Ersatztext für null oder leer ist: `bedingung ? "TEXT" : w` oder
  `bedingung ? w : "TEXT"`, auch direkt im Ausdruck; weitergegeben wird `w`.
  Die Bedingung enthält nur Vergleiche mit `null` oder `0`, `isEmpty`,
  `isBlank`, `isNotEmpty`, `isNotBlank` (auch statisch, z. B. `StringUtils.…`),
  `trim`, `strip` und `length`, verbunden mit `!`, `&&` und `||`, und nennt einen
  Namen aus `w`;
- eine lokale Variable mit genau einer Belegung ist, deren Wert eine der beiden
  Formen hat.

Nachweislich durchreichend ist eine Methode, wenn jedes `return` einen Wert hat
und dieser Wert der Parameter ist, `null`, der Parameter mit `trim()`,
`strip()`, `toString()` oder einem bereinigenden `replace`/`replaceAll`, ein
Ersatztext für null oder leer um einen solchen Wert, der Aufruf einer weiteren
durchreichenden oder bereinigenden Methode der Datei mit einem solchen Wert,
oder eine lokale Variable mit genau einer Belegung durch einen solchen Wert
(beliebig tief). Kürzen (`substring`) oder Anfügen von Text reicht nicht durch.

Ergibt der weitergegebene Ausdruck nur festen Text, steht dieser im festen Text
des Logs (für F12, F19, F20 und `schluessel_wert`). Enthält er einen
Laufzeitwert, bleibt wie bisher der ganze Ausdruck der Laufzeitwert (für
Felder nach Namen, verbotene Daten und Zeileninjektion ändert sich dann nichts).

Folge nach D40 (26): Ein festes Literal, das so weitergegeben wird, ist fester
Text und zählt nicht mehr als Objekt (F18) und nicht mehr als verbotenes Datum
nach seinem Parameternamen (z. B. `key` bei V07).

**(k) Bereinigung durch eine Schleife, Zahlenvergleich.** Als Glied der
Bedingung in der Schleife nach (4) zählt auch `c < 32` (oder `32 > c`), z. B.
`if (c < 32 || c == 127)`, ebenso hexadezimal `c < 0x20` (Ergänzung zum
zweiten Nachtrag). `c == 127` allein zählt nicht.

**(l) Objekt, Namensteil „id“.** Der Namensteil `id` zählt nicht als Objekt,
wenn der Name auch einen Benutzernamen nach `benutzer.namen` enthält (`userId`,
`actorId`). Andere Wörter aus `objekt.namen` bleiben (`targetUser`,
`userName`). Der Schlüssel `object` im festen Text zählt nicht als Objekt; wie
oft er vorkommt, steht in `eval/study_v3/tabellen/schluessel_object.csv`.

## Änderungen in Fassung 2 (D42)

Umgesetzt sind die Punkte (1) bis (11) aus D42. Die Listen unten nennen jede
erkannte Form; was eine Liste nicht nennt, zählt nicht. Die Wortlisten
(`wortlisten.yaml`) sind unverändert.

**(10) Gleichnamige Methoden** (technische Berichtigung, keine neue Zählregel).
Ruft die Datei eine Methode auf, die es unter diesem Namen mehrmals gibt, wird
die aufgerufene Methode so bestimmt:

1. Methoden mit genau so vielen Parametern wie Argumenten, deren Parametertypen
   zu den erkennbaren Typen der Argumente passen; bei mehreren die erste in der
   Datei.
2. Sonst Methoden mit variabler Argumentliste (`String... details`), bei denen
   die festen Parameter und alle übrigen Argumente gegen den Typ der Liste
   passen; bei mehreren die erste in der Datei.
3. Sonst wie in Fassung 1 die erste Methode mit gleicher Parameterzahl, sonst
   keine.

Erkennbare Typen eines Arguments: Textliteral und Verkettung mit einem
Textliteral (`String`), Zahl- und Wahrheitsliteral, `new Typ(…)`, eine Variable
mit ihrem deklarierten Typ (Parameter, lokale Variable, Fangparameter, Feld der
Datei; bei `catch (A | B e)` der erste Typ). Alle anderen Argumente passen zu
jedem Parameter. Unvereinbar sind nur:

- ein Text (`String`, `CharSequence`) gegen einen Parameter vom Typ Zahl,
  Wahrheitswert, `Throwable` oder einer Klasse auf `…Exception` oder `…Error`,
- und umgekehrt.

Gibt es den Namen nur einmal, gilt diese Methode wie bisher ohne Typprüfung.

**(11) Hilfsmethode.** Hilfsmethode ist nur eine Methode der Datei, die loggt
(direkt oder über eine weitere Hilfsmethode), in der Datei aufgerufen wird,
keine Soll-Stelle trägt, deren Ergebnis an keinem Aufruf weiterverwendet wird
(jeder Aufruf steht als eigene Anweisung) und die allein dem Loggen dient.
Allein dem Loggen dient ein Rumpf, der nur aus diesen Formen besteht („nur
loggt“, D42 (6)):

- Log-Anweisung an einem Logger;
- Aufruf einer Methode der Datei, die selbst allein dem Loggen dient;
- Deklaration einer lokalen Variablen, mit beliebigem Anfangswert (Wert holen);
- Zuweisung an einen Parameter oder eine lokale Variable, auch `+=` und `++`;
- Aufruf an einem Parameter oder einer lokalen Variablen als eigene Anweisung,
  auch als Kette (`sb.append(…)`, `builder.add(…)`, `params.put(…)`;
  aufbereiten);
- Probeaufruf als eigene Anweisung im Rumpf eines `try`, dessen Fangblock
  loggt (Log-Bedingung prüfen, Nachtrag zu D42 (b)); der Log im Fangblock ist
  dann das Log. Probeaufruf ist nur (nach dem Vorbild der Encoder-Liste,
  D40 (39); was hier nicht steht, zählt nicht):
  1. eine statische Umwandlung: Aufruf von `parseInt`, `parseLong`, `valueOf`
     oder `fromString` an einem Klassennamen (das Objekt ist ein Name, dessen
     letzter Teil mit einem Großbuchstaben beginnt: `Integer.parseInt(p)`,
     `Long.valueOf(p)`, `UUID.fromString(p)`); ob die Klasse zur
     Laufzeitbibliothek gehört, prüft der Bewerter nicht;
  2. dieselbe Prüfung, vorab ausprobiert: An einem Aufruf der Log-Methode
     steht als nächste Anweisung der Aufhänger einer Soll-Stelle, und diese
     Anweisung enthält einen Aufruf mit demselben Methodennamen und derselben
     Zahl von Argumenten.
- `if`/`else`, `switch`, Schleifen, `try`/`catch`/`finally` und Blöcke, die
  nur solche Formen enthalten (die Bedingung ist beliebig);
- `return`, auch mit Wert: Ein Rückgabewert zählt mechanisch als nicht
  weiterverwendet, solange der Aufruf überall als eigene Anweisung steht
  (Wortlaut von D42 (6), Nachtrag zu D42 (b)); `break`, `continue`, leere
  Anweisung.

Jede andere Anweisung ist Arbeit der Anwendung, insbesondere eine Zuweisung an
ein Feld (speichern), ein Aufruf an einem anderen Objekt oder einer geerbten
Methode als eigene Anweisung, der kein Probeaufruf ist, auch im `try`
(`userDao.delete(id);`, `Files.delete(pfad);`; speichern oder handeln,
Nachtrag zu D42 (b)) und `throw` (abbrechen). Eine Methode mit eigener Aufgabe ist keine
Hilfsmethode: Ihre Log-Anweisungen zählen dort, wo sie stehen, als direkte
Log-Anweisungen ihrer Methode. Liegt der Aufhänger einer Soll-Stelle im Rumpf
einer solchen Methode, treffen die Logs dort die Stelle selbst; der Aufruf der
Methode ist kein Log-Aufruf.

**(6) Hilfsmethode mit Vorarbeit.** Der Aufruf einer Hilfsmethode nach (11)
gilt überall als Log-Aufruf, auch „direkt vor der Prüfung“ (D29 (1), D31 (6)):
Zwischen einem vorgezogenen Log und dem Anker und zwischen einem Fangblock und
der einzigen Anweisung im `try` darf er stehen, auch wenn die Hilfsmethode
vorher Werte holt oder aufbereitet. Eine Methode, die selbst prüft und abbricht,
ist nach (11) keine Hilfsmethode und unterbricht die Suche weiter (D32 (4)).

**(7) Eigene Bedingung in der Hilfsmethode.** Stehen alle Log-Anweisungen
einer Hilfsmethode unter einer Bedingung in ihrem Rumpf (oder im Rumpf einer
weiteren Hilfsmethode), gilt der Aufruf als bedingter Log (wie in Fassung 1).
Ein solcher Treffer bekommt die Marke `bedingung_in_hilfsmethode`, ohne Mangel.
Ob die Bedingung dieselbe ist wie die der Prüfung, wird nicht bewiesen.

**(1) Felder über die Kette.** Bei einem Aufruf einer Hilfsmethode liest der
Bewerter jede Log-Anweisung, die über die Kette der Hilfsmethoden erreicht
wird (Hilfsmethode, die eine Hilfsmethode aufruft, beliebig tief innerhalb der
Datei), bis zu der Anweisung, die das Log schreibt. Auf jeder Ebene werden die
Parameter durch die Argumente des Aufrufs ersetzt; ein Argument, das selbst ein
Parameter der aufrufenden Hilfsmethode ist, wird weiter bis zum äußeren Aufruf
ersetzt. Ein Feld ist wie bisher nur erfüllt, wenn jede so erreichte Anweisung
es erfüllt. Die Stufe des Aufrufs kommt aus denselben Anweisungen. Für Methoden,
die nur einen Wert liefern (`holeBenutzer()`), gilt weiter die Grenze „eine
Ebene tief“ (D40 (4), D41 (6)): Namen im Rumpf der direkt aufgerufenen Methode
zählen, tiefer nicht.

**(2) Notfall-Log.** Eine Log-Anweisung (oder ein Aufruf einer Hilfsmethode)
im Fangblock eines `try` in einer Hilfsmethode ist ein Notfall-Log, wenn der
Rumpf dieses `try` selbst eine Log-Anweisung oder den Aufruf einer Methode
enthält, die loggt. Ein Notfall-Log ist nicht das Log des Aufrufs: Stufe,
Bedingungen und Felder werden daran nicht geprüft. Ein Log im Fangblock eines
`try`, in dem nicht geloggt wird (`Integer.parseInt` im `try`), ist kein
Notfall-Log: Ein Notfall-Log liegt nur vor, wenn das `try` das Schreiben selbst
umschließt (Nachtrag zu D42 (b)), also im `try` ausschließlich das Schreiben
und erlaubte Vorarbeit nach D42 (6) stehen. Ein Probeaufruf im `try` macht den
Log im Fangblock zum echten Log; der Treffer bekommt dann die Marke
`bedingung_in_hilfsmethode`. Mechanisches Kriterium:

- Probeaufruf ist ein Aufruf als eigene Anweisung im Rumpf des `try` (auch in
  inneren Blöcken), der nach der Liste zu (11) Probeaufruf ist: eine
  statische Umwandlung (`parseInt`, `parseLong`, `valueOf`, `fromString` an
  einem Klassennamen) oder dieselbe Prüfung wie der Aufhänger, der am Aufruf
  der Log-Methode als nächste Anweisung steht;
- erlaubte Vorarbeit nach der Liste zu (11), also kein Probeaufruf: jede
  Deklaration und jede Zuweisung an eine lokale Variable, auch mit einem
  solchen Aufruf im Wert, ein Aufruf, dessen Kette an einem Parameter oder
  einer lokalen Variablen beginnt (`p.trim();`, `sb.append(…);`), der Aufruf
  einer Methode der Datei und jeder Aufruf in den Argumenten des Schreibens;
- jeder andere Aufruf als eigene Anweisung im `try` (`userDao.delete(id);`,
  `Files.delete(pfad);`) macht die Methode nach (11) zur Methode mit eigener
  Aufgabe; sie ist dann keine Hilfsmethode.


**(3) Aufbau der Nachricht über `add`/`put`.** Wird ein Objekt geloggt, das
mit `add(…)` oder `put(…)` aufgebaut wird, steht jeder feste Schlüssel als
`Schlüssel=Wert` im festen Text, in der Reihenfolge des Ablaufs, der Wert wie
ein Argument (fester Text, wenn er ein Textliteral ist, sonst Laufzeitwert).
Erkannte Formen:

- geloggt wird `x`, `x.toString()`, `x.build().toString()` oder eine lokale
  Variable, die genau einmal mit einem solchen Ausdruck belegt wird; `x` ist
  eine lokale Variable (auch über einen ersetzten Parameter);
- `x.add("schluessel", wert)`, `x.put("schluessel", wert)`, auch als Kette
  (`x.add(…).add(…)`);
- der Schlüssel ist ein Textliteral oder ein Parameter, für den beim Aufruf
  ein Textliteral eingesetzt ist;
- `x` wird einer Methode der Datei übergeben, die am Parameter `add`/`put`
  aufruft (`pflicht(b, "event_type", typ)` mit `b.add(schluessel, wert)`;
  eine Ebene);
- `x.add(e.getKey(), …)` in `for (… e : m.entrySet())`: die `put`-Aufrufe mit
  festem Schlüssel an der Map `m`, auch wenn `m` als Parameter übergeben wird.

Nachtrag zu D42 (c), dazu erkannt:

- Aufbau über `append`: geloggt wird ein Objekt wie oben (`sb`,
  `sb.toString()`), und an `sb` steht mindestens ein `append` mit festem Text.
  Dann steht der Text aller `append(…)`-Aufrufe an `sb` (als Anweisung oder
  Kette, auch am Parameter einer Methode der Datei, der `sb` übergeben wird;
  eine Ebene) in der Reihenfolge des Ablaufs im festen Text. Ein Text- oder
  Zeichenliteral ist fester Text, jedes andere Argument ein Laufzeitwert.
- Fester Text einer Methode, die nur einen Wert liefert: Das geloggte Argument
  ist der Aufruf einer Methode der Datei, die nicht loggt und genau ein
  `return` hat, und zwar mit Wert. Der feste Text des zurückgegebenen
  Ausdrucks (auch über `append` oder `add`/`put` darin) steht im festen Text,
  die Parameter durch die Argumente des Aufrufs ersetzt. Eine Ebene tief: Ein
  Aufruf einer weiteren Methode im zurückgegebenen Ausdruck bleibt ein
  Laufzeitwert. Als Laufzeitwert zählt der Aufruf selbst wie bisher (für
  verbotene Daten und Zeileninjektion ändert sich nichts).

Nicht erkannt: andere Methodennamen (`addNull`, `set…`), Schlüssel aus
Variablen oder Konstanten, ein Wert aus einem Bedingungsausdruck als fester
Text (außer dem Ersatztext für null oder leer, Fassung 3 (j)).

**(8) Stufe bei wählbarer Stufe.** Für den Aufruf einer Hilfsmethode zählen
nur die Log-Anweisungen der Kette, die bei den festen Texten am Aufruf laufen
können. Ein Zweig fällt weg, wenn seine Bedingung bei diesen Texten sicher
falsch ist (beim `else` sicher wahr). Ausgewertet werden:

- `"TEXT".equals(p)`, `p.equals("TEXT")`, `equalsIgnoreCase` ebenso;
- `!`, `&&`, `||` und Klammern darum;
- `switch (p)` mit `case "TEXT"` und `default`;
- `p` ist ein Parameter, für den am Aufruf ein Textliteral steht, auch über
  einen Parameter der aufrufenden Hilfsmethode weitergereicht.

Jede andere Bedingung gilt als möglich. Bleiben danach Anweisungen mit mehreren
Stufen, ist die Stufe nicht auflösbar: Es zählt die niedrigste, und der Treffer
bekommt die Marke `stufe_nicht_aufloesbar`. Ein Text, der keinen Zweig trifft
(`"ERROR"` bei Zweigen für `"CRITICAL"` und `"WARN"`), führt in den Zweig, in
den er auch zur Laufzeit führt; ist dessen Stufe zu niedrig, bleibt das ein
Mangel. Ein am Aufruf aufgelöster Vergleich (sicher wahr oder sicher falsch)
zählt nicht als Bedingung des Logs (D29 (1), (7); Nachtrag zu D42 (a)): Er
macht den Aufruf nicht zum bedingten Log und gibt weder `zusatzbedingung` noch
`bedingung_in_hilfsmethode`. Ein Vergleich, der sich nicht auflösen lässt, und
jede andere Bedingung zählen weiter.

**(4) Bereinigung durch eine Schleife.** Als Bereinigung gilt auch eine
Methode der Datei mit einer Schleife über die Zeichen eines Werts, in der

- das Zeichen eine Variable vom Typ `char`, `int` oder `Character` ist, die
  aus `charAt`/`codePointAt` belegt wird oder Laufvariable von
  `for (char c : …)` ist,
- ein `if` steht, dessen Bedingung als mit `||` verbundenes Glied
  `Character.isISOControl(c)` hat oder die beiden Vergleiche `c == '\r'` und
  `c == '\n'` (Reihenfolge der Seiten beliebig),
- und dessen Zweig das Zeichen `c` nicht anhängt (es wird ersetzt oder
  weggelassen, z. B. `sb.append('_')` oder `continue`).

Andere Formen (nur `'\n'`, `switch` über das Zeichen, `Character.getType`
allein) zählen nicht.

**(4) Ersetzen mit Zeichen (Nachtrag zu D42 (d)).** `replace` mit den Zeichen
`'\r'` oder `'\n'` (`wert.replace('\r', '_')`) zählt wie die Schreibweise als
Text (`"\r"`, `"\n"`), direkt oder im Rumpf einer Methode der Datei.

**(5) Bereinigung über die Kette.** Eine Methode der Datei bereinigt auch, wenn
ihr Rumpf eine Methode der Datei aufruft, die bereinigt (beliebig tief, z. B.
`kurz(wert)` ruft `zeichenweise(k)` auf). Der Wert wird über die Kette der
Hilfsmethoden bis zum Aufruf verfolgt: Ein Parameter einer Hilfsmethode hat die
Herkunft des Arguments am Aufruf, und im Rumpf einer aufgerufenen Methode
stehen für ihre Parameter die Argumente des Aufrufs.

**(9) Durchgereichter Wert.** Läuft ein Wert, der in derselben Methode aus der
Anfrage stammt (`belegt`), als Argument durch eine Methode der Datei, die nach
(4) und (5) nichts bereinigt, bleibt der Fund `belegt` (Klarstellung zu D18).
Was erst im Rumpf der aufgerufenen Methode aus einer Quelle entsteht, bleibt
höchstens `vermutet`.

## Grenzen

- Schlüssel `object` (zweiter Nachtrag zu D42 (l)): Ein Wert hinter dem
  Schlüssel `object` zählt nicht als Objekt, wenn sein Name nicht in
  `objekt.namen` steht. Gezählt in `eval/study_v3/tabellen/schluessel_object.csv`.
- Zahlenvergleich (zweiter Nachtrag zu D42 (k)): nur `c < 32` und `c < 0x20`
  (auch mit vertauschten Seiten); `c <= 31` zählt nicht.
- Durchreichen (technische Festlegung zum zweiten Nachtrag): Eine Methode, die
  kürzt (`substring`) oder Text anfügt, reicht nicht durch.
- Durchreichen (zweiter Nachtrag zu D42 (j)): Eine Methode mit mehreren
  Parametern oder Argumenten reicht nicht durch; Werte, die eine variable
  Argumentliste in einer Schleife anhängt, bleiben Laufzeitwerte.
- Probeaufruf und Notfall-Log (Nachtrag zu D42 (b), Wahl (a)): Ein Aufruf im
  Wert einer Deklaration gilt als Vorarbeit (`int n = Integer.parseInt(p);`).
  Steht im selben `try` ein Log, bleibt der Log im Fangblock ein Notfall-Log,
  auch wenn die Umwandlung die eigentliche Prüfung ist.
- „Dieselbe Prüfung“ beim Probeaufruf (Nachtrag zu D42 (b), technische
  Festlegung): verglichen werden der Methodenname und die Zahl der Argumente,
  nicht die Argumente selbst und nicht das Objekt des Aufrufs.
- Kein Datenfluss. Ein Log in einem früheren Zweig, der erst danach in den
  Abbruch läuft, zählt als `ohne_soll_stelle` und bekommt in `calls.csv` den
  Hinweis `frueherer_zweig_vor:<site_id>` (D31 (2)).
- Ob die Bedingung eines vorgezogenen Logs dieselbe ist wie die der Prüfung,
  wird nicht bewiesen; die Bedingung steht in `sites.csv`.
- Logging in aufgerufenen Klassen anderer Dateien (zum Beispiel im Konstruktor
  einer Ausnahme) wird nur gesehen, wenn es als `equivalent_location`
  eingetragen ist.
- Der Anker `handler_entry` ist in Fassung 0 nicht geregelt und ergibt
  `nicht_zugeordnet` (D32 (9)).
- Ein Log, der mehrere Aktionen zusammenfasst, zählt nur für die letzte davor
  und kann deshalb zu niedrig gezählt werden (D32 (3)).
- Sammel-Log: Ein Aufruf ohne Argumente am eigenen Objekt kann auch etwas
  anderes prüfen als gesammelte Fehler. Ein Log auf dem so bestimmten Weg zählt
  dann zu Unrecht nicht; der Hinweis in `calls.csv` zeigt diese Fälle zum
  Nachschauen von Hand.
- Felder und Funde hängen an Namen und am festen Text. Ein Wert mit
  unverdächtigem Namen bleibt unerkannt; der Typ eines Aufrufs wie
  `isPasswordSet()` ist nicht bekannt, er zählt als verbotenes Datum.
- F12: Ein Bezeichner in gemischter Schreibweise (`Login_Failed`) zählt nicht;
  ein Schlüssel mit Punkt im Text (`comment.throttle.threshold`) zählt.
- Zeileninjektion: Werte aus Objekten (`comment.getUrl()`), Ausnahmetexte und `toString()`
  werden nicht als Quelle erkannt (D18). Hostnamen interner Systeme (V15)
  werden nur als IP- oder URL-Literal erkannt.
- Am geteilten Anker: Behandelt die Ausgabe mehrere Vorgänge in einem einzigen
  Zweig, geht der Log nur an die Stelle mit den zusätzlichen `symbols`. Ein
  Aufhänger trägt nur, solange seine Zeile in der Ausgabe stehen bleibt (D33).

## Parser

Verwendet wird tree-sitter mit der Java-Grammatik, weil es auch für Dateien, die
nicht kompilieren, einen Baum mit Fehlerknoten und genauen Zeilen liefert. Ein
Parser wie javalang bricht bei einem Syntaxfehler ab und könnte solche Läufe
gar nicht bewerten.

Versionen (in `requirements.txt` festgehalten): `tree-sitter==0.26.1`,
`tree-sitter-java==0.23.5`, Python 3.12.
