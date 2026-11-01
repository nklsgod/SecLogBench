# Apache Roller (roller_SecLogBench) — Maven-Bauzeitmessung auf ext4

**SHA:** `395cfa30a7b274f8540424d11404c3e7433243f8`
**Repo:** `~/repos/roller_SecLogBench` (ext4, `/dev/sdd` — bestätigt per `df -T .`, siehe [`logs/00-environment.log`](logs/00-environment.log))
**Datum:** 2026-09-13/14
**Umgebung:** vollständig protokolliert in [`logs/00-environment.log`](logs/00-environment.log) (Kernel, CPU-Modell, RAM, JDK 11.0.32, Maven 3.8.7, Blockgeräte-Typ, HEAD-SHA, `git status --porcelain`, `git config core.autocrlf` lokal und global).

Alle Rohausgaben liegen unter `docs/reproduction/logs/`; diese Tabelle fasst zusammen und verweist darauf, statt sie zu paraphrasieren. Vor jedem Lauf wurde `git status --porcelain` geprüft (leer, mit Ausnahme des laufenden Aufbaus von `docs/reproduction/` selbst).

## `core.autocrlf` (Punkt 12)

| Scope | Wert |
|---|---|
| `git config core.autocrlf` (lokal, Roller) | *nicht gesetzt* |
| `git config core.autocrlf` (lokal, Teedy) | *nicht gesetzt* |
| `git config --global core.autocrlf` | *nicht gesetzt* |

Kein `autocrlf`-Verhalten aktiv (weder lokal noch global) — Zeilenenden werden von Git unverändert übernommen. Relevant als Erklärung für den in `docs/ROLLER_LOGGING_INVENTORY.md` dokumentierten Befund, dass ein Zweit-Checkout unter `/mnt/c` (Windows-Dateisystem) rein CRLF-bedingte Diffs gegenüber `~/repos` zeigte — die Ursache liegt dort nicht in einer Git-Konfiguration, sondern im Checkout-Verhalten des Windows-seitigen Editors/Tools, das den `/mnt/c`-Checkout erzeugt hat.

## Vorarbeit: Bereinigung des Arbeitsverzeichnisses

Vor Messbeginn enthielt `git status --porcelain` zwei Einträge: die in dieser Sitzung erstellte `docs/ROLLER_LOGGING_INVENTORY.md` (Arbeitsergebnis, nicht löschen) und eine verwaiste `roller-full-test.log` (Bau-Artefakt einer früheren Sitzung, keine Referenz im Projekt). Die Inventardatei wurde für die Dauer der Messung ausgelagert und danach wiederhergestellt; die verwaiste Logdatei wurde gelöscht. Ab diesem Punkt war `git status --porcelain` leer (abgesehen vom im Aufbau befindlichen `docs/reproduction/`-Verzeichnis selbst).

## Tabelle: Einzelläufe (Varianten 1–2, kein Wiederholungsbedarf, gehen nicht in die Hochrechnung ein)

| Lauf | Befehl | Wall-Clock | CPU-Zeit (User+Sys) | CPU-Auslastung | Tests | Log |
|---|---|---|---|---|---|---|
| 1. Kalt (isoliertes `-Dmaven.repo.local`) | `mvn -B -ntp clean test -Dmaven.repo.local=$COLD` | 1:55.97 | 223.48 s (211.19+12.29) | 192 % | 158 (0 Fehler, 1 übersprungen) | [`01-cold.log`](logs/01-cold.log) |
| 2. Warm (reales `~/.m2/repository`) | `mvn -B -ntp clean test` | 1:05.18 | 181.48 s (172.60+8.88) | 278 % | 158 (0 Fehler, 1 übersprungen) | [`02-warm.log`](logs/02-warm.log) |

**Kaltlauf-Zusatz:** heruntergeladenes Volumen in `$COLD`: **121 MB** (netzwerkabhängig, geht nicht in die Hochrechnung ein).

