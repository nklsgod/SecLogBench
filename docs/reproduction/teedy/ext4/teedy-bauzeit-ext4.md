# Teedy_LogSecBench — Maven-Bauzeitmessung auf ext4

**SHA:** `2bd07d9e283e89508b3756c0226c38e0b3090aa5` (Branch `baseline/v1.11-test-discovery`)
**Repo:** `~/repos/Teedy_LogSecBench` (ext4, `/dev/sdd` — bestätigt per `df -T .`, siehe [`logs/00-environment.log`](logs/00-environment.log))
**Datum:** 2026-09-13
**Umgebung:** vollständig protokolliert in [`logs/00-environment.log`](logs/00-environment.log) (Kernel, CPU-Modell, RAM, JDK 11.0.32, Maven 3.8.7, Blockgeräte-Typ, HEAD-SHA, `git status --porcelain`).

Alle Rohausgaben liegen unter `docs/reproduction/logs/`; diese Tabelle fasst zusammen und verweist darauf, statt sie zu paraphrasieren.

## Nachweis: kein Produktivcode zwischen genannter SHA und HEAD geändert

Die ursprünglich genannte SHA war `59597e96` (ein Commit vor HEAD `2bd07d9e`, dazwischen liegt ausschließlich der Dokumentations-Commit "Document corrected baseline: Teedy v1.11, unmodified"). Beleg:

```
git diff 59597e96..HEAD -- '*.java' '*.xml' > logs/00-diff-v111-to-head.log
```

→ [`logs/00-diff-v111-to-head.log`](logs/00-diff-v111-to-head.log) ist **0 Zeilen lang**. Belegt: kein Java-/XML-Produktivcode hat sich zwischen den beiden SHAs geändert; die Messung gegen HEAD ist repräsentativ für `59597e96`.

## Einordnung gegenüber früheren Werten (D8, `DECISIONS.md`)

Die bisherigen Werte werden **nicht gelöscht**, sondern bleiben unverändert in `DECISIONS.md` stehen — hier nur neu eingeordnet:

- `4:53 min` / `1:44 min` stammen aus `clean install -DskipTests` gegen die verworfene Fork-Drift-Baseline (Commit `cc501083`, 0 ausgeführte Tests). Anderer Codestand, anderes Ziel (`install` ohne Tests) — **nicht vergleichbar** mit den hier gemessenen `clean test`-Läufen.
- `19:42 min` / `17:05 min` stammen aus `clean test` gegen die aktuelle v1.11-Baseline, aber ohne dokumentierte Ausführungsumgebung — insbesondere fehlt die Angabe des Dateisystems des Arbeitsverzeichnisses. Da ein Dateisystemvergleich bei einem Vergleichsprojekt (Apache Roller) einen Faktor deutlich über zwei ergab, sind Werte ohne diese Angabe nicht belastbar vergleichbar.

Beide Wertepaare werden deshalb als **"nicht vergleichbar"**, nicht als "ungültig" geführt und durch die vorliegende, vollständig protokollierte Messung ersetzt.

**Auffälligkeit:** Der hier gemessene Warmlauf (`clean test`, 3:26 min, siehe unten) liegt um Faktor **~5** unter dem alten `17:05 min`-Wert — deutlich mehr als der Faktor ~2,8, der beim Dateisystemvergleich von Apache Roller (9p vs. ext4) beobachtet wurde. Da die Umgebung des alten Laufs nicht dokumentiert ist, lässt sich die Ursache nicht abschließend zuordnen; zwei plausible, aber unbewiesene Erklärungsanteile:
1. Dateisystem-I/O (wie beim Roller-Vergleich).
2. Parallele Testausführung: Jede der 40 `docs-web`-Testklassen startet einen eigenen Grizzly-Servercontainer. Der hier gemessene Warmlauf erreichte **330 % CPU-Auslastung** bei 16 verfügbaren Kernen — d. h. deutliche Parallelität wurde tatsächlich genutzt. Läuft dieselbe Parallelität auf einem 9p-Mount in I/O-Wait, würde die CPU-Auslastung dort strukturell niedriger ausfallen und die Wall-Clock-Zeit entsprechend steigen. Diese Erklärung ist **plausibel, aber nicht durch eine tatsächliche 9p-Messung in diesem Repository belegt** — offen.

## Tabelle: Einzelläufe (Varianten 1–2, kein Wiederholungsbedarf, gehen nicht in die Hochrechnung ein)

