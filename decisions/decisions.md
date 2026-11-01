# Entscheidungsprotokoll

Führende Fassung ab 2026-11-01, übernommen aus der Projektmappe.

Verworfene Entscheidungen werden nicht gelöscht, sondern als überholt markiert. Jede Entscheidung nennt die Begründung und, wo vorhanden, den Beleg.

## D1 — Ökosystem: Java mit Maven

- **Datum:** 2026-09-13
- **Status:** gültig

Sahin & Daniele (2024) untersuchen 472 Java-Webanwendungen — einzige belastbare Vergleichsbasis. mvn clean test liefert ein einheitliches, skriptbares Interface für Kompilierung und Testausführung. Reife Logging-Konventionen (SLF4J/Log4j).

## D2 — Analyseeinheit: ganze Datei rein, ganze Datei zurück

- **Datum:** 2026-09-13
- **Status:** gültig

Tragender Grund: Die Lokalisierungsentscheidung ist Teil des Messgegenstands (FF1). Belegt durch Tan et al. 2026 §4.3/§5.2.2 (198 von 208 Kompilierfehlern durch fehlenden Klassenkontext) und Li et al. 2024b Ablation (ohne Scope Extension: Position Accuracy −5,4 %, Level Accuracy −11,6 %). Rückfallebene bei >1/3 unvollständigen Ausgaben: Search/Replace mit Eindeutigkeitsprüfung, NICHT Methodenebene.

## D3 — Kandidatenprojekte (Vorauswahl)

- **Datum:** 2026-09-13
- **Status:** überholt durch D9

Fünf Kandidaten statisch vorgeprüft. Ersetzt durch die final entschiedene Auswahl in D9.

## D4 — Umfangsreduktion: 2 Anwendungen, 3 Modelle, 3 Durchläufe, Schritt 6 gestrichen

- **Datum:** 2026-09-13
- **Status:** gültig

Vor Beginn der Experimente festgelegt und dokumentiert, nicht nachträglich aus Zeitdruck. Das Exposé sieht die Streichung der SIEM-Demonstration ausdrücklich vor; FF1 bis FF4 tragen die Arbeit ohne sie. ACHTUNG: Die Zahl 3 Durchläufe ist nach Baltes et al. 2026 Leitlinie 5 noch zu begründen (Offener Punkt 7).

## D5 — Archivierung: ein JSON-Datensatz je Lauf, Rohantworten unverändert aufbewahren

- **Datum:** 2026-09-13
- **Status:** gültig

Angermeir et al. (2025): keine von 18 geprüften Studien vollständig reproduzierbar. Pflichtfelder u. a. run_id, timestamp_utc, model_id/version, temperature, seed, prompt_hash, commit_hash, file_hash vor/nach, raw_response, parse_ok, compile_ok, tests_total/passed, out_of_scope_changes, served_provider, served_quantization. Ein als ungültig markierter Lauf ist ein Messergebnis, keine Panne.

## D6 — Baseline Teedy: v1.11 unverändert, kein Patch

- **Datum:** 2026-09-13
- **Status:** gültig (korrigierte Fassung)

Erste Fassung fror einen Fork-Zwischenstand (ee172985, 44 Commits / 192 Dateien Abstand) ein — nicht zitierfähig. Nacharbeit auf dem Release-Tag ergab: v1.11 braucht keinen der drei Testfixes. Ursache waren Drift-Commits (Jersey 2.33 → 3.0.10 bringt JUnit Jupiter transitiv mit; OCR-Feature aus c2d7f3eb). Verworfener Stand erhalten unter superseded/thesis-baseline-teedy-v1-forkdrift.

## D7 — Teedy-Audit-Log ist ein Fachdatenmodell, kein Security-Logging

- **Datum:** 2026-09-13
- **Status:** gültig

AuditLogType kennt nur CREATE/UPDATE/DELETE, landet ausschließlich in T_AUDIT_LOG, kennt keinen Fehlschlagpfad, führt keine Quell-IP. UserResource.login() Z. 283-330: falsches Passwort wirft nur ForbiddenClientException ohne Logging. ClientException loggt im Konstruktor auf ERROR, ForbiddenClientException erbt nicht davon.

## D8 — Bauzeiten auf ext4, vollständig protokollierte Umgebung

- **Datum:** 2026-09-13
- **Status:** gültig (neu gemessen)

Frühere Werte bleiben in DECISIONS.md stehen, werden aber als „nicht vergleichbar“ eingeordnet: 4:53/1:44 aus clean install -DskipTests gegen verworfene Fork-Drift-Baseline (0 Tests); 19:42/17:05 aus clean test gegen v1.11, aber ohne dokumentierte Ausführungsumgebung. Ergebnisse siehe Blatt „Bauzeiten“.

## D9 — Untersuchungsobjekte: Teedy v1.11 und Apache Roller 6.1.5

- **Datum:** 2026-09-13
- **Status:** gültig

