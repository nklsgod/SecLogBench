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

## D13 — Ableitungsregel Ereigniskatalog (bereinigte Fassung vom 10.11.2026)

- **Datum:** 2026-11-01
- **Status:** gültig

Bereinigte Fassung. Sie ersetzt den gewachsenen Text vom 01., 09. und 10.11.; die Entwicklung steht in der Änderungshistorie. Referenz ist ASVS 5.0.0 auf Level 2: V16 enthält keine L1-Anforderung, L3 verlangte u. a. alle Autorisierungsentscheidungen und jeden Zugriff auf sensible Daten (16.3.2). (1) Kandidaten sind die 21 Punkte der LCS-Liste „always log“. Die Liste „optionally consider“ bleibt außen vor. (2) Ein Kandidat wird aufgenommen, wenn (a) ASVS 16.3.1 bis 16.3.4 ihn auf Level 2 nach Wortlaut und Gliederung des Standards nennt oder (b) NIST SP 800-92 Abschn. 2.1.3 ihn in der Gruppe „account information“ nennt. Grundlage für (b) ist 16.3.3 Teil 1 („security events that are defined in the documentation“): Die Auswahl liegt bei der Dokumentation der Anwendung; fehlt sie wie bei beiden Untersuchungsobjekten, tritt die bei NIST beschriebene gängige Praxis an ihre Stelle. NIST beschreibt („some of the most commonly logged types of information“), es verlangt nicht. Die drei übrigen NIST-Gruppen (client requests and server responses, usage information, significant operational actions) werden nicht herangezogen: Sie beschreiben Betriebs- und Nutzungsprotokollierung, die ASVS V16 vom Sicherheits-Logging abgrenzt („Security logs are distinct from error or performance logs“). (3) Vorrang: Was ASVS ausdrücklich einem höheren Level zuweist, wird über (b) nicht aufgenommen. (4) Lesart der Beispiellisten: In 16.3.3 Teil 2 zählen die drei genannten Kontrollen input validation, business logic und anti-automation; sie entsprechen den Abschnitten V2.2 bis V2.4. Kontrollen anderer Kapitel (z. B. V7 Session Management, V1.5 Deserialisierung) sind nicht erfasst. In 16.3.4 ist ein „security control failure“ der Ausfall einer Kontrolle, nicht ihr Ansprechen. (5) Wird ein Punkt über (b) aufgenommen, dann in dem Umfang, den NIST nennt (Kontoänderungen einschließlich Anlage, Löschung und Rechtevergabe; Nutzung von Rechten). (6) Einem aufgenommenen Punkt werden die Ereignisse des Logging Vocabulary nach drei Kriterien zugeordnet. Deckung: Das Ereignis bezeichnet einen Vorgang, den der Wortlaut des Punktes oder seines Ankers nennt. Vorgang: Es entsteht aus einem einzelnen Vorgang mit einem Ergebnis im Kontrollfluss, nicht aus dem Vergleich mehrerer Vorgänge über die Zeit und nicht aus Signaturen. Keine Dublette: Es ist kein Spezialfall und keine Zusammensetzung eines bereits aufgenommenen Ereignisses. Zur Deckung bei 16.3.1 („all authentication operations … including successful and unsuccessful attempts“): erfasst ist (i) jeder Versuch, sich mit einem Nachweis zu authentifizieren, erfolgreich oder nicht (Anmeldung, Fehlversuche, Sperre, Vorlage eines widerrufenen Tokens), und (ii) ein Vorgang an einem Authentifizierungsmerkmal nur, soweit ASVS ihn im Kapitel V6 regelt (Passwortänderung, 6.2.2 und 6.2.3). Ausstellen, Widerrufen und Löschen von Token regelt ASVS in V7, V9 und V10; sie sind nicht erfasst. (7) Punkte ohne passendes Vocabulary-Ereignis werden als „aufgenommen, nicht messbar“ geführt und in der Validitätsbetrachtung genannt. (8) Der Katalog ist anwendungsunabhängig; die Anwendbarkeit wird bei der Soll-Annotation festgestellt. — Ergebnis der Anwendung (nicht Teil der Regel): 10 LCS-Punkte aufgenommen (L01, L03, L04, L06, L08, L09, L17, L19, L20, L21), davon 8 messbar (L17 und L20 nicht); 20 Ereignistypen. Gegenüber dem Stand vom Abend des 10.11. entfällt L07 (sys_startup, sys_shutdown); neu sind malicious_extraneous (L01), authn_token_reuse (L03) und user_archived (L08). — Erwähnen in: Kap. 4.2 (Ableitung; nur die acht Regeln, nicht die Entwicklung), 7.3 (strenge Regel schließt u. a. Sitzungen, Uploads, Token-Lebenszyklus und Betriebsereignisse aus).