| Lauf | Befehl | Wall-Clock | CPU-Zeit (User+Sys) | CPU-Auslastung | Tests | Log |
|---|---|---|---|---|---|---|
| 1. Kalt (isoliertes `-Dmaven.repo.local`) | `mvn -B -ntp -Pdev clean test -Dmaven.repo.local=$COLD` | 4:02.80 | 645.38 s (604.68+40.70) | 265 % | 57 (16+1+40) | [`01-cold.log`](logs/01-cold.log) |
| 2. Warm (reales `~/.m2/repository`) | `mvn -B -ntp -Pdev clean test` | 3:26.98 | 683.27 s (643.04+40.23) | 330 % | 57 (16+1+40) | [`02-warm.log`](logs/02-warm.log) |

**Kaltlauf-Zusatz:** heruntergeladenes Volumen in `$COLD`: **124 MB** (siehe Ende von `01-cold.log`). Dieser Wert ist netzwerkabhängig (Bandbreite, Auslastung von Maven Central zum Messzeitpunkt) und geht **nicht** in die Hochrechnung ein.

**Warmlauf-Zusatz — Beleg für "wirklich warm":** `~/.m2/repository` war vor dem Warmlauf 614 MB groß und nach dem Warmlauf ebenfalls exakt 614 MB — keine Downloads während des Laufs. (Hinweis: `-ntp` unterdrückt die textuellen `Downloading from`-Zeilen, deshalb wurde die Cache-Größe direkt vor/nach dem Lauf verglichen statt im Log nach diesem String zu suchen.)

**Verifikation Maven-Zeit vs. `/usr/bin/time`:** Kaltlauf Maven meldet `Total time: 04:02 min` (=242 s) gegen `/usr/bin/time`-Elapsed 4:02.80 (=242,8 s) — stimmt bis auf Wrapper-Overhead überein.

## Tabelle: Wiederholungsläufe, Kompilierung (Varianten 3a/3b, je 3 Wiederholungen)

Vor Block 3a und vor Block 3b: je ein ungemessener Settle-Lauf (`mvn -o -q -B -ntp -Pdev compile`), damit alle drei Wiederholungen vom selben kompilierten Ausgangszustand starten. Je Wiederholung: eine Leerzeile in der Zieldatei eingefügt, `mvn -o -q -B -ntp -Pdev compile` gemessen, danach `git checkout --` zurückgesetzt. Nachweis vollständiger Rückstellung nach jeder Wiederholung: [`99-tree-clean.log`](logs/99-tree-clean.log) — alle 6 Einträge leer.

| Variante | Datei | Wdh. 1 | Wdh. 2 | Wdh. 3 | Median | Spannweite | Tests | Logs |
|---|---|---|---|---|---|---|---|---|
| 3a — Konstantenklasse (Untergrenze) | `docs-web/.../constant/BaseFunction.java` (14 Zeilen) | 3.47 s | 5.14 s | 4.91 s | **4.91 s** | 1.67 s | 0 (nur `compile`) | [run1](logs/03a-incremental-compile-basefunction-run1.log) [run2](logs/03a-incremental-compile-basefunction-run2.log) [run3](logs/03a-incremental-compile-basefunction-run3.log) |
| 3b — reale Kandidatendatei | `docs-web/.../resource/UserResource.java` (1181 Zeilen, ~20 REST-Endpunkte) | 4.30 s | 6.34 s | 6.56 s | **6.34 s** | 2.26 s | 0 (nur `compile`) | [run1](logs/03b-incremental-compile-userresource-run1.log) [run2](logs/03b-incremental-compile-userresource-run2.log) [run3](logs/03b-incremental-compile-userresource-run3.log) |

**3a vs. 3b:** `UserResource.java` ist ~84× größer als `BaseFunction.java` (1181 vs. 14 Zeilen) und braucht im Median ~1,4× so lang zum Neukompilieren (6.34 s vs. 4.91 s). Wichtige Einschränkung: `UserResource` wird von keiner anderen Java-Klasse per `import` referenziert (Jersey erkennt REST-Ressourcen über Package-Scanning zur Laufzeit, nicht über Compile-Time-Referenzen — verifiziert per `grep` über alle Java-Dateien und in `docs-web/src/main/webapp/WEB-INF/web.xml`, `jersey.config.server.provider.packages`). Der gemessene Unterschied zeigt also die reine Kompilierzeit der Datei selbst (Größe, Methodenzahl, Importe aus `docs-core`), **nicht** einen Kaskadeneffekt durch abhängige Klassen.

## Befund: Reactor-weite Testfilterung (Variante 4/5, literale Befehle)

Die exakt spezifizierten Befehle `mvn -o -B -ntp -Pdev test -Dtest=TestUserResource` und `-Dtest=TestUserResource,TestSecurity` schlagen **reproduzierbar in allen 3 Wiederholungen** fehl:

```
[ERROR] Failed to execute goal org.apache.maven.plugins:maven-surefire-plugin:3.0.0-M5:test (default-test) on project docs-core: No tests were executed!  (Set -DfailIfNoTests=false to ignore this error.)
```