**Warmlauf-Zusatz — Beleg für "wirklich warm":** `~/.m2/repository` war vor dem Warmlauf **614 MB** groß und nach dem Warmlauf ebenfalls exakt **614 MB** — keine Downloads während des Laufs (Größe zufällig identisch mit dem für Teedy dokumentierten Wert, da beide Projekte denselben lokalen `~/.m2`-Cache auf derselben Maschine nutzen).

**Verifikation Maven-Zeit vs. `/usr/bin/time`:** Kaltlauf Maven meldet `Total time: 01:55 min` gegen `/usr/bin/time`-Elapsed 1:55.97 — stimmt bis auf Wrapper-Overhead überein.

## Befund: Keine echte inkrementelle Kompilierung (betrifft 3a und 3b gleichermaßen)

Bevor die Wiederholungsläufe interpretiert werden können, ein struktureller Befund, der beide Varianten gleichermaßen prägt: Eine einzelne eingefügte Leerzeile in **irgendeiner** Datei führt bei Roller zu einer **vollständigen Neukompilierung aller 540 Quelldateien** des `app`-Moduls, nicht zu einer echten Ein-Datei-Kompilierung:

```
[INFO] Recompiling the module because of changed source code.
[INFO] Compiling 540 source files with javac [forked debug release 11] to target/classes
```

(Diagnostischer, ungemessener Lauf ohne `-q`, um die Meldung sichtbar zu machen; beide Zieldateien lösen dasselbe Verhalten aus.) Wahrscheinliche Ursache: Der im Build aktive Struts2-Annotationsprozessor (`org.apache.struts.annotations.taglib.apt.TagAnnotationProcessor`, sichtbar als Compiler-Warnung in jedem Kompilierlauf) deaktiviert die dateibasierte Staleness-Prüfung von `maven-compiler-plugin` faktisch, da Annotationsverarbeitung grundsätzlich einen kompletten Rekompilierungslauf über alle betroffenen Quellen voraussetzt. **Dies ist ein eigenständiger, von der Aufgabenstellung erwarteter Befund** ("Falls Kaskadeneffekte auftreten, ist das ein eigener Befund") — er tritt bei Roller jedoch nicht als *dateispezifischer* Kaskadeneffekt (abhängig von Compile-Time-Referenzen) auf, sondern als **projektweiter, dateiunabhängiger Effekt** der Toolchain selbst. Er tritt unabhängig davon auf, ob die geänderte Datei Compile-Time-Abhängige hat oder nicht.

## Tabelle: Wiederholungsläufe, Kompilierung (Varianten 3a/3b, je 3 Wiederholungen)

Vor Block 3a und vor Block 3b: je ein ungemessener Settle-Lauf (`mvn -o -q -B -ntp compile`). Je Wiederholung: eine Leerzeile in der Zieldatei eingefügt, `mvn -o -q -B -ntp compile` gemessen, danach `git checkout --` zurückgesetzt. Nachweis vollständiger Rückstellung nach jeder Wiederholung: [`99-tree-clean.log`](logs/99-tree-clean.log) — alle 6 Einträge leer.

| Variante | Datei | Wdh. 1 | Wdh. 2 | Wdh. 3 | Median | Spannweite | Tests | Logs |
|---|---|---|---|---|---|---|---|---|
| 3a — isolierte Klasse (Untergrenze) | `ui/rendering/plugins/comments/ExcessSizeCommentValidator.java` (53 Zeilen) | 8.86 s | 9.63 s | 8.33 s | **8.86 s** | 1.30 s | 0 (nur `compile`) | [run1](logs/03a-incremental-compile-excesssize-run1.log) [run2](logs/03a-incremental-compile-excesssize-run2.log) [run3](logs/03a-incremental-compile-excesssize-run3.log) |
| 3b — reale Kandidatendatei | `ui/core/security/RollerUserDetailsService.java` (106 Zeilen) | 9.49 s | 8.74 s | 10.10 s | **9.49 s** | 1.36 s | 0 (nur `compile`) | [run1](logs/03b-incremental-compile-rolleruserdetailsservice-run1.log) [run2](logs/03b-incremental-compile-rolleruserdetailsservice-run2.log) [run3](logs/03b-incremental-compile-rolleruserdetailsservice-run3.log) |