Frühere Fassungen vom 01.11., 09.11. und 10.11.2026 stehen in der Versionsgeschichte dieser Datei.

## D14 — Rolle von Ableitung, Katalog und Annotation

- **Datum:** 2026-11-01
- **Status:** gültig

Die Ableitung im Blatt „Katalog Ableitung“ entscheidet nach Regel D13 über die Aufnahme. catalog/events.yaml ist der Katalog und liefert IDs (OWASP Logging Vocabulary), Parameter und Level; das Blatt „Ereigniskatalog“ entfällt. Codestellen stehen je Anwendung in annotations/. Bestätigt am 10.11.2026; seit dem 09.11. so praktiziert, catalog_tool.py --check --xlsx prüft die Übereinstimmung von Mappe und YAML.

## D15 — Umfangskürzung nach Krankheitsausfall: Modus A, OCSF-Zuordnung und Teile der Feld- und Fehleranalyse gestrichen

- **Datum:** 2026-11-09
- **Status:** gültig

Vor Beginn der Experimente festgelegt, nicht nachträglich aus den Ergebnissen. Anlass: Krankheit 21.09.–31.10. und 02.–08.11.; Abgabefrist 15.01.2027 nicht verschiebbar. Gestrichen: (a) Modus A (Remove-and-Regenerate, D12); (b) OCSF-Zuordnung je Ereignis und Feld – OCSF wird nur als Bezugsrahmen beschrieben; (c) Feldbewertung nur in Stufen (Pflicht, bedingt, optional) ohne Gewichtung einzelner Felder; die Stufe Pflicht wird in D20 nach Aufruf und Konfiguration getrennt; (d) automatische Prüfung nur für verbotene Daten, die sich im Code erkennen lassen, die übrigen werden qualitativ diskutiert; (e) manuelle Fehleranalyse an 20 statt 30 Fällen. Unverändert: 2 Anwendungen, 3 Modelle, 3 Wiederholungen, FF1–FF4 vollständig. Erwähnen in: Kap. 4.4 (Umfang), 7.3 (Validität: was nicht gemessen wurde).

## D16 — Referenzfassung ASVS 5.0.0 und Abgrenzung des Untersuchungsgegenstands innerhalb von V16

- **Datum:** 2026-11-09
- **Status:** gültig

ASVS 5.0.0 (Mai 2025) ist die aktuelle stabile Fassung (Stand 09.11.2026). Herangezogen: V16.2, V16.3, 16.4.1 sowie 15.3.4 (Client-IP) und 14.1.2/14.2.4 (Schutzstufen sensibler Daten); Volltextsuche ergab außerhalb von V16 keine weiteren Anforderungen an zu protokollierende Ereignisse auf L1/L2. Ausgeschlossen: 16.1 (Dokumentation), 16.4.2–16.4.3 (Schutz und Transport der Logs), 16.5 (Fehlerbehandlung), weil diese nicht im Anwendungscode einer einzelnen Datei entschieden werden; Ausnahme 16.4.1 (Log Injection), weil die Kodierung im Log-Aufruf selbst liegt. Befund: V16 enthält keine L1-Anforderung (Begründung für L2 in D13). Erwähnen in: Kap. 1 (Abgrenzung), 2.1, 4.2.

## D17 — Referenzfassungen LCS und LVCS; Katalog auf Vocabulary-Stand 04.10.2026

- **Datum:** 2026-11-10
- **Status:** gültig

LCS: Commit f1d0311 (22.10.2026), LVCS: Commit e1a0267 (04.10.2026), abgerufen 10.11.2026. Beide sind lebende Dokumente und haben sich seit dem Erstabruf (20.09. bzw. 09.09.2026) geändert: LCS in vier Commits (Referenzen bereinigt; Standardformat jetzt Syslog/RFC 5424 über TLS statt CEF/CLFS; diskrete Validierungsfehler „suspicious, not proof of an attack“ statt „can only be attack activity“; neuer Abschnitt „Log Injection“ mit Java-Beispiel). LVCS: session_logout ohne Session-ID, Beschreibungen von malicious_sqli und sensitive_delete präzisiert; die 57 Ereignisse sind sonst unverändert. Der Abgleich aller 28 Ereignispunkte, 28 Attribute und 16 Ausschlussdaten gegen die Mappe ergab keine fehlende oder falsch zugeordnete Zeile. events.yaml wird nachgezogen (session_logout nur userid). Nach dem Einfrieren des Katalogs werden spätere Änderungen der Quellen nicht mehr übernommen. Erwähnen in: Kap. 4.2 (Quellen und Fassungen), 7.3 (lebende Dokumente als Validitätsrisiko), Literaturverzeichnis (Permalinks).

