# Testnachweis & Anwendungsstart — Teedy v1.11 (echte Baseline)

**Diese Fassung ersetzt eine frühere Version, die fälschlich einen
Fork-Zwischenstand (`ee172985`, 44 Commits vor `v1.11`) als Baseline
verwendete. Details der Korrektur: `DECISIONS.md`, Eintrag D6.**

## Ergebnis in Kürze

Bei Teedy `v1.11` (`sismics/docs`, SHA
`59597e962d6b2929d3ec81269e3056e9b54f1a2e`) sind **weder Testkorrekturen
noch Produktivcode-Änderungen nötig**. Die Testsuite läuft nativ
vollständig grün, die Anwendung startet mit einem einzigen
Umgebungs-Flag.

## Wie es dazu kam

Eine erste Untersuchung war auf einem Fork-Stand (`ee172985`, 44 Commits
nach `v1.11`) durchgeführt worden und hatte dort tatsächliche Probleme
gefunden: 0 ausgeführte Tests (fehlende `junit-vintage-engine`, weil
Jersey 3.0.10 zusätzlich JUnit Jupiter mitbringt) sowie drei fehlerhafte
Testerwartungen. Ein Kontrolldiff zeigte jedoch, dass genau die vier
betroffenen Dateien zwischen `v1.11` und `ee172985` bereits verändert
worden waren (246 Zeilen) — die gefundenen Probleme waren also
Artefakte des Upstream-Drifts (u. a. vermutlich der Jersey-2.33→3.0.10-
Migration inkl. `javax.*`→`jakarta.*`-Namensraumwechsel), nicht
Eigenschaften von Teedy v1.11 selbst.

Die Untersuchung wurde deshalb direkt auf `v1.11` wiederholt.

## Testlauf auf v1.11 (unverändert, kein Patch)

```
mvn -B -ntp -Pdev clean test
```

| Modul | Tests | Ergebnis |
|---|---|---|
| Docs Core | 16 | grün |
| Docs Web Commons | 1 | grün |
| Docs Web | 40 | grün |
| **Gesamt** | **57** | **BUILD SUCCESS** |

Kein Vintage-Engine-Fix nötig — bei Jersey 2.33 (`v1.11`) wählt Surefire
automatisch den klassischen JUnit-4-Provider, da keine JUnit-Jupiter-
Transitivität vorliegt. Keine der drei später als fehlerhaft
identifizierten Testerwartungen existiert in der `v1.11`-Fassung der
betroffenen Testdateien — u. a. weil das OCR-Feature (`ocr_enabled`,
`/app/ocr`) zum Zeitpunkt von `v1.11` noch gar nicht implementiert war.

## Anwendungsstart auf v1.11

```
cd docs-web
mvn -Pdev -Ddocs.home=<beschreibbares Verzeichnis> jetty:run
```

Zwei Hinweise, beide reine Aufruf-/Umgebungssache, kein Codeeingriff:

1. **Aus dem `docs-web`-Verzeichnis starten**, nicht per `-pl docs-web`
   vom Repo-Root aus — die `v1.11`-Fassung des POMs referenziert
   `overrideDescriptor` relativ (`src/dev/main/webapp/web-override.xml`),
   was bei anderem Arbeitsverzeichnis nicht auflöst. Genau das
   beschreibt auch die README (`mvn jetty:run` „From the docs-web
   directory").
2. **`-Ddocs.home=<Pfad>` setzen**, da `/var/docs` unter Linux ohne
   Root-Rechte nicht beschreibbar ist (`DirectoryUtil.getBaseDataDirectory()`).

Der bei der Fork-Basis nötige `tempDirectory`-Workaround für Jetty
(JSP-Scratch-Directory-Bug unter Jetty 11 + `jetty-jsp` auf
9p/drvfs-Mounts) entfällt bei `v1.11` — dort läuft Jetty 9.4.51, das
diesen Bug nicht zeigt.

Verifiziert:

| Prüfung | Ergebnis |
|---|---|
| `GET /docs-web/` | HTTP 200 |
| `GET /docs-web/api/app` | HTTP 200, `"current_version":"1.11"`, kein `ocr_enabled`-Feld |
| `POST /docs-web/api/user/login` (`admin`/`admin`) | HTTP 200, gültiger `auth_token`-Cookie |

## Bauzeit

Siehe `DECISIONS.md`, Eintrag D8, für die vollständige kalt/warm/
inkrementell-Aufschlüsselung. Kernaussage: Inkrementelles Kompilieren
ist mit ~22 s sehr schnell; eine volle Testausführung dauert unabhängig
von Cache-Zustand ~17–20 Minuten, weil jede der 40 Testklassen einen
eigenen Grizzly-Testcontainer startet — das ist der Flaschenhals, nicht
Abhängigkeitsauflösung.

## Geänderte Dateien gegenüber v1.11

**Keine.** Die Baseline ist `v1.11`, unverändert. Es existiert kein
`baseline.patch` für diesen Stand.

## Protokolle

- `../teedy-v111-original-test.log` — erster Testlauf auf `v1.11` (57/57 grün)
- `../teedy-v111-warm-test.log` — zweiter Testlauf, warmer Cache
- `../teedy-v111-jetty-run4.log` — erfolgreicher Anwendungsstart (aus `docs-web`, mit `-Ddocs.home`)
