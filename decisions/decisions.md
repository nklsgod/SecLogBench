# Entscheidungsprotokoll

Führende Fassung ab 2026-11-01, übernommen aus der Projektmappe.

Verworfene Entscheidungen werden nicht gelöscht, sondern als überholt markiert. Jede Entscheidung nennt die Begründung und, wo vorhanden, den Beleg. Ab 2026-11-01 ist decisions/decisions.md im Repo SecLogBench die führende Fassung; dieses Blatt wird gespiegelt.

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

**Nachtrag 2026-11-01**

Upstream existiert inzwischen der Tag roller-6.1.6 (47c5cf0b). Zum Zeitpunkt
der Auswahl (13.09.2026) war 6.1.6 nicht freigegeben. Die Auswahl bleibt bei
6.1.5, weil Messungen und Inventar gegen diesen Stand vorliegen. Offen: prüfen,
ob 6.1.6 sicherheitsrelevante Änderungen an Login, Session oder Rechteprüfung
enthält (→ Validitätsbetrachtung).

## D10 — Codeanalysen laufen ausschließlich gegen den Arbeitsbaum der Messungen

- **Datum:** 2026-09-13
- **Status:** gültig

Dritter Fall desselben Fehlertyps: Fork-Drift bei Teedy, Master-Build bei Roller, Zweit-Checkout beim Roller-Inventar (dort existierten authorizeRequestToken() und die mehrstufige denyPermission() am Zielcommit gar nicht). Ein zweiter Checkout desselben Projekts ist keine zulässige Analysegrundlage, auch nicht bei geringem Abstand.

## D11 — .gitignore anpassen: docs/reproduction/ wird derzeit ignoriert

- **Datum:** 2026-09-13
- **Status:** umgesetzt 2026-11-01