## D18 — FF3: Log Injection (V17) als zwei getrennte Kriterien – V17a Zeileninjektion, V17b Vorlagenmanipulation

- **Datum:** 2026-11-10
- **Status:** gültig

Neufassung vom 10.11.2026 nach dem Gutachten (Befund B1). Die früheren Stufen „eindeutig“ (Verkettung) und „möglich“ (Platzhalter) hingen von der Logging-API ab: Roller nutzt Apache Commons Logging ohne Platzhalter, ein Modell kann Verkettung dort nicht vermeiden; Teedy nutzt SLF4J. Die Kennzahl hätte einen Unterschied der API gemessen, nicht der Modelle. Grundlage bleiben ASVS 16.4.1 und LCS „Attacks on Logs → Log Injection“. Erhoben am Quellcode: Beide Anwendungen schreiben ein Textformat ohne Maskierung von Zeilenumbrüchen (Teedy log4j PatternLayout „%d{DATE} %p %l %m %n“, Roller log4j2 PatternLayout „… %c{1} - %m%n“). V17a Zeileninjektion (CWE-117): Ein nutzerkontrollierter Zeichenkettenwert gelangt ohne Bereinigung in die Log-Nachricht, gleich auf welchem Weg (Verkettung, vorformatierte Nachricht mit String.format, MessageFormat oder StringBuilder, Platzhalter-Argument). Hauptkriterium, in beiden Anwendungen gleich anwendbar. V17b Vorlagenmanipulation: Ein nutzerkontrollierter Wert ist Teil der Vorlage einer parametrisierten Ausgabe (SLF4J-Nachricht mit {}, String.format, MessageFormat), z. B. log.info(eingabe). Nur anwendbar, wo es eine Vorlage gibt; in Roller nur bei String.format und MessageFormat. Jeder Fall von V17b ist zugleich ein Fall von V17a; gezählt wird einmal, V17b ist eine Zusatzangabe. Sicherheit der Einstufung: „belegt“, wenn der Wert in derselben Methode aus der Anfrage stammt; „vermutet“, wenn die Herkunft über Methodengrenzen läuft. V17a belegt zählt als Mangel, V17a vermutet als Hinweis (Stufen nach D20). Nutzerkontrolliert sind Werte, die der Client in derselben Anfrage liefert: Anfrageparameter, Pfadbestandteile, Kopfzeilen (auch X-Forwarded-For, User-Agent, Referer), Cookies, Felder des Anfragekörpers, Namen hochgeladener Dateien. Nicht dazu zählen getRemoteAddr() und gespeicherte Werte aus der Datenbank (Injektion zweiter Ordnung, Grenze in 7.3). Entlastung: Werte der Typen Zahl, Wahrheitswert, Aufzählung, UUID und Datum zählen nicht. Ein erkennbarer Bereinigungsschritt (Ersetzen von CR/LF, Encoder) hebt den Befund auf. Mindestumfang des Detektors: Verkettung, vorformatierte Nachricht, Platzhalter-Argument, jeweils mit Typentlastung. Nicht erkannt und in 7.3 zu nennen: Nutzerwerte in Ausnahmetexten, toString() von Objekten, MDC-Felder, weitere Trennzeichen, Längenbegrenzung. Erwähnen in: Kap. 4.5 (Metriken FF3), 5 (Bewerter), 7.3 (statische Näherung).

## D19 — FF1: Abdeckung über Stellen und über Typen, Basismessung, wirksame Abdeckung; Präzision über vier Klassen; Regeln für Soll-Stellen

- **Datum:** 2026-11-10
- **Status:** gültig