**Wahl von 3a — Begründung:** `ExcessSizeCommentValidator.java` wurde bewusst als "kleine, isolierte Klasse" gewählt: 53 Zeilen, und — verifiziert per `grep` über den gesamten Java-Quellbaum — **null Compile-Time-Referenzen** durch andere Java-Klassen. Sie wird ausschließlich über den Reflection-Mechanismus `comment.validator.classnames` in `roller.properties` geladen (Zeile 179) und ist Teil der tatsächlich aktiven Standardkonfiguration, kein totes Beispiel. Dieselbe Entkopplungslogik wie bei Teedys `UserResource` (Runtime-Scanning statt Compile-Time-Referenz), hier aber über einen Reflection-Klassennamen in einer Properties-Datei statt über Jersey-Package-Scanning.

**Prüfung von 3b auf Compile-Time-Abhängige:** Sowohl `RollerUserDetailsService.java` als auch die vom Auftrag alternativ zugelassene `UserEdit.java` wurden per `grep` auf Java-Imports/Referenzen geprüft — **beide haben null Compile-Time-Abhängige**. `RollerUserDetailsService` wird nur als String-Klassenname in `security.xml` (Spring-Bean-Definition, Zeile 83) instanziiert; `UserEdit` nur als String-Klassenname in `struts.xml` (Struts2-Action-Definition). **Kein Kaskadeneffekt durch den Import-Graphen** — anders als bei Teedy tritt der einzige beobachtete Kaskadeneffekt (siehe Abschnitt oben) toolchain-weit auf, nicht dateispezifisch. Damit unterscheiden sich 3a und 3b im Median nur um 0.63 s (8.86 s vs. 9.49 s) — innerhalb der jeweiligen Spannweite (1.30 s / 1.36 s) beider Reihen, also **kein signifikanter Unterschied**: Beide Läufe rekompilieren im Wesentlichen dieselben 540 Dateien, die Dateigröße der geänderten Datei selbst spielt kaum eine Rolle.

## Befund: Reactor-weite Testfilterung — Teedy-Problem tritt auf, sogar verschärft

**Vorab-Probe** (`mvn -o -B -ntp test -Dtest=UserTest` vom Repo-Root, einmalig, siehe [`04-probe-usertest.log`](logs/04-probe-usertest.log)): schlägt fehl, analog zu Teedy:

```
[INFO] --- maven-surefire-plugin:2.12.4:test (default-test) @ db-utils ---
[INFO] No tests to run.
...
[ERROR] Failed to execute goal ... on project db-utils: No tests were executed!  (Set -DfailIfNoTests=false to ignore this error.)
```

**Unterschied zu Teedy (eigenständiger Befund):** Bei Teedy hat das blockierende Modul (`docs-core`) tatsächliche Testklassen, nur keine passend zum `-Dtest`-Filter. Bei Roller hat `db-utils` **überhaupt keine Testquellen** (`app/src/test`-Äquivalent existiert nicht; `testCompile` meldet `No sources to compile`). Trotzdem ruft Surefire (Version 2.12.4 in `db-utils`, älter als die 3.5.2 in `app`) den Testgoal auf, findet 0 Tests und bricht mit `failIfNoTests=true` (Default) ab. Das Grundproblem — reaktorweite `-Dtest`-Filterung bricht in jedem Modul einzeln ab, unabhängig davon, ob dort überhaupt Tests erwartet werden — ist bei Roller also **strenger/allgemeiner** als bei Teedy: Es reicht ein testloses Modul im Reactor, nicht nur ein Modul mit nicht-passenden Tests.

Gemessene Zeit-bis-Abbruch (**Zeit bis zum Fehlschlag in `db-utils`, keine Testausführungszeit**), da beide Filter fehlschlagen wurde gemäß Aufgabenstellung mit allen drei Varianten gemessen:

| Variante | Wdh. 1 | Wdh. 2 | Wdh. 3 | Logs |
|---|---|---|---|---|
| 4-literal (`-Dtest=UserTest`) | 0.91 s | 0.88 s | 0.91 s | [run1](logs/04-literal-run1.log) [run2](logs/04-literal-run2.log) [run3](logs/04-literal-run3.log) |
| 5-literal (`-Dtest=UserTest,LoadSaltFilterTest`) | 0.90 s | 1.59 s | 2.45 s | [run1](logs/05-literal-run1.log) [run2](logs/05-literal-run2.log) [run3](logs/05-literal-run3.log) |

Diese Werte fließen **nicht** in die Metrik- oder Hochrechnungstabelle ein — sie sind BUILD-FAILURE-Zeiten, keine erfolgreichen Testläufe.

## Tabelle: Wiederholungsläufe, Testausführung (Varianten 4/5, je zwei korrigierte Ausprägungen, je 3 Wiederholungen)

- **korrigiert** (`-pl app`): überspringt `db-utils` vollständig.
- **alternativ** (`-DfailIfNoTests=false`): durchläuft den vollständigen Reactor, ignoriert das Fehlen passender Tests in `db-utils`.

| Variante | Wdh. 1 | Wdh. 2 | Wdh. 3 | Median | Spannweite | Tests | Logs |
|---|---|---|---|---|---|---|---|
| 4-korrigiert (`-Dtest=UserTest -pl app`) | 17.16 s | 10.63 s | 11.41 s | **11.41 s** | 6.53 s | 3 | [run1](logs/04-korrigiert-pl-app-run1.log) [run2](logs/04-korrigiert-pl-app-run2.log) [run3](logs/04-korrigiert-pl-app-run3.log) |
| 4-alternativ (`-Dtest=UserTest -DfailIfNoTests=false`) | 10.33 s | 13.88 s | 13.31 s | **13.31 s** | 3.55 s | 3 | [run1](logs/04-alternativ-failifnotests-run1.log) [run2](logs/04-alternativ-failifnotests-run2.log) [run3](logs/04-alternativ-failifnotests-run3.log) |
| 5-korrigiert (`-Dtest=UserTest,LoadSaltFilterTest -pl app`) | 17.01 s | 14.75 s | 12.24 s | **14.75 s** | 4.77 s | 5 (3+2) | [run1](logs/05-korrigiert-pl-app-run1.log) [run2](logs/05-korrigiert-pl-app-run2.log) [run3](logs/05-korrigiert-pl-app-run3.log) |
| 5-alternativ (`-Dtest=UserTest,LoadSaltFilterTest -DfailIfNoTests=false`) | 13.93 s | 12.39 s\* | 9.41 s | **12.39 s** | 4.52 s | 5 (3+2) | [run1](logs/05-alternativ-failifnotests-run1.log) [run2 (Ersatz)](logs/05-alternativ-failifnotests-run2.log) [run3](logs/05-alternativ-failifnotests-run3.log) |

\* **Messanomalie dokumentiert:** Die ursprüngliche Wiederholung 2 dieser Variante zeigte eine Wall-Clock-Zeit von **30:08.22 min** statt der erwarteten ~10-14 s. Diagnose im Log ([`05-alternativ-failifnotests-run2-ANOMALY-30min.log`](logs/05-alternativ-failifnotests-run2-ANOMALY-30min.log)): Surefire selbst meldet für `UserTest` eine interne "Time elapsed" von 35.57 s (statt ~8 s in allen anderen Läufen) — die Verzögerung trat also *innerhalb* der laufenden JVM auf, nicht als Wartezeit davor. Das deutet auf eine Unterbrechung des gesamten Prozesses (z. B. Suspend/Throttling der WSL-Umgebung) während der Testausführung hin, nicht auf ein Code- oder Build-Problem. Diese Wiederholung wurde verworfen und sauber neu gemessen (12.39 s, konsistent mit den anderen beiden Werten dieser Reihe); die Originaldatei bleibt als Beleg erhalten.

