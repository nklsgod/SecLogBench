# PoC-Vorbereitung: Bau- und Testdauer Teedy

Gemessen am 2026-11-11 im Messbaum `~/repos/Teedy_LogSecBench` (D10), ext4 (`/dev/sdd`).
Die Rohlogs wurden nicht ins Repository übernommen. Diese Notiz fasst sie zusammen.

## Stand und Umgebung

| | |
|---|---|
| Stand | `59597e962d6b2929d3ec81269e3056e9b54f1a2e` (detached HEAD). Tag `v1.11` per `git ls-remote --tags https://github.com/sismics/docs` bestätigt. `git status --porcelain` leer |
| Java | OpenJDK 11.0.32.1 (Ubuntu, `/usr/lib/jvm/java-11-openjdk-amd64`) |
| Maven | 3.8.7 |
| System | WSL2, Kernel 6.18.33.2, 16 Kerne, 15 GiB RAM |

## Bau (wie in D8, Variante 2 „warm“)

```
mvn -B -ntp -Pdev clean test
```

- Wall-Clock 3:00.78 (Maven `Total time: 02:58 min`), CPU 293 %
- `BUILD SUCCESS`, 57 Tests (16 + 1 + 40), 0 Failures, 0 Errors
- `~/.m2/repository` vorher und nachher 614 MB, also keine Downloads

## Befehl je Lauf im PoC

Aufruf im Wurzelverzeichnis des Messbaums:

```
mvn -o -B -ntp -Pdev test -Dtest=TestUserResource -DfailIfNoTests=false
```

Das ist die Variante „4-alternativ“ aus `docs/reproduction/teedy/ext4/teedy-bauzeit-ext4.md`.
`-DfailIfNoTests=false` ist nötig, weil der Filter sonst in `docs-core` mit „No tests were executed!“
abbricht. `-pl docs-web` wird nicht verwendet (siehe Auffälligkeiten).

## Gezielter Test ohne Änderung (3×)

Vorher lief ein ungemessener Vorlauf, damit alle drei Läufe vom selben kompilierten Stand starten.
In allen drei Läufen meldet Maven „Nothing to compile“.

| Lauf | Wall-Clock | Maven Total | Testklasse | CPU | Ergebnis |
|---|---|---|---|---|---|
| 1 | 11.81 s | 10.851 s | 7.484 s | 384 % | 4 Tests, 0 F, 0 E |
| 2 | 9.09 s | 8.201 s | 8.809 s | 324 % | 4 Tests, 0 F, 0 E |
| 3 | 9.81 s | 9.037 s | 6.436 s | 325 % | 4 Tests, 0 F, 0 E |
| **Median** | **9.81 s** | | | | |

## Zeit je Lauf im PoC: nach Änderung an `UserResource.java` (3×)

Jeder Durchgang lief so ab: Leerzeile ans Ende von
`docs-web/src/main/java/com/sismics/docs/rest/resource/UserResource.java` anhängen, Befehl wie oben
ausführen, `git checkout -- <datei>`. „Ablauf“ ist die Zeit vom Einfügen bis nach dem Checkout.
Jeder Lauf hat docs-web neu kompiliert („Compiling 19 source files“). Nach jedem Durchgang war
`git status --porcelain` leer.

| Lauf | Ablauf gesamt | Wall-Clock mvn | Maven Total | Testklasse | Ergebnis |
|---|---|---|---|---|---|
| 1 | 10.45 s | 10.44 s | 9.736 s | 6.891 s | 4 Tests, 0 F, 0 E |
| 2 | 8.91 s | 8.90 s | 8.228 s | 7.158 s | 4 Tests, 0 F, 0 E |
| 3 | 10.87 s | 10.86 s | 10.137 s | 7.269 s | 4 Tests, 0 F, 0 E |
| **Median** | **10.45 s** | | | | |

Die Zeit je Lauf im PoC beträgt also rund **10,5 s** (Spannweite 8,9 bis 10,9 s). Darin enthalten
sind nur Kompilierung und Test, nicht der Modellaufruf.

## Vergleich mit D8 (gegen 2bd07d9e, 2026-09-13)

| | D8 (Median) | jetzt (Median) |
|---|---|---|
| gezielter Test ohne Änderung (4-alternativ) | 7.29 s | 9.81 s |
| Ablauf mit Änderung (06-combined-cycle) | 13.27 s | 10.45 s |

Die Werte liegen in derselben Größenordnung. Die Richtung ist aber nicht einheitlich: Ohne Änderung
ist es jetzt langsamer, mit Änderung schneller. Bei je drei Läufen und einer Streuung von etwa 2 bis
3 s lässt sich daraus keine Ursache ableiten.

## Auffälligkeiten