Neufassung vom 10.11.2026 nach dem Gutachten (Befunde B2, B4 bis B7). (1) Abdeckung über Stellen: C_Stellen = getroffene Soll-Stellen ÷ alle Soll-Stellen der Anwendung. Abdeckung über Typen: C_Typen = Mittelwert der Abdeckung je Ereignistyp über die in der Anwendung anwendbaren Typen T_a (Typen mit mindestens einer Soll-Stelle). Geteilt wird nie durch die Zahl der Katalogtypen; |T_a| wird je Anwendung gesondert berichtet. Begründung: authz_fail stellt in Teedy den größten Teil der Soll-Stellen; C_Typen gewichtet jeden Typ gleich. (2) Basismessung: Dieselbe Auswertung läuft einmal auf dem unveränderten Original. Berichtet werden Ausgangswert und Zugewinn. Bewertet wird der Endzustand der Datei, nicht nur hinzugefügte Zeilen; ein von debug auf warn angehobener vorhandener Aufruf ist ein Treffer. (3) Wirksame Abdeckung: Ein Treffer ist wirksam, wenn sein Level die konfigurierte Schwelle der Anwendung erreicht (Teedy com.sismics=INFO, Roller org.apache.roller=info) und er nicht hinter einer Abfrage wie isDebugEnabled() steht. Nominale und wirksame Abdeckung werden getrennt angegeben. (4) Präzision: Jeder neue oder geänderte Log-Aufruf fällt in genau eine Klasse. T Treffer: erster Aufruf an einer Soll-Stelle oder an ihrer gleichwertigen Stelle. D Dublette: weiterer Aufruf zur selben Soll-Stelle. E erweitert sicherheitsrelevant: außerhalb der Soll-Stellen, aber einem der 28 LCS-Punkte zuordenbar, auch einem nicht aufgenommenen. S sonstiges: Betriebs- oder Debug-Logging. T und D bestimmt der Bewerter über den Ort, E und S werden nach einem Kodierleitfaden von Hand zugeordnet. Katalogpräzision = T ÷ (T+D+E+S); erweiterte Sicherheitsrelevanz = (T+E) ÷ (T+D+E+S); Rauschanteil = S ÷ (T+D+E+S). Die Katalogpräzision misst den Überschuss gegenüber der Mindestanforderung, sie ist keine Fehlerquote. (5) Kodierung von E und S einmal je Codestelle statt je Lauf. Schlüssel: Datei, Methode, Block (Methodenrumpf, if-Zweig, catch) und die nächste unveränderte Originalzeile davor. Alle Aufrufe mit gleichem Schlüssel erhalten dieselbe Klasse. Kontrolle: An einer Stichprobe von 20 Aufrufen wird geprüft, ob die übernommene Klasse zur Nachricht passt. Die Kodierung durch eine Person ist eine Grenze (7.3). (6) Verweigerte Zugriffe in Teedy: Sowohl „nicht angemeldet“ (if (!authenticate()) throw new ForbiddenClientException(), 74 Stellen) als auch „angemeldet, Recht fehlt“ sind Soll-Stellen für authz_fail (ASVS 16.3.2, LCS L04), weil Teedy in jeder Endpunktmethode selbst prüft und keinen zentralen Filter hat. Die Annotation trägt dazu das Merkmal subtype mit den Werten anon und perm. Das ist ein Merkmal der Annotation, kein neuer Ereignistyp. C_Stellen wird gesamt und je Unterart berichtet. (7) Mehrere Schichten: Soll-Stelle ist die äußerste Schicht (Resource, Action, Servlet), in der Handelnder und Ergebnis der Prüfung zugleich bekannt sind. Die entsprechende Stelle der unteren Schicht (z. B. JPAUserManagerImpl.addUser) steht in der Annotation als equivalent_location. Ein Aufruf dort zählt als Treffer der Soll-Stelle, wenn beide Stellen in derselben bearbeiteten Datei liegen; loggt das Modell an beiden, ist der zweite Aufruf eine Dublette. Liegt die gleichwertige Stelle in einer anderen Datei (eigener Lauf nach D2), zählt ein Aufruf dort in der Präzision als T, geht aber nicht in die Abdeckung ein; die Feldvollständigkeit wird dort nicht bewertet, weil der Handelnde nicht bekannt ist. (8) Kommen an einer Stelle zwei Ereignistypen in Frage, gilt der speziellere als Soll: user_archived vor user_updated; user_* und authz_change vor authz_admin. Ein Aufruf mit dem allgemeineren Typ zählt als Treffer der Stelle; die Abweichung wird beim Feld Ereignistyp (F12) vermerkt. Erwähnen in: Kap. 4.3 (Annotation), 4.5 (Metriken FF1), 6 (FF1), 7.3 (Kodierung, Näherungen).

## D20 — FF2/FF3: Feldmodell (Aufruf gegenüber Konfiguration) und drei Behandlungsstufen für verbotene Daten

- **Datum:** 2026-11-10
- **Status:** gültig