Beide unverändert. Teedy: SHA 59597e96 (Messungen gegen HEAD 2bd07d9e, Java/XML-Diff leer). Roller: Tag roller-6.1.5, SHA 395cfa30 — 6.1.6 auf master ist NICHT freigegeben. Ausschluss Guacamole: Logging-Baseline untypisch vollständig. Ausschluss JSPWiki: A4 nicht erfüllt, Filter nicht aufgeweicht. Reserve: Shopizer.

**Nachweis 2026-11-01**

Messbaum Roller: `~/repos/roller_SecLogBench`, HEAD `395cfa30a7b274f8540424d11404c3e7433243f8`
(auch in `docs/reproduction/roller/logs/00-environment.log` protokolliert).
D10-Stichprobe: 6 von 6 Zeilenzitaten aus `ROLLER_LOGGING_INVENTORY.md` stimmen mit
`git show 395cfa30:<datei>` in Zeilennummer und Inhalt überein
(RollerUserDetailsService.java:50, RollerLoginSessionManager.java:53 und :67,
RoleAssignmentFilter.java:83, JPAUserManagerImpl.java:377, log4j2.xml:72).
Der Zweit-Checkout `/mnt/c/Users/janni/Documents/roller_SecLogBench/roller_SecLogBench`
(master `531f6c45`) ist nicht Grundlage.

Tag-Abgleich (`git ls-remote --tags`, 2026-11-01): `sismics/docs` Tag `v1.11` →
`59597e962d6b2929d3ec81269e3056e9b54f1a2e`; `apache/roller` Tag `roller-6.1.5` →
`395cfa30a7b274f8540424d11404c3e7433243f8`. Beide stimmen mit `targets.yaml` überein.

## D10 — Codeanalysen laufen ausschließlich gegen den Arbeitsbaum der Messungen

- **Datum:** 2026-09-13
- **Status:** gültig

Dritter Fall desselben Fehlertyps: Fork-Drift bei Teedy, Master-Build bei Roller, Zweit-Checkout beim Roller-Inventar (dort existierten authorizeRequestToken() und die mehrstufige denyPermission() am Zielcommit gar nicht). Ein zweiter Checkout desselben Projekts ist keine zulässige Analysegrundlage, auch nicht bei geringem Abstand.

## D11 — .gitignore anpassen: docs/reproduction/ wird derzeit ignoriert

- **Datum:** 2026-09-13
- **Status:** umgesetzt 2026-11-01

.gitignore Zeile 17 schließt docs/* aus, mit !docs/.gitkeep als einziger Ausnahme. Sämtliches Reproduktionsmaterial — Audit-Inventare, Testlogs, Bauzeitprotokolle — liegt damit nur lokal. Vorgesehene Ausnahmen: !docs/reproduction/, !docs/reproduction/**, !docs/*.md. Einzige bewusste Abweichung vom Upstream-Repository.

**Umsetzung 2026-11-01**

Umgesetzt im Repository SecLogBench (nicht im Teedy-Fork): `.gitignore` mit `docs/*`,
`!docs/reproduction/`, `!docs/reproduction/**`, `!docs/*.md`. Das Material aus dem Teedy-Fork,
den ext4-Messbäumen und dem Roller-Messbaum liegt unverändert unter `docs/reproduction/`,
Herkunft und Hashes in `docs/reproduction/PROVENANCE.md`.

## D12 — Zweiteiliges Auswertungsdesign: Modus A und Modus B

- **Datum:** 2026-09-13
- **Status:** gültig

Korrektur einer früheren Fehleinschätzung, Remove-and-Regenerate sei nicht anwendbar. Das Log-LEVEL ist für das Verfahren irrelevant — es zählt die Existenz des Statements im Code. Modus A: Remove-and-Regenerate gegen das vorhandene Statement, ~35-40 Statements in Roller. Modus B: Vergleich gegen das Soll aus dem Ereigniskatalog, beide Anwendungen. Die DIFFERENZ zwischen A und B ist selbst ein Ergebnis.

## D13 — Ableitungsregel Ereigniskatalog: ASVS-Level, Aufnahmeregel, Granularität, Anwendungsunabhängigkeit

- **Datum:** 2026-09-20
- **Status:** ZU TREFFEN

Vorschlag zur Entscheidung: (1) Referenz ist ASVS-Level L2. (2) Aufnahme nur für Punkte der LCS-Liste „always log“ mit Anker in ASVS 16.3.x; NIST 2.1.3 als Absicherung. (3) Ein Ereignis = eine Aktion mit einem Ergebnis. (4) Der Katalog ist anwendungsunabhängig; die Anwendbarkeit wird erst bei der Soll-Annotation bestimmt.

## D14 — Rolle von Ableitung, Katalog und Annotation

- **Datum:** 2026-11-01
- **Status:** ZU TREFFEN

Excel-Ableitung entscheidet über Aufnahme (Regel D13), events.yaml ist der Katalog, Codeanker je Anwendung in annotations/.
