# Entscheidungsprotokoll

## D6 — Baseline Teedy: Korrektur auf echtes Release v1.11

**Datum:** 2026-09-13 (korrigiert, ersetzt die ursprüngliche Fassung von D6)

**Vorgeschichte:** Eine erste Fassung dieses Eintrags fror `baseline/test-discovery`
(Fork-Stand `ee172985`, 44 Commits / 192 Dateien vor `v1.11`) als „Baseline"
ein und bezeichnete den Upstream-Drift als „nicht Teil dieser Entscheidung".
Das war falsch: Ein Diff auf Basis eines beliebigen Fork-Zwischenstands ist
nicht zitierfähig als „Teedy v1.11". Die Fassung wurde verworfen, nicht nur
ergänzt. Der alte Tag ist unter
`superseded/thesis-baseline-teedy-v1-forkdrift` erhalten (SHA `cc501083`).

### Prüfung: Sind die vier Dateien zwischen v1.11 und Fork-Basis unverändert?

```
git diff v1.11 ee172985 --stat -- docs-web/pom.xml docs-web-common/pom.xml \
  docs-web/src/test/java/com/sismics/docs/rest/TestAppResource.java \
  docs-web/src/test/java/com/sismics/docs/rest/TestDocumentResource.java
```
Ergebnis: alle vier Dateien geändert, 246 Zeilen Diff (u. a.
`TestAppResource.java` 302 Zeilen verschoben). Der billige Weg
("Patch auf v1.11 anwenden") entfällt — Nacharbeit direkt auf `v1.11`
durchgeführt.

### Ergebnis der Nacharbeit: v1.11 benötigt keinen der drei Testfixes

Branch `baseline/v1.11-test-discovery`, direkt von Tag `v1.11`
(`59597e962d6b2929d3ec81269e3056e9b54f1a2e`) abgezweigt, **ohne jede
Codeänderung**:

```
mvn -B -ntp -Pdev clean test   (Reactor: docs-core, docs-web-common, docs-web)
→ docs-core:        16/16 Tests grün
→ docs-web-common:   1/1 Test grün
→ docs-web:         40/40 Tests grün
BUILD SUCCESS, Total time: 19:42 min (erster Lauf, teils kalter Cache
für ältere Jersey-2.33-Abhängigkeiten, die die Fork-Basis nicht mehr
referenziert)
```

**Root-Cause-Korrektur:** Das „0 Tests"-Problem und die drei fehlerhaften
Testerwartungen (OCR-Default, `/app/ocr` GET-vs-POST, `file_id` bei
Dokument 2) sind **keine Eigenschaft von Teedy v1.11**. Sie sind
Artefakte der 44 Commits Upstream-Drift zwischen `v1.11` und der
Fork-Basis `ee172985` — vermutlich der Wechsel von Jersey 2.33
(`javax.*`-Namensraum, an `v1.11` bestätigt) auf Jersey 3.0.10
(`jakarta.*`-Namensraum, an der Fork-Basis bestätigt), der Jersey dazu
brachte, zusätzlich JUnit Jupiter mitzubringen. Belege:

- `docs-web/pom.xml` bei `v1.11`: `org.glassfish.jersey.version = 2.33`,
  `junit.junit.version = 4.13.1`, keine JUnit-Jupiter-Transitivität —
  Surefire wählt den klassischen JUnit4-Provider ohne fremdes Zutun.
- Die Existenz des OCR-Features selbst stammt aus Commit `c2d7f3eb`
  ("feat: add option to disable OCR (#768)"), einem der 44
  Drift-Commits — `v1.11` kennt `ocr_enabled` im `/app`-Endpoint noch
  gar nicht (bestätigt per `curl`, siehe unten), die Testerwartung dazu
  existierte in der `v1.11`-Fassung von `TestAppResource.java` folglich
  nicht.

### Referenzen (korrigiert)

| Rolle | Referenz | SHA |
|---|---|---|
| Upstream = Baseline (identisch) | `sismics/docs`, Tag `v1.11` | `59597e962d6b2929d3ec81269e3056e9b54f1a2e` |
| Baseline-Tag (Doku-Commit, kein Codepatch) | `thesis-baseline-teedy-v1` | *(neu gesetzt, siehe Git-Historie)* |
| Verworfen (Fork-Drift-Fix, nicht zitierfähig) | `superseded/thesis-baseline-teedy-v1-forkdrift` | `cc50108387fe4930669f7aecdf5dbce77614617c` |

Es gibt **keinen** `baseline.patch` mehr für den Code. Die Baseline
*ist* `v1.11`, unverändert. Für die Arbeit zitierfähig als: „untersucht
wurde Teedy v1.11 (`sismics/docs`, SHA `59597e96...`), unverändert."

### App-Start bei v1.11