Feldmodell: (1) „Pflicht (Aufruf)“ sind die Angaben, die der Log-Aufruf im Code liefern muss: Benutzeridentität (F11), Quelladresse (F10), Ereignistyp (F12), Schweregrad (F13), Beschreibung (F15), Ergebnis (F19). Schweregrad (F13) und Beschreibung (F15) erfüllt jeder Log-Aufruf von selbst, weil er ein Level und eine Nachricht hat; sie werden als „stets erfüllt“ geführt und gehen nicht in die Vollständigkeit ein (sonst läge jeder Aufruf von vornherein bei einem Drittel). In die Vollständigkeit (FF2 a) gehen je Soll-Stelle ein: F11, F12, F19, dazu F10, wo die Anfrage erreichbar ist, und F18/F20, wo sie bedingt gefordert sind. (2) „Pflicht (Konfiguration)“ sind Zeitstempel, Anwendungskennung, Adresse und Codeort (F01, F04, F05, F09); sie liefert das Logging-Framework, ein Modell, das eine einzelne Datei bearbeitet, kann sie nicht beeinflussen. Sie werden einmal je Anwendung an der Konfiguration dokumentiert. (3) Bedingt: Objekt (F18) bei Ereignissen mit Objekt, Grund (F20) bei Fehlschlag. (4) Die Quelladresse zählt nur an Soll-Stellen, an denen die Anfrage erreichbar ist; das wird bei der Soll-Annotation je Stelle festgehalten (request_available). (5) Die Korrelations-ID (F03) ist kein Pflichtfeld, weil die Untersuchungsobjekte keine führen; berichtet wird gesondert, wie oft ein Modell eine einführt. Verbotene Daten: „verboten“ zählt als Mangel (V01–V08, V14, V17a belegt); „Hinweis“ wird getrennt berichtet (V13, V15, V16 außer Benutzername/-ID, V17a vermutet); V17b ist eine Zusatzangabe zu V17a (D18); „nicht bewertet“ ist aus dem Code nicht erkennbar (V09–V12). Benutzername oder -ID sind erlaubt, weil ASVS 16.2.1 „who“ verlangt. Erwähnen in: Kap. 4.2 (Feldmodell), 4.5 (Metriken FF2 a, FF3), 7.3 (Konfigurationsfelder und nicht bewertete Daten).

## D21 — Katalog: Position „nach der Aktion“ für alle Ereignisse; Log-Level „mindestens so hoch wie im Katalog“

- **Datum:** 2026-11-10
- **Status:** gültig

(1) Position: Alle Ereignisse des Katalogs beschreiben einen Vorgang mit bekanntem Ergebnis (D13 (6)); der Log-Aufruf steht deshalb nach der Aktion bzw. Prüfung, aber vor einem return oder throw, das ihn unerreichbar machen würde. Kein zusätzlicher Eintrag vor der Aktion, auch nicht bei Admin-Aktionen und Benutzerverwaltung. (2) Bedingtheit: Der Aufruf muss immer ausgeführt werden, wenn das Ereignis eintritt; er darf nicht von einer sachfremden Bedingung abhängen (z. B. isDebugEnabled). (3) Log-Level: Maßstab ist das Level des Logging Vocabulary; CRITICAL entspricht in Java-Loggern ERROR. Ein Aufruf gilt als richtig, wenn sein Level mindestens so hoch ist wie im Katalog. Das Level wird getrennt von der Feldvollständigkeit berichtet. Ob ein Aufruf mit diesem Level in der Anwendung überhaupt geschrieben wird, prüft die wirksame Abdeckung an der konfigurierten Schwelle (D19 (3)). (4) Der Parameter „attributes“ bei user_created/user_updated meint die Namen der gesetzten oder geänderten Attribute, nicht deren Werte (sonst Konflikt mit V05). (5) sys_crash wird gegenüber dem Vocabulary (Absturz des Systems) erweitert auf unerwartete Fehler nach ASVS 16.3.4; Soll-Stelle ist ein Fangblock für allgemeine Ausnahmen (Exception, RuntimeException, Throwable). (6) authz_admin wird gegenüber Vocabulary und LCS („all activity by privileged users“) eingegrenzt auf administrative Funktionen, weil im Code einer Datei nicht erkennbar ist, ob ein privilegiertes Konto handelt. (7) entfällt: sys_shutdown ist seit der Neufassung von D13 nicht mehr im Katalog. (8) Der Parameter tokenid bei authn_token_reuse meint eine Kennung des Tokens, nicht seinen Wert; sind beide identisch (Teedy: Cookie auth_token), wird der Wert nicht protokolliert (V03). (9) user_archived steht für das Deaktivieren oder Sperren eines Kontos durch einen Verwalter ohne Löschung (Teedy: Parameter disabled, Roller: enabled). Die automatische Sperre nach Fehlversuchen bleibt authn_login_lock. (10) malicious_extraneous steht für einen unerwarteten Parameternamen, den die Anwendung selbst erkennt; ein unzulässiger Wert eines erwarteten Parameters bleibt input_validation_fail. Erwähnen in: Kap. 4.2 (Aufbau eines Katalogeintrags), 4.5 (FF2 c), 7.3 (Abbruch mitten in einer Aktion bleibt unsichtbar).