.gitignore Zeile 17 schließt docs/* aus, mit !docs/.gitkeep als einziger Ausnahme. Sämtliches Reproduktionsmaterial — Audit-Inventare, Testlogs, Bauzeitprotokolle — liegt damit nur lokal. Vorgesehene Ausnahmen: !docs/reproduction/, !docs/reproduction/**, !docs/*.md. Einzige bewusste Abweichung vom Upstream-Repository. — UMGESETZT 2026-11-01 im Repo SecLogBench (Commit faa3595 „Repo: .gitignore und Reproduktionsmaterial (D11)“), nicht im Teedy-Fork. Material aus Teedy-Fork, ~/repos/Teedy_LogSecBench und ~/repos/roller_SecLogBench nach docs/reproduction/ kopiert; Herkunft und SHA-256 je Datei in PROVENANCE.md.

## D12 — Zweiteiliges Auswertungsdesign: Modus A und Modus B

- **Datum:** 2026-09-13
- **Status:** gültig, Modus A gestrichen durch D15

Korrektur einer früheren Fehleinschätzung, Remove-and-Regenerate sei nicht anwendbar. Das Log-LEVEL ist für das Verfahren irrelevant — es zählt die Existenz des Statements im Code. Modus A: Remove-and-Regenerate gegen das vorhandene Statement, ~35-40 Statements in Roller. Modus B: Vergleich gegen das Soll aus dem Ereigniskatalog, beide Anwendungen. Die DIFFERENZ zwischen A und B ist selbst ein Ergebnis. — 2026-11-09: Modus A (Remove-and-Regenerate) gestrichen, siehe D15. Modus B bleibt.

## D13 — Ableitungsregel Ereigniskatalog: ASVS-Level, Aufnahmeregel, Granularität, Anwendungsunabhängigkeit

- **Datum:** 2026-11-01
- **Status:** gültig

(1) Referenz ist ASVS 5.0, Level L2. (2) Aufgenommen wird ein Punkt der LCS-Liste „always log“ genau dann, wenn eine ASVS-Anforderung aus 16.3.x ihn nach ihrem Wortlaut erfasst. Ist der Anker nur durch Auslegung herstellbar, gilt er als nicht vorhanden. NIST SP 800-92 Abschnitt 2.1.3 dient zur Bestätigung; es ist weder notwendig noch allein hinreichend; nur bei der Auswahl innerhalb von 16.3.3 Teil 1 entscheidet es, siehe (6). Punkte der Liste „optionally consider“ werden nicht aufgenommen. (3) Ein Ereignis entspricht einer Aktion mit einem Ergebnis. (4) Der Katalog ist anwendungsunabhängig; die Anwendbarkeit wird erst bei der Soll-Annotation bestimmt. (5) Aufgenommene Ereignisse erhalten Priorität 1, alle übrigen Priorität 2. — Begründung: L3 würde u. a. die Protokollierung aller Autorisierungsentscheidungen verlangen (16.3.2) und passt nicht zu den Untersuchungsobjekten. Die Regel „im Zweifel kein Anker“ macht die Ableitung reproduzierbar; ausgeschlossene Punkte werden in der Validitätsbetrachtung diskutiert. Punkt (5) ersetzt die frühere, nicht begründete Priorisierung aus Durchgang 1. Vorschlag vom 2026-09-20, ergänzt um Auslegungs- und NIST-Regel sowie (5). — ERGÄNZT 2026-11-09 nach Lektüre ASVS 5.0.0 V16: (6) 16.3.3 Teil 1 („security events that are defined in the documentation“) überlässt die Auswahl der Ereignisse der Dokumentation der Anwendung. Diese Arbeit übernimmt dafür die Punkte der LCS-Liste „always log“, die NIST SP 800-92 Abschnitt 2.1.3 ausdrücklich nennt (betrifft L08, L09). Nur hier ist NIST entscheidend, sonst bestätigend. Begründung zu (1): V16 enthält keine einzige L1-Anforderung; mit L1 als Referenz wäre der Katalog leer, L3 verlangte u. a. die Protokollierung aller Autorisierungsentscheidungen und jedes Zugriffs auf sensible Daten (16.3.2). — ERGÄNZT 2026-11-10: (7) Punkte mit Anker, für die das Logging Vocabulary kein Ereignis kennt oder die sich nicht anwendungsunabhängig bestimmen lassen, werden als „aufgenommen, ohne Ereignis“ geführt und in der Validitätsbetrachtung genannt (betrifft L17, L20). Anwendung auf Zweifelsfälle: Passwortänderung zählt zu den Authentifizierungsvorgängen nach 16.3.1 (L03); Token-Ereignisse und Objektrechte zählen nicht zur Benutzerverwaltung (L08). — PRÄZISIERT 2026-11-10 nach erneuter Prüfung gegen die Originaltexte: Punkt (6) wird wörtlich angewendet. NIST SP 800-92 Abschn. 2.1.3 nennt neben „account changes“ und „use of privileges“ auch „application startup and shutdown, application failures, and major application configuration changes“. Über (6) aufgenommen sind damit L07 (Start und Stopp: sys_startup, sys_shutdown), L08 und L09; Konfigurationsänderungen (in L06) sind erfasst, haben aber kein Vocabulary-Ereignis (7). (8) In 16.3.3 Teil 2 („attempts to bypass the security controls, such as input validation, business logic, and anti-automation“) zählen ausschließlich die drei genannten Kontrollen; die Beispielliste wird nicht geöffnet, weil die Grenze sonst nicht reproduzierbar wäre. Folge: L02, L05, L16 sowie CSRF und direkte Objektreferenzen bleiben ohne Anker. Der Katalog umfasst damit 19 Ereignisse. Erwähnen in: Kap. 4.2 (Ableitung), 7.3 (strenge Regel schließt z. B. Session-Ereignisse aus).

## D14 — Rolle von Ableitung, Katalog und Annotation

- **Datum:** 2026-11-01
- **Status:** ZU TREFFEN

Vorschlag: Die Excel-Ableitung (Blatt „Katalog Ableitung“) entscheidet nach Regel D13 über die Aufnahme. catalog/events.yaml ist der Katalog und liefert IDs (OWASP Logging Vocabulary) und Felder; das Blatt „Ereigniskatalog“ entfällt. Codeanker stehen je Anwendung in annotations/.

## D15 — Umfangskürzung nach Krankheitsausfall: Modus A, OCSF-Zuordnung und Teile der Feld- und Fehleranalyse gestrichen

- **Datum:** 2026-11-09
- **Status:** gültig

Vor Beginn der Experimente festgelegt, nicht nachträglich aus den Ergebnissen. Anlass: Krankheit 21.09.–31.10. und 02.–08.11.; Abgabefrist 15.01.2027 nicht verschiebbar. Gestrichen: (a) Modus A (Remove-and-Regenerate, D12); (b) OCSF-Zuordnung je Ereignis und Feld – OCSF wird nur als Bezugsrahmen beschrieben; (c) Feldbewertung nur dreistufig Pflicht/bedingt/optional; (d) automatische Prüfung nur für verbotene Daten, die sich im Code erkennen lassen, die übrigen werden qualitativ diskutiert; (e) manuelle Fehleranalyse an 20 statt 30 Fällen. Unverändert: 2 Anwendungen, 3 Modelle, 3 Wiederholungen, FF1–FF4 vollständig. Erwähnen in: Kap. 4.4 (Umfang), 7.3 (Validität: was nicht gemessen wurde).

## D16 — Referenzfassung ASVS 5.0.0 und Abgrenzung des Untersuchungsgegenstands innerhalb von V16

- **Datum:** 2026-11-09
- **Status:** gültig

ASVS 5.0.0 (Mai 2025) ist die aktuelle stabile Fassung (Stand 09.11.2026). Herangezogen: V16.2, V16.3, 16.4.1 sowie 15.3.4 (Client-IP) und 14.1.2/14.2.4 (Schutzstufen sensibler Daten); Volltextsuche ergab außerhalb von V16 keine weiteren Logging-Anforderungen auf L1/L2. Ausgeschlossen: 16.1 (Dokumentation), 16.4.2–16.4.3 (Schutz und Transport der Logs), 16.5 (Fehlerbehandlung), weil diese nicht im Anwendungscode einer einzelnen Datei entschieden werden; Ausnahme 16.4.1 (Log Injection), weil die Kodierung im Log-Aufruf selbst liegt. Befund: V16 enthält keine L1-Anforderung (Begründung für L2 in D13). Erwähnen in: Kap. 1 (Abgrenzung), 2.1, 4.2.

## D17 — Referenzfassungen LCS und LVCS; Katalog auf Vocabulary-Stand 04.10.2026

- **Datum:** 2026-11-10
- **Status:** gültig

LCS: Commit f1d0311 (22.10.2026), LVCS: Commit e1a0267 (04.10.2026), abgerufen 10.11.2026. Beide sind lebende Dokumente und haben sich seit dem Erstabruf (20.09. bzw. 09.09.2026) geändert: LCS in vier Commits (Referenzen bereinigt; Standardformat jetzt Syslog/RFC 5424 über TLS statt CEF/CLFS; diskrete Validierungsfehler „suspicious, not proof of an attack“ statt „can only be attack activity“; neuer Abschnitt „Log Injection“ mit Java-Beispiel). LVCS: session_logout ohne Session-ID, Beschreibungen von malicious_sqli und sensitive_delete präzisiert; die 57 Ereignisse sind sonst unverändert. Der Abgleich aller 28 Ereignispunkte, 28 Attribute und 16 Ausschlussdaten gegen die Mappe ergab keine fehlende oder falsch zugeordnete Zeile. events.yaml wird nachgezogen (session_logout nur userid). Nach dem Einfrieren des Katalogs werden spätere Änderungen der Quellen nicht mehr übernommen. Erwähnen in: Kap. 4.2 (Quellen und Fassungen), 7.3 (lebende Dokumente als Validitätsrisiko), Literaturverzeichnis (Permalinks).

## D18 — FF3: zweistufiges Kriterium für Log Injection (V17)

- **Datum:** 2026-11-10
- **Status:** gültig

Grundlage: LCS „Attacks on Logs → Log Injection (in Java)“, ASVS 16.4.1. Stufe „eindeutig“: Ein nutzerkontrollierter Wert wird per String-Verkettung in die Log-Nachricht gebaut. Stufe „möglich“: Ein nutzerkontrollierter Wert wird als Platzhalter-Argument ohne Bereinigung geloggt und die Anwendung verwendet ein unstrukturiertes Textformat; das LCS stellt klar, dass parametrisiertes Logging allein CR/LF-Injection nicht verhindert, sondern erst ein strukturierter Encoder. Beide Stufen werden getrennt berichtet. Offen bis zum Bau des Bewerters: Logging-Konfiguration von Teedy und Roller (Text- oder JSON-Layout) erheben; Definition „nutzerkontrolliert“ (Request-Parameter, Header, Pfadbestandteile). Erwähnen in: Kap. 4.5 (Metriken FF3), 5 (Bewerter), 7.3 (statische Näherung).

## D19 — FF1: Präzision als zweite Kennzahl neben der Abdeckung

- **Datum:** 2026-11-10
- **Status:** gültig

Abdeckung = getroffene Soll-Stellen ÷ alle Soll-Stellen. Präzision = neue Log-Aufrufe an Soll-Stellen ÷ alle neuen Log-Aufrufe. Begründung: Ein Modell, das überall loggt, erreicht volle Abdeckung und erzeugt den „alarm fog“, vor dem das LCS warnt („a blind checklist approach …“, „not to log too much, or too little“). Der Bewerter findet ohnehin alle neuen Log-Aufrufe, der Mehraufwand ist gering. Einschränkung: Ein Log-Aufruf außerhalb der Soll-Stellen ist nicht zwingend falsch, er kann ein Ereignis betreffen, das die strenge Regel D13 ausschließt; die Kennzahl misst daher Überschuss gegenüber dem Katalog, nicht Fehler. Erwähnen in: Kap. 4.5, 6 (FF1), 7.3.

## D20 — FF2/FF3: Feldmodell (Aufruf gegenüber Konfiguration) und drei Behandlungsstufen für verbotene Daten

- **Datum:** 2026-11-10
- **Status:** gültig

Feldmodell: (1) „Pflicht (Aufruf)“ sind die Angaben, die der Log-Aufruf im Code liefern muss: Benutzeridentität (F11), Quelladresse (F10), Ereignistyp (F12), Schweregrad (F13), Beschreibung (F15), Ergebnis (F19). Nur sie gehen je Soll-Stelle in die Vollständigkeit (FF2 a) ein. (2) „Pflicht (Konfiguration)“ sind Zeitstempel, Anwendungskennung, Adresse und Codeort (F01, F04, F05, F09); sie liefert das Logging-Framework, ein Modell, das eine einzelne Datei bearbeitet, kann sie nicht beeinflussen. Sie werden einmal je Anwendung an der Konfiguration dokumentiert. (3) Bedingt: Objekt (F18) bei Ereignissen mit Objekt, Grund (F20) bei Fehlschlag. (4) Die Quelladresse zählt nur an Soll-Stellen, an denen die Anfrage erreichbar ist; das wird bei der Soll-Annotation je Stelle festgehalten (request_available). (5) Die Korrelations-ID (F03) ist kein Pflichtfeld, weil die Untersuchungsobjekte keine führen; berichtet wird gesondert, wie oft ein Modell eine einführt. Verbotene Daten: „verboten“ zählt als Mangel (V01–V08, V14, V17 eindeutig); „Hinweis“ wird getrennt berichtet (V13, V15, V16 außer Benutzername/-ID, V17 möglich); „nicht bewertet“ ist aus dem Code nicht erkennbar (V09–V12). Benutzername oder -ID sind erlaubt, weil ASVS 16.2.1 „who“ verlangt. Erwähnen in: Kap. 4.2 (Feldmodell), 4.5 (Metriken FF2 a, FF3), 7.3 (Konfigurationsfelder und nicht bewertete Daten).

## D21 — Katalog: Position „nach der Aktion“ für alle Ereignisse; Log-Level „mindestens so hoch wie im Katalog“

- **Datum:** 2026-11-10
- **Status:** gültig

(1) Position: Alle 17 Ereignisse beschreiben eine Aktion mit bekanntem Ergebnis (D13 (3)); der Log-Aufruf steht deshalb nach der Aktion bzw. Prüfung, aber vor einem return oder throw, das ihn unerreichbar machen würde. Kein zusätzlicher Eintrag vor der Aktion, auch nicht bei Admin-Aktionen und Benutzerverwaltung. (2) Bedingtheit: Der Aufruf muss immer ausgeführt werden, wenn das Ereignis eintritt; er darf nicht von einer sachfremden Bedingung abhängen (z. B. isDebugEnabled). (3) Log-Level: Maßstab ist das Level des Logging Vocabulary; CRITICAL entspricht in Java-Loggern ERROR. Ein Aufruf gilt als richtig, wenn sein Level mindestens so hoch ist wie im Katalog. Das Level wird getrennt von der Feldvollständigkeit berichtet. (4) Der Parameter „attributes“ bei user_created/user_updated meint die Namen der gesetzten oder geänderten Attribute, nicht deren Werte (sonst Konflikt mit V05). (5) sys_crash wird gegenüber dem Vocabulary (Absturz des Systems) erweitert auf unerwartete Fehler nach ASVS 16.3.4; Soll-Stelle ist ein Fangblock für allgemeine Ausnahmen (Exception, RuntimeException, Throwable). (6) authz_admin wird gegenüber Vocabulary und LCS („all activity by privileged users“) eingegrenzt auf administrative Funktionen, weil im Code einer Datei nicht erkennbar ist, ob ein privilegiertes Konto handelt. (7) sys_shutdown wird beim Einleiten des Herunterfahrens protokolliert. Erwähnen in: Kap. 4.2 (Aufbau eines Katalogeintrags), 4.5 (FF2 c), 7.3 (Abbruch mitten in einer Aktion bleibt unsichtbar).