**Ursache (verifiziert, nicht vermutet):** Das Repo ist ein Multi-Modul-Reactor (`docs-core` → `docs-web-common` → `docs-web`). `TestUserResource` und `TestSecurity` existieren ausschließlich in `docs-web/src/test/java/...`. Der `-Dtest`-Filter wird beim Aufruf vom Repo-Root auf **jedes** Reactor-Modul angewendet; `docs-core` findet 0 passende Tests und Surefire bricht dort mit `failIfNoTests=true` (Default) ab, bevor `docs-web` überhaupt erreicht wird.

Gemessene Zeit-bis-Abbruch (**Zeit bis zum Fehlschlag in `docs-core`, keine Testausführungszeit**):

| Variante | Wdh. 1 | Wdh. 2 | Wdh. 3 | Logs |
|---|---|---|---|---|
| 4-literal (`-Dtest=TestUserResource`) | 2.77 s | 2.30 s | 3.30 s | [run1](logs/04-incremental-test-single-run1.log) [run2](logs/04-incremental-test-single-run2.log) [run3](logs/04-incremental-test-single-run3.log) |
| 5-literal (`-Dtest=TestUserResource,TestSecurity`) | 1.20 s | 1.21 s | 1.19 s | [run1](logs/05-literal-run1.log) [run2](logs/05-literal-run2.log) [run3](logs/05-literal-run3.log) |

Diese Werte fließen **nicht** in die Metrik- oder Hochrechnungstabelle ein — sie sind BUILD-FAILURE-Zeiten, keine erfolgreichen Testläufe.

## Tabelle: Wiederholungsläufe, Testausführung (Varianten 4/5, je zwei korrigierte Ausprägungen, je 3 Wiederholungen)

Zwei Korrekturen des literalen Befehls wurden gemessen, mit unterschiedlichen Voraussetzungen:

- **korrigiert** (`-pl docs-web`): überspringt `docs-core`/`docs-web-common` vollständig — schnell, setzt aber voraus, dass beide Module bereits gebaut/im lokalen Repository verfügbar sind. Ändert sich eine Datei in `docs-core`, wird das von `-pl docs-web` **nicht** erkannt.
- **alternativ** (`-DfailIfNoTests=false`): durchläuft den vollständigen Reactor (kompiliert `docs-core` bei Bedarf neu), filtert aber nur die passenden Tests. Robuster, dafür etwas teurer.

| Variante | Wdh. 1 | Wdh. 2 | Wdh. 3 | Median | Spannweite | Tests | Logs |
|---|---|---|---|---|---|---|---|
| 4-korrigiert (`-Dtest=TestUserResource -pl docs-web`) | 8.30 s | 6.69 s | 6.34 s | **6.69 s** | 1.96 s | 4 | [run1](logs/04-korrigiert-pl-docsweb-run1.log) [run2](logs/04-korrigiert-pl-docsweb-run2.log) [run3](logs/04-korrigiert-pl-docsweb-run3.log) |
| 4-alternativ (`-Dtest=TestUserResource -DfailIfNoTests=false`) | 7.20 s | 8.30 s | 7.29 s | **7.29 s** | 1.10 s | 4 | [run1](logs/04-alternativ-failifnotests-run1.log) [run2](logs/04-alternativ-failifnotests-run2.log) [run3](logs/04-alternativ-failifnotests-run3.log) |
| 5-korrigiert (`-Dtest=TestUserResource,TestSecurity -pl docs-web`) | 11.99 s | 16.56 s | 14.57 s | **14.57 s** | 4.57 s | 6 (4+2) | [run1](logs/05-korrigiert-pl-docsweb-run1.log) [run2](logs/05-korrigiert-pl-docsweb-run2.log) [run3](logs/05-korrigiert-pl-docsweb-run3.log) |
| 5-alternativ (`-Dtest=TestUserResource,TestSecurity -DfailIfNoTests=false`) | 17.37 s | 18.41 s | 20.22 s | **18.41 s** | 2.85 s | 6 (4+2) | [run1](logs/05-alternativ-failifnotests-run1.log) [run2](logs/05-alternativ-failifnotests-run2.log) [run3](logs/05-alternativ-failifnotests-run3.log) |

Zwischen den Wiederholungen von Variante 4/5 wurde am Code nichts geändert — die Streuung (Spannweite bis zu 4.57 s bei 5-korrigiert) spiegelt JVM-Start-, Dateisystem-Cache- und Hintergrundlast-Effekte wider, nicht Codeänderungen.

## Hochrechnung auf 360 Iterationen

**Ausdrücklich als lineare Hochrechnung des Medianwerts gekennzeichnet — keine empirische 360er-Messung, keine Berücksichtigung von Cache-Wachstum/-Degradation über viele Iterationen.**

