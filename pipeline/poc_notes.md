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
