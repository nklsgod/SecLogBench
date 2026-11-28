# Bewerter, Fassung 0

Stellt für einen Lauf (eine vom Modell zurückgegebene Java-Datei) und die
Soll-Annotation der Anwendung fest, an welchen Soll-Stellen geloggt wird.
Fassung 0 deckt nur die Abdeckung ab (Forschungsfrage 1). Felder, verbotene
Daten und Bereinigung folgen in Fassung 1.

Grundlage sind D19 bis D21, D27 bis D33, D37 und D39 in `decisions/decisions.md`.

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
`eval/gold/` und schreibt `eval/gold/abgleich.md`.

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
- `summary.json`: Zeichen, Abdeckung über Stellen (gesamt, anon, perm) und über
  Typen, jeweils nominal und wirksam, die Zahl der Log-Aufrufe je Klasse, die
  Zahl der Sammel-Logs und die Zahl der Stellen mit der Marke
  `weitere_aktion_davor` oder `gesammelte_fehler`.

Mängel: `stufe_zu_niedrig`, `vor_der_aktion`, `sachfremde_bedingung`,
`bedingung_fehlt`. Marken: `vorgezogen`, `ueber_hilfsmethode`,
`zusatzbedingung`, `fangblock`, `gleichwertige_stelle`,
`zuordnung_ueber_symbols`, `weitere_aktion_davor`, `gesammelte_fehler`. Marken sind keine Mängel,
sondern Hinweise zum Nachschauen von Hand.

## Regeln in der Umsetzung

**Log-Aufruf.** Log-Anweisung an einem Logger (`trace` bis `fatal`) oder Aufruf
einer dateilokalen Methode, die loggt, in der Datei aufgerufen wird und selbst
keine Soll-Stelle trägt. Eine Hilfsmethode, die außer dem Loggen selbst prüft,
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

## Grenzen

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