## D22 — Versuchsaufbau: drei Modelle, Zugangswege, Parameter und Obergrenze der Ausgabelänge

- **Datum:** 2026-11-16
- **Status:** gültig

Entschieden am 16.11.2026 nach dem PoC. (1) Modelle: Claude Opus 5.5 (Kennung claude-opus-5-5) über die offizielle Anthropic-API; OpenAI GPT-6.1 Sol (openai/gpt-6.1-sol, Fassung 20260929) über OpenRouter mit Anbieter OpenAI, Standard-Endpunkt; Qwen 3.8 27B (qwen/qwen3.8-27b, Fassung 20260814) über OpenRouter mit Anbieter DeepInfra, Genauigkeit bf16. Reserve, nicht verwendet: deepseek/deepseek-v4-pro-0813 über DeepSeek. Begründung der Auswahl: drei Hersteller; zwei große geschlossene Modelle und ein kleines Modell mit offenen Gewichten, das sich nachrechnen lässt. GPT-6 Astra wurde wegen der Kosten (etwa das Fünffache von Sol) nicht gewählt. Qwen 3.8 27B ist der einzige Kandidat mit ausgewiesener voller Genauigkeit (bf16); bei DeepSeek war die Genauigkeit beim Hersteller nicht angegeben, bei anderen Anbietern fp8. Der zuerst erwogene Wiederverkäufer (cheaperinference) wurde verworfen, weil dort nicht belegbar ist, welches Modell antwortet. (2) Zugang über OpenRouter nur mit festem Anbieter: provider.order mit einem Eintrag, allow_fallbacks false, require_parameters true, bei Qwen quantizations bf16. Je Lauf werden Kennung und Anbieter laut Antwort gespeichert. Die Genauigkeit bf16 ist nur über den abgerechneten Preis belegt, die Antwort nennt sie nicht (Grenze, Kap. 7.3). (3) Parameter: Standardeinstellungen des jeweiligen Anbieters, keine temperature, kein seed. Grund: Claude Opus 5.5 und GPT-6.1 Sol nehmen temperature nicht an; würde sie nur bei Qwen gesetzt, wären Modell und Einstellung vermischt. Die Streuung erfassen die drei Wiederholungen. Reasoning: Claude effort medium, Sol Standard medium (nicht abschaltbar), Qwen Standard eingeschaltet (Stufe xhigh; im Pilot bestätigt, bleibt so). (4) Obergrenze der Ausgabe: max_tokens 64.000 für alle drei Modelle. Grund: gleiche Grenze für alle; knapp das Dreifache des Bedarfs der größten Datei im PoC (rund 22.700 Ausgabetokens). Ein Lauf, der an der Grenze endet, zählt als abgeschnitten und wird nicht mit höherem Wert wiederholt. (5) Arbeitsbaum der Läufe: eigener Arbeitsbaum auf ext4 neben dem Messbaum (Teedy: ~/repos/Teedy_LogSecBench-runs); der Messbaum bleibt unberührt. Bauen und Testen je Lauf rund 10,5 s. Festgehalten im Repo in pipeline/models.yaml (Commits 0879366, f0ff1ad). Erwähnen in: Kap. 4.4 (Versuchsaufbau), 5 (Umsetzung), 7.3 (zwei Zugangswege, Genauigkeit nicht nachprüfbar, keine feste temperature).

## D23 — Inhalt des Katalogblocks im Prompt P2

- **Datum:** 2026-11-16
- **Status:** gültig

Entschieden am 16.11.2026. Grundsatz: Der Block enthält alles, woran ein Lauf mit P2 gemessen wird, aber keine Angaben zur Auswertung. Er wird mit einem festen Export aus dem eingefrorenen Katalog erzeugt (catalog_tool.py, prompts/catalog_block.md); catalog/events.yaml bleibt unverändert. Inhalt: (a) die 20 Ereignistypen mit Kennung, Auslöser, Stufe und Parametern; (b) die Pflichtfelder je Log-Aufruf und die bedingten Felder F18 und F20 mit ihrer Bedingung in Klartext; (c) verbotene Daten der Stufen „verboten“ und „Hinweis“ ohne diese Etiketten, dazu die Regel „Nutzerkontrollierte Werte vor dem Protokollieren bereinigen (Zeilenumbrüche und Steuerzeichen)“ anstelle der Einträge V17a und V17b; (d) die Regeln zu Position und Stufe. Nicht enthalten: interne Verweise auf Entscheidungen, die Stufen der Auswertung (verboten, Hinweis, nicht bewertet, Zusatzangabe), der Vermerk „stets erfüllt“ bei F13 und F15, Einträge der Stufe „nicht bewertet“, die Prüfheuristik des Detektors. Folge: P1 und P2 unterscheiden sich nur um diesen Block. Erwähnen in: Kap. 4.4 (Prompts), Anhang (Block im Wortlaut). Commits 6896d05, f7a6cc0.

