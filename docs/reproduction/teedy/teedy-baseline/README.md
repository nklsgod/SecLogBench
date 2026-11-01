# Reproduktionsmaterial: Teedy Baseline-Fix (`thesis-baseline-teedy-v1`)

Siehe `DECISIONS.md`, Eintrag D6, für den vollständigen Kontext.

## Referenzen

| Rolle | Referenz | SHA |
|---|---|---|
| Upstream (Original) | `sismics/docs`, Tag `v1.11` | `59597e962d6b2929d3ec81269e3056e9b54f1a2e` |
| Fork-Basis (vor dieser Session) | `nklsgod/Teddy_LogSecBench` | `ee172985c43e87dbdbfe1cb37998fb8075f68b1b` |
| Baseline (nach 4-Datei-Patch) | Tag `thesis-baseline-teedy-v1` | `cc50108387fe4930669f7aecdf5dbce77614617c` |

`baseline.patch` ist der Diff Fork-Basis → Baseline, beschränkt auf die vier
geänderten Dateien (2× `pom.xml`, `TestAppResource.java`,
`TestDocumentResource.java`). Er enthält **nicht** den Upstream-Drift
zwischen `v1.11` und der Fork-Basis (44 Commits, 192 Dateien) — dieser
Drift ist vorbestehend und nicht Teil der Thesis-Korrektur.

## Log-Reihenfolge

| Datei | Zeigt |
|---|---|
| `00-original-build-0-tests.log` | Ausgangszustand: `docs-web`/`docs-web-common` mit 0 ausgeführten Tests |
| `01-vintage-engine-fix-TestUserResource.log` | Nach `junit-vintage-engine`-Fix, gezielt `TestUserResource`: 4/4 grün |
| `02-targeted-fix-TestAppResource-TestDocumentResource.log` | Nach den drei Testkorrekturen, gezielt: 16/16 grün |
| `03-full-suite-55-of-55.log` | Vollständige `docs-web`-Suite: 55/55 grün, `BUILD SUCCESS` |
| `04-app-start-success.log` | `mvn -Pdev jetty:run`: WebApp `AVAILABLE`, Port 8080 |

Lizenzhinweis (GPL-2.0): Es wird nur `baseline.patch` verteilt, keine
vollständigen modifizierten Dateien.