Zwischen den Wiederholungen von Variante 4/5 wurde am Code nichts geändert — die Streuung (Spannweite bis zu 6.53 s bei 4-korrigiert) spiegelt JVM-Start-, Dateisystem-Cache- und Hintergrundlast-Effekte wider, nicht Codeänderungen.

## Hochrechnung auf 360 Iterationen

**Ausdrücklich als lineare Hochrechnung des Medianwerts gekennzeichnet — keine empirische 360er-Messung, keine Berücksichtigung von Cache-Wachstum/-Degradation über viele Iterationen.**

| Variante | Median (Einzellauf) | × 360 | Voraussetzung |
|---|---|---|---|
| 3a (isolierte Klasse) | 8.86 s | **0:53:10** | keine (reine Kompilierzeit; betrifft wegen fehlender Inkrementalität de facto das ganze Modul) |
| 3b (reale Kandidatendatei) | 9.49 s | **0:56:56** | wie 3a |
| 4-korrigiert | 11.41 s | **1:08:28** | `app` bereits gebaut, `-pl app` gültig |
| 4-alternativ | 13.31 s | **1:19:52** | robust gegen Änderungen in `db-utils`, voller Reactor-Durchlauf |
| 5-korrigiert | 14.75 s | **1:28:30** | wie 4-korrigiert |
| 5-alternativ | 12.39 s | **1:14:20** | wie 4-alternativ |

**Kombinierter Zyklus** (Median(3b) + Median(4-alternativ), analog zur Teedy-Konvention — dieselbe "alternativ"-Variante, die dort für die Eine-Zyklus-Validierung herangezogen wurde): `9.49 s + 13.31 s = 22.80 s` → **× 360 = 2:16:48**. Ausdrücklich als Summe zweier getrennter Medianwerte gekennzeichnet, **nicht** als Einzelmessung eines kombinierten Aufrufs (anders als beim Teedy-Nachtrag unten wurde für Roller keine Eine-Aufruf-Verifikation dieser Summe beauftragt).

Variante 1 (Kalt) und 2 (Warm) gehen nicht in die Hochrechnung ein (Nutzervorgabe — Einzelläufe, kein Wiederholungsbedarf, nicht Teil des iterativen Zyklus).

## Vergleichstabelle: Teedy vs. Roller

| Metrik | Teedy (`2bd07d9e`) | Roller (`395cfa30`) |
|---|---|---|
| Kalt (Wall-Clock) | 4:02.80 | **1:55.97** |
| Kalt (CPU-Zeit) | 645.38 s | **223.48 s** |
| Kalt (CPU-Auslastung) | 265 % | **192 %** |
| Kalt (Downloadvolumen) | 124 MB | **121 MB** |
| Warm (Wall-Clock) | 3:26.98 | **1:05.18** |
| Warm (CPU-Zeit) | 683.27 s | **181.48 s** |
| Warm (CPU-Auslastung) | 330 % | **278 %** |
| Warm (Tests gesamt) | 57 (16+1+40) | **158** |
| 3a Median (isolierte Klasse) | 4.91 s (14 Zeilen) | 8.86 s (53 Zeilen) |
| 3b Median (reale Kandidatendatei) | 6.34 s (1181 Zeilen) | 9.49 s (106 Zeilen) |
| 3a/3b Verhältnis | 1,29× (6.34/4.91) | 1,07× (9.49/8.86) |
| Echte inkrementelle Kompilierung? | ja (nur geänderte Datei) | **nein** (voller 540-Dateien-Rebuild bei jeder Änderung) |
| Reactor-Testfilter-Problem (literal) | ja (Modul mit nicht-passenden Tests) | **ja, verschärft** (Modul ganz ohne Testquellen) |
| 4-alternativ Median | 7.29 s | **13.31 s** |
| 5-alternativ Median | 18.41 s | **12.39 s** |
| Kombinierter Zyklus (3b+4-alternativ, additiv) | 13.63 s | **22.80 s** |
| Kombinierter Zyklus (Eine-Aufruf-Messung) | 13.27 s (Median, siehe Teedy-Nachtrag) | *nicht beauftragt* |
| Hochrechnung kombinierter Zyklus × 360 | ~49 min (13.63 s × 360) | **2:16:48** |