1. **Java-Patchversion:** jetzt 11.0.32.1, bei D8 11.0.32. Maven ist unverändert.
2. **Detached HEAD im Messbaum:** Der Baum steht jetzt auf 59597e96 statt auf 2bd07d9e
   (Branch `baseline/v1.11-test-discovery`). Code ist gleich, denn der Diff betrifft nur drei
   .md-Dateien. Zurück geht es mit `git switch baseline/v1.11-test-discovery`. `targets.yaml`
   (`measured_head: 2bd07d9e`) wurde nicht geändert.
3. **Zeitstempel lösen Neukompilierung aus:** `git checkout -- <datei>` setzt die Änderungszeit neu.
   Darum kompiliert der erste Lauf nach einem Zurücksetzen docs-web vollständig neu (19 Dateien),
   auch wenn der Inhalt gleich ist. Ein erster Versuch der Reihe „ohne Änderung“ war dadurch
   verfälscht und wurde verworfen. Im PoC tritt der Fall ohnehin nicht auf, weil jeder Lauf eine
   Datei ändert.
4. **Ganzes Modul statt einer Datei:** maven-compiler-plugin 3.1 übersetzt bei jeder Änderung alle
   19 Quelldateien von docs-web, nicht nur die geänderte.
5. **Warum nicht `-pl docs-web`:** In `~/.m2/repository/com/sismics/docs/` liegen Artefakte
   `docs-core` 1.11 und `1.12-SNAPSHOT` unbekannter Herkunft. Mit `-pl docs-web` würde docs-core
   von dort statt aus dem Baum aufgelöst. Der volle Reactor-Aufruf vermeidet das.
6. **Widerspruch zu `pipeline/README.md`:** Die README sieht vor, die Zielanwendung nach `work/`
   auszuchecken. Nach D10 sind Codeanalysen nur im Messbaum zulässig. Ob `work/` für Läufe trotzdem
   zulässig ist (Bau und Test statt Analyse), ist noch zu entscheiden. Die Messung hier lief im
   Messbaum.
7. **Warnungen beim Bau:** nur Hinweise auf veraltete APIs (`LuceneIndexingHandler.java`), keine
   Fehler.

## Handarbeit

Keine. Der Bau lief ohne Eingriffe, offline (`-o`) und ohne Downloads.

---

# Pilot-Vorbereitung: Bau- und Testdauer Roller

Gemessen am 2026-11-16 im Arbeitsbaum der Läufe `~/repos/roller_SecLogBench-runs` (git worktree
neben dem Messbaum `~/repos/roller_SecLogBench`, ext4, `/dev/sdd`). Der Messbaum wurde nicht
berührt. Die Rohlogs wurden nicht ins Repository übernommen. Diese Notiz fasst sie zusammen.

## Stand und Umgebung

| | |
|---|---|
| Stand | `395cfa30a7b274f8540424d11404c3e7433243f8` (detached HEAD, Tag `roller-6.1.5`). `git status --porcelain` leer |
| Java | OpenJDK 11.0.33 (`/usr/lib/jvm/java-11-openjdk-amd64`, über `JAVA_HOME` gesetzt) |
| Maven | 3.8.7 |
| System | WSL2, Kernel 6.18.33.2, 16 Kerne, 15 GiB RAM |

## Bau (wie in der Reproduktion, Variante 2 „warm“)

```
mvn -B -ntp clean test
```

- Wall-Clock 58.20 s (Maven `Total time: 57.665 s`), CPU 230 %
- `BUILD SUCCESS`, 158 Tests, 0 Failures, 0 Errors, 1 übersprungen
- `~/.m2/repository` vorher und nachher 725 MB, also keine Downloads

## Tests zu `UserEdit.java`

Zieldatei des Pilots: `app/src/main/java/org/apache/roller/weblogger/ui/struts2/admin/UserEdit.java`
(299 Zeilen). Es gibt keinen Test, der sie abdeckt:

- Keine Testklasse unter `app/src/test` verweist auf `UserEdit` oder das Paket `ui.struts2.admin`.
  Außerhalb der Datei selbst kommt der Name nur in `struts.xml` und `tiles.xml` vor.
- `business/UserTest` (3 Tests) prüft den `UserManager` der Geschäftsschicht, nicht die Action.
- `ui/struts2/util/UIActionTest` prüft zwei statische Methoden der Oberklasse `UIAction`.
- Das Modul `it-selenium` ist im Reactor auskommentiert und enthält keine Seite zur
  Benutzerverwaltung.

## Möglichkeiten je Lauf, nach Änderung an `UserEdit.java` (je 3×)

Jeder Durchgang lief so ab: Leerzeile ans Ende von `UserEdit.java` anhängen, Befehl ausführen,
`git checkout -- <datei>`. „Ablauf“ ist die Zeit vom Einfügen bis nach dem Checkout. Vorher lief ein
ungemessener Vorlauf (`mvn -o -q -B -ntp compile`). Jeder Durchgang hat alle 540 Quelldateien von
`app` neu kompiliert (wie in `docs/reproduction/roller/roller-bauzeit-ext4.md` beschrieben), endete
mit `BUILD SUCCESS`, und `git status --porcelain` war danach leer.