`mvn -Pdev jetty:run` **aus dem `docs-web`-Verzeichnis** (wie in der
README verlangt — bei Aufruf über `-pl docs-web` vom Repo-Root aus
schlägt die relative Pfadauflösung von `overrideDescriptor` in der
`v1.11`-Fassung des POMs fehl, das ist ein reiner Arbeitsverzeichnis-
Effekt der Maven-Aufrufart, keine Diskrepanz zum README). Einzige
nötige Zutat: `-Ddocs.home=<beschreibbares Verzeichnis>` (Umgebungs-
Property, kein Codeeingriff, wegen `/var/docs` unter Linux). Der
`tempDirectory`-Fix, der bei der Fork-Basis (Jetty 11 + `jetty-jsp`)
nötig war, wird bei `v1.11` (Jetty 9.4.51) **nicht** benötigt — dort
tritt der JSP-Scratch-Directory-Bug nicht auf.

Verifiziert:
- `GET /docs-web/` → HTTP 200
- `GET /docs-web/api/app` → HTTP 200, `"current_version":"1.11"`, **kein**
  `ocr_enabled`-Feld (Feature existiert in `v1.11` noch nicht)
- `POST /docs-web/api/user/login` (`admin`/`admin`) → HTTP 200, gültiger
  `auth_token`-Cookie

### A2/A3-Bewertung (korrigiert)

Mit dem echten `v1.11`-Stand als Baseline entfällt die A2-Diskussion um
„manuelle Patches" vollständig — es gibt keine. A3 (95-%-Testschwelle)
ist mit 40/40 (100 %) unstrittig erfüllt, keine dokumentierte Ausnahme
nötig.

## D7 — Audit-Log-Inventar

Unverändert gültig für `v1.11`. Stichprobe bestätigt: `AuditLogType`
(nur `CREATE`/`UPDATE`/`DELETE`), `AuditLogDao.create()` (keine
Logger-Aufrufe, nur `EntityManager.persist`) und die
`ForbiddenClientException`-Nutzung in `UserResource` (kein Logger, kein
DB-Eintrag bei Login-Fehlschlag) sind bei `v1.11` byte-identisch zur
Fork-Basis. Vollständige Analyse unverändert in `AUDIT_LOG_INVENTORY.md`.

## D8 — Bauzeitmessung (korrigiert auf v1.11-Baseline)

**Datum:** 2026-09-13

| Lauf | Befehl | Dauer | Bemerkung |
|---|---|---|---|
| Erstlauf (teils kalter Cache für Jersey-2.33-Abhängigkeiten) | `mvn -B -ntp -Pdev clean test` | 19:42 min | docs-web allein: 17:23 min |
| Zweitlauf (voll warmer `.m2`-Cache) | `mvn -B -ntp -Pdev clean test` | 17:05 min | docs-web allein: 15:25 min |
| Inkrementell, Kompilierprüfung (1 Datei berührt, offline, kein `clean`) | `mvn -o -q -B -ntp -Pdev compile` | **~22 s** | Reactor-weit |
| Inkrementell, volle Testausführung (1 Datei berührt, offline, kein `clean`) | `mvn -o -q -B -ntp -Pdev test` | **≥ 20 min, abgebrochen** | siehe Befund unten |

**Zentraler Befund — die Hochrechnung auf 360 Läufe hängt entscheidend
davon ab, ob pro Lauf nur kompiliert oder auch getestet wird:**

Der Kompilierschritt profitiert stark vom warmen Zustand (19:42 min →
22 s), weil dort Abhängigkeitsauflösung und Neukompilation der
Bottleneck sind. Die **Testausführung profitiert davon fast gar
nicht** (19:42 → 17:05 min, nur ~13 %): Der Bottleneck ist hier der
`jersey-test-framework-provider-external`-Aufbau — jede der 40
Testklassen startet einen eigenen Grizzly-Servercontainer (Anlaufzeiten
von 15 bis über 90 Sekunden pro Klasse, sichtbar in den Einzel-Logs).
Surefire hat keinen Mechanismus, unveränderte Tests zu überspringen;
`mvn -o test` ohne `clean` führt weiterhin alle 40 Testklassen aus. Der
inkrementelle Testlauf wurde nach 20 Minuten abgebrochen, ohne
Anzeichen, schneller als der volle Lauf zu sein — er wurde nicht zu
Ende gemessen, weil die Fortsetzung keinen zusätzlichen Erkenntniswert
gehabt hätte.

**Konsequenz für die Hochrechnung (360 Läufe):**

- **Nur Kompilierprüfung** (kein Testlauf pro Iteration): 360 × ~22 s ≈
  **2,2 Stunden** — an einem Tag durchführbar.
- **Volle Testausführung pro Iteration**: 360 × ~17 min ≈ **~102 Stunden
  (~4,3 Tage)** — nicht an einem Tag durchführbar, eher über eine Woche
  verteilt oder parallelisiert.

Die ursprüngliche Annahme („20–60 s pro Durchlauf, 3–4 Stunden gesamt")
gilt **nur für den reinen Kompilierschritt**, nicht wenn die Test-Suite
pro Iteration mitläuft. Das muss vor Planung der 360 Läufe festgelegt
werden: Kompilierprüfung allein reicht aus, wenn AL-Bench nur syntaktische
Korrektheit des generierten Log-Statements prüft; erst eine
Regressionsprüfung würde die volle Suite erfordern (vgl. auch die
Einschränkung zu Kapitel 7.3 zur begrenzten Aussagekraft von 55 Tests
bei 217 Java-Dateien).