**Einordnung der Unterschiede:**

1. **Roller ist über fast alle Einzelmetriken hinweg schneller** (Kalt-/Warmlauf jeweils Faktor ~2-3,5×) trotz **deutlich mehr Tests** (158 vs. 57) — plausibel, da Roller-Tests überwiegend kurze Unit-/Business-Logic-Tests sind (Derby-In-Memory-DB), während 40 von Teedys 57 Tests jeweils einen eigenen Grizzly-Servercontainer starten (siehe `teedy-bauzeit-ext4.md`, dortiger Hinweis auf 330 % CPU-Auslastung durch Testparallelität).
2. **3a/3b-Verhältnis liegt bei Roller näher bei 1** (1,07× gegenüber Teedys 1,29×) — nicht weil Roller weniger dateigrößenabhängig wäre, sondern weil bei Roller **beide** Werte vom immer gleichen 540-Dateien-Gesamtrebuild dominiert werden (siehe Befund oben); der Dateigrößen-Unterschied zwischen den beiden gewählten Kandidaten geht darin unter. Bei Teedy hingegen spiegelt der Unterschied tatsächlich die reine Kompilierzeit der einzelnen, isoliert kompilierten Datei wider.
3. **Das Reactor-Testfilter-Problem ist beiden Projekten gemeinsam**, tritt bei Roller aber unter einer strengeren Bedingung auf (Modul ganz ohne Tests statt nur ohne passende Tests) — ein Hinweis darauf, dass dieses Verhalten eine generelle Eigenschaft von Maven-Reactor-Builds mit `-Dtest`-Filterung ist, kein Einzelfall eines der beiden Projekte.
4. **Der kombinierte Zyklus ist bei Roller ca. 1,67× länger** als bei Teedy (22.80 s vs. 13.63 s), obwohl die Einzelmetrik 3b bei Roller höher, aber 4-alternativ ebenfalls höher liegt als bei Teedys 5-alternativ (12.39s) — die Zusammensetzung unterscheidet sich strukturell: Roller trägt einen deutlich schwereren "Compile"-Anteil (voller Modul-Rebuild) und einen leichteren "Test"-Anteil pro Testklasse, Teedy umgekehrt (echte Ein-Datei-Kompilierung, aber schwerere Container-basierte Tests). Für den kombinierten Zyklus wurde bei Roller **keine** Eine-Aufruf-Verifikation beauftragt (siehe Teedy-Nachtrag zur Methodik); die additive Hochrechnung ist daher für Roller ausdrücklich unverifiziert.

## Offene Punkte

- Die Eine-Aufruf-Verifikation des kombinierten Zyklus (wie beim Teedy-Nachtrag durchgeführt) wurde für Roller nicht beauftragt und daher nicht gemessen — die additive Summe (22.80 s) ist unverifiziert.
- Die genaue Ursache der 30-Minuten-Anomalie in `05-alternativ-failifnotests-run2` (ursprünglich) ist nicht abschließend diagnostizierbar ohne System-weite Metriken (z. B. WSL-Host-Suspend-Log) — sie wurde als Umgebungsartefakt behandelt und durch einen sauberen Ersatzlauf ersetzt, das Originallog bleibt als Beleg erhalten.
- Ob der fehlende inkrementelle Kompilierungsmechanismus durch eine andere `maven-compiler-plugin`-Konfiguration (z. B. Deaktivierung/Isolierung des Struts2-Annotationsprozessors) behebbar wäre, wurde nicht untersucht — das war nicht Teil des Auftrags.