| Variante | Median (Einzellauf) | × 360 | Voraussetzung |
|---|---|---|---|
| 3a (Konstantenklasse) | 4.91 s | **0:29:28** | keine (reine Kompilierzeit) |
| 3b (reale Kandidatendatei) | 6.34 s | **0:38:02** | keine (reine Kompilierzeit) |
| 4-korrigiert | 6.69 s | **0:40:08** | `docs-core`/`docs-web-common` bereits gebaut, `-pl docs-web` gültig |
| 4-alternativ | 7.29 s | **0:43:44** | robust gegen Änderungen in `docs-core`, voller Reactor-Durchlauf |
| 5-korrigiert | 14.57 s | **1:27:25** | wie 4-korrigiert |
| 5-alternativ | 18.41 s | **1:50:28** | wie 4-alternativ |

Variante 1 (Kalt) und 2 (Warm) gehen nicht in die Hochrechnung ein (Nutzervorgabe — Einzelläufe, kein Wiederholungsbedarf, nicht Teil des iterativen Zyklus).

## Nachtrag: kombinierter Iterationszyklus in einem Aufruf gemessen (Punkt 11)

Bisher wurde der kombinierte Zyklus additiv aus zwei getrennten Messungen abgeleitet: `Median(3b) + Median(4-alternativ) = 6.34 s + 7.29 s = 13.63 s`. Diese Annahme wurde jetzt direkt gemessen, in einem einzigen Aufruf pro Wiederholung: Leerzeile in `UserResource.java` einfügen → `mvn -o -B -ntp -Pdev test -Dtest=TestUserResource -DfailIfNoTests=false` → `git checkout --` → `git status --porcelain` protokolliert (jeweils leer, vollständige Rückstellung bestätigt).

| Wdh. 1 | Wdh. 2 | Wdh. 3 | Median | Spannweite | Tests | Logs |
|---|---|---|---|---|---|---|
| 14.07 s | 12.29 s | 13.27 s | **13.27 s** | 1.78 s | 4 | [run1](logs/06-combined-cycle-run1.log) [run2](logs/06-combined-cycle-run2.log) [run3](logs/06-combined-cycle-run3.log) |

**Vergleich mit der additiven Vorhersage:** Gemessener Median **13.27 s** gegenüber vorhergesagten **13.63 s** — eine Differenz von **0.36 s (≈2,6 %)**, kleiner als die beobachtete Spannweite einer einzelnen Wiederholungsreihe (1.78 s). Der gemessene Wert liegt damit **nicht deutlich unter** der additiven Vorhersage, sondern innerhalb des normalen Messrauschens.

**Korrektur/Einordnung:** Entgegen der eingangs formulierten Erwartung ("falls deutlich darunter, war die Addition eine Überschätzung") bestätigt diese Messung, dass `Median(3b) + Median(4-alternativ)` für Teedy eine **belastbare Näherung** ist, keine Überschätzung. Grund: Beide Teilmessungen (3b: reiner `compile`; 4-alternativ: voller Reactor-Testlauf inkl. Kompilierung) und der kombinierte Einzelaufruf durchlaufen dieselben Maven-Lifecycle-Phasen in derselben Reihenfolge (`compile` vor `test`), sodass die Summe der Einzelmedianwerte den tatsächlichen Ablauf gut abbildet — anders als etwa bei Aufrufen mit sich überschneidenden oder kollidierenden Phasen, wo Additivität nicht zu erwarten wäre. **Keine Korrektur der Hochrechnungstabelle nötig**; der Excel-Tabelle "Bauzeiten" sollte diese direkte Messung (13.27 s Median) als Bestätigungswert neben der additiven Herleitung ergänzt werden, nicht als Ersatz.

## Offene Punkte

- Die Ursache für den Faktor-5-Unterschied zum alten `17:05 min`-Wert (Dateisystem vs. Parallelitäts-/I/O-Effekt) ist **nicht abschließend belegt** — die alte Messung dokumentiert weder Dateisystem noch CPU-Auslastung. Diese Messung liefert nur die neuen, vollständig protokollierten Werte; ein direkter Vorher-Nachher-Vergleich derselben Maschine auf beiden Dateisystemen wurde nicht durchgeführt.
- Ob `-pl docs-web` oder `-DfailIfNoTests=false` für einen produktiven CI-Zyklus vorzuziehen ist, hängt vom tatsächlichen Änderungsverhalten ab (wie oft ändert sich `docs-core` zwischen Iterationen) — das wurde hier nicht gemessen und ist projekt-/prozessabhängig.
- Das heruntergeladene Volumen im Kaltlauf (124 MB) ist eine Momentaufnahme mit Netzwerkabhängigkeit, keine stabile Konstante.
