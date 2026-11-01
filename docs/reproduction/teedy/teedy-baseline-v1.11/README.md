# Reproduktionsmaterial: Teedy v1.11 (echte, zitierfähige Baseline)

Siehe `DECISIONS.md`, Eintrag D6, für den vollständigen Kontext, und
`TEST_DISCOVERY_REPORT.md` für die Zusammenfassung.

## Referenz

| Rolle | Referenz | SHA |
|---|---|---|
| Upstream = Baseline (identisch, keine Änderung) | `sismics/docs`, Tag `v1.11` | `59597e962d6b2929d3ec81269e3056e9b54f1a2e` |

Kein `baseline.patch` — die Anwendung wird unverändert untersucht.

## Log-Reihenfolge

| Datei | Zeigt |
|---|---|
| `00-original-test-57-of-57.log` | `mvn -Pdev clean test`, erster Lauf auf `v1.11`: 57/57 Tests grün, ohne jede Codeänderung |
| `01-warm-test-57-of-57.log` | Zweiter Lauf, warmer `.m2`-Cache, zur Kalt/Warm-Bauzeitmessung (D8) |
| `02-app-start-success.log` | `mvn -Pdev -Ddocs.home=... jetty:run` aus `docs-web/`: WebApp `AVAILABLE`, Port 8080 |

## Vorheriges Material (verworfen)

`docs/reproduction/teedy-baseline/` (ohne Versionssuffix) bezieht sich
auf den ursprünglich fälschlich als Baseline verwendeten Fork-Stand
(`ee172985`, 44 Commits vor `v1.11`). Es bleibt als Beleg der Korrektur
erhalten, ist aber **nicht** die zitierfähige Baseline für die Arbeit.