| Möglichkeit | Befehl | Lauf 1 | Lauf 2 | Lauf 3 | Median | Tests |
|---|---|---|---|---|---|---|
| A: nur kompilieren | `mvn -o -B -ntp compile` | 9.02 s | 8.91 s | 8.43 s | **8.91 s** | keine |
| B: kompilieren und alle Unit-Tests des Moduls `app` | `mvn -o -B -ntp test -pl app` | 59.01 s | 54.71 s | 56.66 s | **56.66 s** | 158, 0 F, 0 E, 1 übersprungen |
| C: kompilieren und `UserTest` (deckt `UserEdit.java` nicht ab) | `mvn -o -B -ntp test -Dtest=UserTest -DfailIfNoTests=false` | 16.61 s | 18.65 s | 16.92 s | **16.92 s** | 3, 0 F, 0 E |

Bei B und C kommen zu den 540 Quelldateien die 60 Testquellen hinzu.

## Auffälligkeiten

1. **Java-Standard des Systems:** Seit dem 2026-11-15 zeigt `/etc/alternatives/java` auf OpenJDK
   21.0.13. Reproduktion und PoC liefen mit OpenJDK 11. Ein erster Durchgang dieser Messung lief
   deshalb unter JDK 21 und wurde mit JDK 11 wiederholt; die Tabelle oben zeigt nur die Werte unter
   JDK 11. Unter JDK 21 (Maven übersetzt weiter mit `release 11`) lagen die Werte bei 8.50 / 8.21 /
   11.00 s (A), 64.03 / 69.51 / 61.90 s (B) und 16.99 / 15.68 / 16.27 s (C), der Bau bei 59.32 s.
2. **Java-Patchversion:** jetzt 11.0.33, in der Reproduktion 11.0.32.
3. **`~/.m2/repository`:** 725 MB statt 614 MB wie in der Reproduktion; während der Messung
   unverändert.
4. **Warnungen beim Bau:** Hinweise auf veraltete APIs und des Struts2-Annotationsprozessors, keine
   Fehler.

## Handarbeit

Keine. Bau und Messung liefen ohne Eingriffe und ohne Downloads.

---

# Tests je Lauf ab dem Pilot: alle Tests der Anwendung

Festlegung vom 2026-11-16: Je Lauf laufen einheitlich für alle Dateien einer Anwendung alle
Tests, nicht mehr ein gezielter Test. Befehle und Zeitlimits stehen in `pipeline/builds.yaml`.

| Anwendung | Befehl je Lauf | Tests | Zeitlimit |
|---|---|---|---|
| Teedy | `mvn -o -B -ntp -Pdev test` (voller Reactor, docs-core aus dem Baum) | 57 (16 + 1 + 40) | 600 s |
| Roller | `mvn -o -B -ntp test -pl app` | 158 (1 übersprungen) | 300 s |

## Dauer Teedy nach einer Leerzeilen-Änderung

Gemessen am 2026-11-16 im Arbeitsbaum `~/repos/Teedy_LogSecBench-runs` (59597e96, sauber),
OpenJDK 11.0.33 über `JAVA_HOME`, Maven 3.8.7. Ablauf je Messung: Leerzeile ans Ende von
`docs-web/src/main/java/com/sismics/docs/rest/resource/UserResource.java`, Befehl,
`git checkout -- <datei>`. Vorher lief ein ungemessener Vorlauf (`mvn -o -B -ntp -Pdev test`,
Maven `Total time: 02:39 min`). Alle Messungen endeten mit `BUILD SUCCESS` und 57 Tests,
0 Failures, 0 Errors; der Baum war danach sauber.

| Variante | Befehl | Ablauf | Kompiliert |
|---|---|---|---|
| ohne clean | `mvn -o -B -ntp -Pdev test` | 174.69 s | docs-web (19 Dateien) |
| mit clean | `mvn -o -B -ntp -Pdev clean test` | 158.66 s | alle Module (184 + 14 + 19 Dateien, dazu Testquellen) |
| ohne clean, zweite Messung | `mvn -o -B -ntp -Pdev test` | 154.61 s | docs-web (19 Dateien) |

Die Dauer bestimmen die Tests, nicht die Kompilierung: docs-web braucht 2:07 bis 2:28 min, docs-core
24 bis 30 s. Zwischen den Varianten ist bei je einer bzw. zwei Messungen kein Unterschied
erkennbar. Eingetragen ist die Variante ohne clean. Der bisherige gezielte Aufruf
(`-Dtest=TestUserResource`, 4 Tests) brauchte rund 10,5 s.

## Dauer Roller

Siehe oben, Möglichkeit B: Median 56.66 s (54.71 bis 59.01 s).