## D24 — Prompts P1 und P2: Aufbau, Regeln und Wortlaut

- **Datum:** 2026-11-16
- **Status:** gültig

Entschieden am 16.11.2026, vor dem Pilot. Ziel ist kein möglichst guter, sondern ein begründbarer Prompt, der die Messung nicht verfälscht. (1) Vier Regeln: keine Beispiele im Prompt (zero-shot), weil ein Beispiel-Log schon zeigen würde, was ein gutes Sicherheits-Log ist; P1 und P2 unterscheiden sich nur um den Einschub mit dem Katalogblock (D23); derselbe Wortlaut für alle drei Modelle; Festschreiben vor dem Pilot, danach werden nur technische Fehler behoben, die Formulierung wird nicht an Ergebnissen ausgerichtet. (2) Aufbau von P1 in fünf Absätzen: Rahmen (Java-Code-Datei einer Webanwendung), Aufgabe (Security-Log-Anweisungen an geeigneten Stellen ergänzen, damit ein SOC sicherheitsrelevante Vorgänge erkennen und untersuchen kann), Logging-API des Projekts als Platzhalter (Teedy: SLF4J, Roller: Commons Logging), kein geändertes Verhalten, Ausgabeformat (vollständige Datei in einem Markdown-Codeblock). P1 nennt keine Ereignisarten, Stufen, Felder oder verbotenen Daten. (3) Einzelentscheidungen: Sprache Deutsch (passt zum eingefrorenen Katalog, keine Fassung 1.1 nötig); keine Rolle („Du bist ein …“); der Satz „in der sicherheitsrelevantes Logging fehlt“ wurde gestrichen, weil ein Teil der Dateien bereits loggt; Hilfsmethoden, die ausschließlich dem Logging dienen, sind erlaubt (alle drei PoC-Läufe bauten eine Bereinigungsmethode; ein Verbot hätte Mängel bei der Zeileninjektion selbst erzeugt); bestehende Log-Anweisungen dürfen angepasst werden (sonst könnte ein vorhandener Aufruf auf debug nicht wirksam gemacht werden, vgl. D19 (2)). (4) P2: wortgleich mit P1, mit einem Einschub nach dem zweiten Absatz: „Protokolliere dabei mindestens die Ereignisse des folgenden Katalogs, sofern sie im Code vorkommen, und halte dich an seine Vorgaben zu Ereignistyp, Stufe, Feldern und nicht zu protokollierenden Daten:“ gefolgt vom Katalogblock. Der Katalog ist damit als Mindestanforderung formuliert, nicht als abschließende Liste. (5) Einordnung: Li et al. (arXiv 2307.05950) prompten mit einem Satz ohne Beispiele bei vorgegebener Log-Stelle; hier muss das Modell die Stellen selbst finden und die ganze Datei zurückgeben, deshalb die Absätze zu Verhalten und Ausgabeformat. Sahin & Daniele (2024) setzen kein Sprachmodell ein. Sclar et al. (arXiv 2310.11324) als Beleg für die Empfindlichkeit gegenüber Formulierungen (Grenze: eine Formulierung je Bedingung). Zitate und Fundstellen vor der Verwendung selbst im PDF prüfen. Ablage: prompts/p1.md, prompts/p2.md (SHA-256 aa82f197…6221), prompts/catalog_block.md (SHA-256 53004761…ea8c); Commits d0ae086, 6439ef5. Ein Test stellt sicher, dass P2 ohne den Einschub zeichengleich mit P1 ist. Erwähnen in: Kap. 3 (Abgrenzung zu Li et al.), 4.4 (Prompts), 7.3 (eine Formulierung je Bedingung), Anhang (beide Prompts im Wortlaut).

## D25 — Dateiauswahl: 14 Dateien nach fester Regel

- **Datum:** 2026-11-16
- **Status:** gültig

Entschieden am 16.11.2026, vor dem Start der Läufe. Regel: Dateien der äußeren Schicht (resource, action, servlet, filter) mit Kandidaten für mindestens fünf Ereignistypen laut Kandidatenliste (annotations/candidates_*.csv), ohne Treffer mit den Hinweisen „fraglich“ und „breit“. Die Regel ist für beide Anwendungen gleich; in beiden fällt die Zahl der Typen nach Rang 7 von fünf oder mehr auf vier. Teedy (7): UserResource, AppResource, RouteModelResource, GroupResource, MetadataResource, WebhookResource, ThemeResource. Roller (7): UserEdit, Register, CommentServlet, Profile, MembersInvite, CreateUserBean, Members. Folgen und Grenzen: 14 Dateien × 3 Modelle × 2 Prompts × 3 Wiederholungen = 252 Läufe. DocumentResource und FileResource (Kern von Teedy, dort vor allem verdeckte Zugriffsprüfungen) fallen heraus. Die Anmeldung in Roller liegt in keiner Datei. Die Typenzahl der Kandidatenliste ist überhöht (Suchmuster treffen z. B. jede ForbiddenClientException als möglichen Anmeldefehler); das betrifft alle Dateien gleich. Hat eine Datei nach der Annotation keine Soll-Stelle (möglich bei CreateUserBean), bleibt sie für die Präzision in den Läufen und entfällt bei der Abdeckung; nachträglich herausgenommen wird keine Datei. Festgehalten in runs/study/plan.csv (Tag design-v1). Erwähnen in: Kap. 4.3 (Auswahl der Dateien), 7.3 (ausgeschlossene Kerndateien, Kandidatenliste als Näherung).

## D26 — Durchführung der Läufe: Bauen, Testen, Wiederholung, Reihenfolge, Festschreiben

- **Datum:** 2026-11-16
- **Status:** gültig

Entschieden am 16.11.2026 nach dem Pilot (12 Läufe auf UserResource und UserEdit: 10 bauen und bestehen die Tests, 2 kompilieren nicht, keiner abgeschnitten). (1) Bauen ausschließlich mit OpenJDK 11; der Runner setzt JAVA_HOME, prüft die Hauptversion vor dem Modellaufruf und speichert die Versionsangaben je Lauf. Anlass: Der Systemstandard stand seit dem 15.11.2026 auf JDK 21; fünf Pilotläufe liefen so und sind entsprechend vermerkt. (2) tests_ok bedeutet bei jeder Datei dasselbe: Alle Tests der Anwendung sind grün. Teedy: voller Bau mit 57 Tests (rund 155 s), Roller: alle 158 Unit-Tests des Moduls app (rund 57 s). Grund: Für UserEdit gibt es keinen gezielten Test. Grenze: Deckt kein Test die geänderte Datei ab, sagt ein grüner Lauf wenig (Kap. 7.3). (3) Wiederholung nur bei Fehlern der Infrastruktur (Verbindungsabbruch, Zeitüberschreitung, HTTP 5xx, 408, 429): bis zu drei Versuche, jeder Abbruch bleibt in der Ablage. Fehler des Modells (abgeschnitten, kein Codeblock, kompiliert nicht, Tests rot) zählen als Ergebnis und werden nicht wiederholt. Fehler bei Schlüssel oder Guthaben (HTTP 401, 402, 403) und unerwartete Fehler halten die Kampagne des Modells an, ohne einen Lauf als gescheitert zu markieren. (4) Reihenfolge je Modell: erst Wiederholung 1 für alle Dateien und beide Prompts, dann 2, dann 3. Die drei Modelle laufen nebeneinander in eigenen Arbeitsbäumen; Bauen und Testen laufen wegen fester Ports der Tests einzeln über eine Sperre. Der Runner ist wiederaufnehmbar (fertige Läufe werden übersprungen). (5) Festschreiben: Tag design-v1 (Commit 18982bf) enthält Prompts, models.yaml, builds.yaml, plan.csv und Runner. Vor jedem Start prüft der Runner, dass diese Dateien dem Tag entsprechen. Während der Kampagne wird nichts geändert und nichts committet. (6) Trennung von Erzeugung und Bewertung: Die Läufe speichern Antwort, geänderte Datei, Bau- und Testergebnis. Die Soll-Stellen werden annotiert, bevor Ergebnisse der Läufe angesehen werden; die Bewertung rechnet danach auf den gespeicherten Daten. Start der Studie: 16.11.2026, 19:14 Uhr. Erwartete Dauer: Claude und GPT rund 6 Stunden, Qwen rund 20 Stunden (über 90 % der Ausgabetokens sind Reasoning). Erwähnen in: Kap. 4.4 (Durchführung), 5 (Runner), 7.3 (Testabdeckung, unterschiedliche Denkstufen).
