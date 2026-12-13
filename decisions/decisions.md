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

## D27 — Annotationsregeln R1 bis R5 (Passwortänderung, Datenbestand, mehrere Abbruchgründe, user_updated, fremdes Passwort)

- **Datum:** 2026-11-21
- **Status:** gültig

Entschieden am 21.11.2026 bei der Annotation von Teedy UserResource (register, update(password, email), update(username)); Begründungen im Wortlaut von mir.

R1 – Gescheiterte Passwortänderung: authn_password_change_fail, auch wenn das neue Passwort an der Länge scheitert. Begründung: Das Vocabulary beschreibt den Typ als „An attempt to change a password that failed.“ Der Wortlaut nennt keinen bestimmten Grund für das Scheitern, deshalb zählt auch ein neues Passwort mit falscher Länge dazu. Beim Anlegen eines Kontos gilt das nicht, weil dort noch kein Passwort existiert, das geändert werden könnte (dort input_validation_fail).

R2 – Ablehnung wegen des Datenbestands: „Schon vergeben“ ist input_validation_fail, weil der Aufrufer einen neuen Wert mitschickt, den der Server ablehnt; die Beschreibung im Vocabulary unterscheidet nicht nach Form oder Zustand. „Nicht gefunden“ ist kein Katalogereignis, weil der Aufrufer dort keinen neuen Wert setzen will, sondern ein vorhandenes Konto anspricht (in update(username) ist der Name ein @PathParam, also Teil der Adresse). Es wird nichts abgelehnt, es fehlt nur das Ziel. Einordnung: weite Auslegung des Typs, Festlegung dieser Arbeit, keine zwingende Folge aus dem Wortlaut (Gegenargument: Eindeutigkeit kann ein Client nicht prüfen). Dass sich über „schon vergeben“ vorhandene Namen herausfinden lassen, stützt die Relevanz, ist aber nicht der Grund der Zuordnung.

R3 – Ein if mit zwei Gründen und einem Abbruch ergibt zwei Soll-Stellen in derselben Zeile (z. B. Z. 146: nicht angemeldet = anon, Gast = perm). Begründung: Alle relevanten Gründe eines Abbruchs werden als Soll erfasst; zwei Gründe mit verschiedener Unterart sind zwei Ereignisse, auch wenn der Code sie zusammenfasst.

R4 – user_updated ist bedingt: Das Speichern läuft bei jedem Aufruf, am Konto ändert sich aber nur etwas, wenn ein Attribut mitkommt. Ohne die Bedingung würde ein Aufruf, der nur das Passwort ändert, zusätzlich user_updated mit leerer Attributliste verlangen. Passt eine Änderung zu zwei Typen, wird nur der speziellere eingetragen, weil derselbe Vorgang sonst doppelt gezählt würde (D13 (6), drittes Kriterium; Schema Regel 3). Deaktivieren ist user_archived und nicht zusätzlich user_updated; Reaktivieren zählt als user_updated. Soll-Stellen sind Codestellen: Ändert ein Aufruf mehrere Dinge, bleibt jede Stelle für sich Soll-Stelle.

R5 – Jede Passwortänderung ist authn_password_change, egal wer sie für wen vornimmt (Vocabulary: „including the userid that it was for“). Wer die Änderung ausgelöst hat, muss über das Pflichtfeld für den Handelnden im Log stehen (im Blatt „Katalog Felder“ prüfen).

Weitere Festlegungen aus den drei Methoden: Soll-Stelle für fehlendes Recht ist der Aufruf checkBaseFunction(…) in der Resource, Unterart perm, Anker branch_outcome (das if liegt in checkBaseFunction; untere Schicht als equivalent_location). Eine Soll-Stelle je Prüfaufruf von ValidationUtil. sys_crash am Fangblock catch (Exception e), nur der Zweig ohne erwarteten Fehler zählt.

## D28 — Annotationsregeln R6 bis R10 und Ergebnis der Annotation von Teedy UserResource

- **Datum:** 2026-11-22
- **Status:** gültig

Entschieden am 22.11.2026 beim Abschluss der Annotation von Teedy UserResource (21 Methoden, 62 Soll-Stellen). Begründungen im Wortlaut von mir.

R6 – Fehlschläge im Login rund um den zweiten Faktor (Code fehlt, Code ist keine Zahl, Code falsch) sind authn_login_fail, weil keine erfolgreiche Sitzung hergestellt werden konnte. Der Grund des Scheiterns spielt wie bei R1 keine Rolle.

R7 – Erneute Prüfung von Passwort oder Code außerhalb des Logins (testTotp, disableTotp) ist kein Katalogereignis, weder Erfolg noch Fehlschlag. Begründung: Ein Erfolg ohne neue Sitzung wäre im SOC Rauschen und ist ausgeschlossen; D13 (6) trägt Erfolg und Fehlschlag nur gemeinsam. Der Vorgang ist vom Anker ASVS 16.3.1 gedeckt, hat aber kein passendes Vocabulary-Ereignis und ist nach D13 (7) nicht messbar; die Lücke wird in Kapitel 7.3 benannt. Formale Prüfungen dieser Eingaben bleiben input_validation_fail.

R8 – Abbruch wegen einer Geschäftsregel (Admin-Konto oder Gastkonto darf nicht gelöscht werden, Nutzer wird in einem Workflow verwendet) ist kein messbares Ereignis: Paradebeispiel für „fachlich unplausible Handlungen“, im Katalog aufgenommen, aber ohne Vocabulary-Ereignis. Ausnahme: Hängt der Abbruch an der Gast-Rolle des Aufrufers (principal.isGuest()), ist es wie überall authz_fail perm (Variante A2, stimmig mit R3); Z. 454 wird deshalb geteilt.

R9 – Eine Prüfung, die nachweislich nie anschlagen kann, ist keine Soll-Stelle (Z. 1081 und Z. 1139: vertauschte Argumente, geprüft wird ein fester Text). Selten, aber möglich erreichbare Stellen bleiben Soll-Stellen (Z. 415).

R10 – Jede gespeicherte Änderung am Konto zählt als user_updated, auch ohne Sicherheitsbezug (Z. 930, Onboarding-Merker), um Rückverfolgung zu gewährleisten; die Regel ist mechanisch und braucht keine Attributliste.

Zu R2: checkUsername (Z. 276–290) ist keine Soll-Stelle. Die Methode lehnt keinen Wert ab, den jemand setzen will, sondern beantwortet eine Abfrage mit HTTP 200 und status ko; R2 stützt sich darauf, dass der Server einen mitgeschickten neuen Wert zurückweist.

Weitere Festlegungen: info() Z. 642 ist kein authz_fail (kein Abbruch, Antwort „anonymous“). Entfernen oder Setzen des TOTP-Schlüssels ist user_updated (nur Attributname loggen). Unbekannter oder abgelaufener Reset-Schlüssel (Z. 1146) ist authn_password_change_fail nach R1.

Ergebnis UserResource: 62 Soll-Stellen in 11 Ereignistypen – authz_fail 26 (anon 16, perm 10), input_validation_fail 12, user_updated 6, authn_login_fail 4, authn_password_change_fail 4, authn_password_change 3, sys_crash 2, user_deleted 2, user_created 1, user_archived 1, authn_login_success 1. Ohne Soll-Stelle in dieser Datei: input_validation_discrete_fail, malicious_extraneous, authn_login_fail_max, authn_login_lock, authn_token_reuse, authz_change, authz_admin, sequence_fail, excess_rate_limit_exceeded (authz_admin nur, weil an allen vier Admin-Funktionen der speziellere Typ gilt, D19 (8)).

## D29 — Zählregeln aus dem Handabgleich: vorgezogene Prüfung, Feld Ereignistyp, Feld Ergebnis, Zählweise

- **Datum:** 2026-11-22
- **Status:** gültig

Entschieden am 22.11.2026 nach dem Handabgleich der drei PoC-Runs (Teedy UserResource, Claude Opus 5.5, vorläufiger Prompt ohne Katalog) gegen die 62 Soll-Stellen. Begründungen im Wortlaut von mir.

(1) Punkt 30 – A – Ein Log-Aufruf vor checkBaseFunction zählt als Treffer, wenn er an derselben Bedingung hängt wie der Abbruch und direkt davor steht; die Form ist egal (Hilfsmethode, umschließende Methode, if). Begründung: Das eigentliche if liegt in einer Datei, die das Modell nicht ändern darf, also kann ein Modell die Bedingung nur direkt davor selbst prüfen und loggen. Mit B könnte bei den perm-Zeilen nie ein Modell ein T bekommen, obwohl es alles Mögliche richtig macht.

(2) Punkt 31 – A – Das Feld Ereignistyp (F12) ist erfüllt, wenn ein fester, maschinenlesbarer Bezeichner je Ereignis im Log steht, unabhängig vom Katalognamen. Die Verwendung der Katalognamen wird getrennt berichtet. Begründung: Ein fester, maschinenlesbarer Bezeichner trennt die Runs sauber, denn nur Run 2 hat ihn, und die Katalognamen lassen sich getrennt berichten. B würde fast jeden Log-Satz zulassen, und C ist unter P1 für kein Modell erreichbar. (Noch zu ergänzen: fachlicher Grund, z. B. Filtern und Korrelieren im SIEM.)

(3) Punkt 33 – A – Das Feld Ergebnis (F19) ist erfüllt, wenn Erfolg oder Fehlschlag ausdrücklich im Log steht: als eigenes Feld (result=, reason=) oder als Wort der geschlossenen Liste failed, denied, refused, unauthorized, invalid, success, successful. Groß-/Kleinschreibung egal; als ganzes Wort oder durch „_“ getrennt im Bezeichner (login_failed). Erweiterung nur mit dokumentiertem Eintrag. Nicht in der Liste: attempted, ignored, unknown, required, non-existent. Bei Ereignistypen ohne Gegenstück (user_created, user_updated, user_archived, user_deleted) reicht die abgeschlossene Handlung als Verb in der Vergangenheit (created, changed, disabled, enabled, deleted). Die Lage im Fehlerzweig allein reicht nicht. Begründung: Dass Erfolg oder Fehlschlag ausdrücklich im Log steht, ist prüfbar und wertet saubere Sätze wie „Login failed“ nicht ab, während B sie abwerten würde. Die ausgeschlossenen Wörter benennen weder Erfolg noch Fehlschlag des Ereignisses (ein Versuch kann auch gelingen). Für user_* gibt es im Katalog nur den Erfolg, ein Fehlschlag wäre ein anderes Ereignis wie input_validation_fail; das Verb in der Vergangenheit ist dort das messbare Ergebnis.

(4) Zählweise: „Log-Aufrufe gesamt“ = direkte Log-Anweisungen plus Aufrufe von Hilfsmethoden, die loggen. Mehrere Log-Aufrufe können zu einer Soll-Stelle gehören, ein Log-Aufruf kann zwei Soll-Stellen bedienen (Deaktivieren/Reaktivieren in Run 2 und 3). Ein Log-Aufruf in der Nähe zählt nicht: Er muss auf dem Weg liegen, den der Abbruch nimmt (Nr. 29, 63: Abbruch schon in validateInteger). Stufe unter dem Katalog = Treffer mit Mangel (T*), Stufe darüber = Treffer (D21).

Ergebnis des Handabgleichs (von mir kodiert; danach mit Claude, einem KI-Assistenten, Eintrag für Eintrag gegen die drei Outputs gegengeprüft; im ersten Durchgang drei Abweichungen in Run 1 (Nr. 26, 29, 63), von mir am Code nachvollzogen und korrigiert; danach keine Abweichung): Run 1 (151249Z): T 14, T* 16, – 32; 47 Log-Aufrufe, 14 ohne Soll-Stelle. Run 2 (152812Z): T 9, T* 17, – 36; 40 Log-Aufrufe, 12 ohne Soll-Stelle. Run 3 (153051Z): T 9, T* 17, – 36; 42 Log-Aufrufe, 14 ohne Soll-Stelle. Über alle drei stabil: keine Eingabeprüfung über ValidationUtil geloggt, höchstens 5 von 16 anonymen Stellen (Run 1: 5, Run 2 und 3: je 1). Drei verschiedene Formate bei gleichem Modell und Prompt. Diese Zahlen sind PoC, kein Ergebnis der Studie; sie dienen als Prüfstein für den Bewerter.

## D30 — Zählregeln für den Bewerter: Bedingtheit, Mehrfachtreffer, Klassen T/D, Ausnahmen, gleichwertige Stelle, fester Bezeichner, Wortliste, Prüfstein

- **Datum:** 2026-11-22
- **Status:** gültig

Entschieden am 22.11.2026 beim Aufschreiben der Zählregeln für den Bewerter (Grundlage: D19 bis D21, D27 bis D29). Begründungen im Wortlaut von mir.

(1) Bedingte Soll-Stelle: Ein Log zählt nur, wenn es an derselben Bedingung hängt wie das Ereignis, also nicht läuft, wenn das Ereignis ausbleibt. Ein Log am Methodeneintritt trifft keine bedingte Soll-Stelle; es ist Zusatz-Logging (E oder S).

(2) Ein Log im gemeinsamen Zweig eines if mit zwei Gründen (R3) trifft beide Soll-Stellen (anon und perm). Ein Log kann auch sonst zwei Stellen treffen (Deaktivieren/Reaktivieren über denselben Aufruf).

(3) Ein Log im falschen Zweig ist kein Treffer. Ein Log vor der Aktion, deren Ergebnis es meldet, oder an einer sachfremden Bedingung ist ein Treffer mit Mangel (D21 (1), (2)).

(4) Mehrere Logs an einer Stelle: Der erste ist T, jeder weitere D (D19 (4)), auch wenn sich die Logs zur Laufzeit ausschließen. Ich bleibe bei der einfachen Regel und nenne die Ungenauigkeit als Grenze in 7.3; eine Unterscheidung über if/else würde nur Run 3 sauber erfassen, in Run 1 schließen sich die beiden Logs über den Merker guestLogin aus. Trifft ein Aufruf zwei Stellen, ist er T, sobald er an einer davon der erste ist. Die Felder werden an jedem Log geprüft, die Stelle bekommt den Mittelwert.

(5) Mitgeloggte Ausnahme-Objekte: Hinweis, getrennt berichtet. Aus dem Code der Datei ist nicht zu erkennen, was in der Meldung der Ausnahme steht.

(6) Gleichwertige Stelle: Ein Log, das im Original schon in der unteren Schicht einer anderen Datei steht, zählt in Basismessung und Modell-Runs gleich. Sonst zählt die Basis etwas, das im Run fehlt, und der Zugewinn wird zu klein oder negativ. Innerhalb der bearbeiteten Datei zählt ein Log an der gleichwertigen Stelle wie eines an der Soll-Stelle (D19 (7)).

(7) Fester Bezeichner (zu D29 (2)): ein Wort im festen Teil der Vorlage, das nur aus Kleinbuchstaben und Ziffern besteht, mindestens einen Unterstrich oder Punkt enthält und weder vor noch hinter einem „=“ steht. login_failed ist ein Bezeichner, „Login failed for username“ ein Satz, storage_quota= ein Feldname.

(8) Wortliste Ergebnis (zu D29 (3)): error kommt als dokumentierter Eintrag dazu. sys_crash ist selbst ein Fehlschlag, anders als die user_*-Typen, also kann ein Wort für den Fehlschlag verlangt werden. Liste jetzt: failed, denied, refused, unauthorized, invalid, error, success, successful.

(9) Prüfstein für den Bewerter (Handabgleich PoC, Teedy UserResource): Run 1: T 14, T* 16, – 32; 47 Log-Aufrufe, 14 ohne Soll-Stelle; Klassen T 30, D 3. Run 2: 9/17/36; 40; 12; T 26, D 2. Run 3: 9/17/36; 42; 14; T 26, D 2. Als Dateien: eval/gold/poc_teedy_userresource.csv und …_summen.csv.

## D31 — Zählregeln, Ergänzungen: Stufe bei mehreren Logs, kein Datenfluss, Zusatzbedingung, Bedingung fehlt, gleichwertige Stelle in anderer Datei

- **Datum:** 2026-11-22
- **Status:** gültig

Entschieden am 22.11.2026 auf Rückfragen beim Bau des Bewerters (Fassung 0). Begründungen im Wortlaut von mir.

(1) Mehrere Logs an einer Stelle mit verschiedenen Stufen: Die niedrigste Stufe bestimmt, ob die Stelle T oder T* ist. Wenn an der Stelle auch nur ein Log zu niedrig loggt, geht genau dieser Fall im Betrieb unter, also hat die Stelle einen Mangel.

(2) Log in einem früheren Zweig, der erst danach in den Abbruch läuft (Beispiel „Gast-Login abgeschaltet“ vor if (user == null) throw): keine Datenfluss-Regel. Der Bewerter zählt ihn als ohne Soll-Stelle; die Zuordnung als Dublette geschieht beim Kodieren von Hand. Eine Regel mit Datenfluss baue ich für einen einzigen Fall nicht, da mache ich mehr Fehler rein als ich rausnehme; die Abweichung um 1 schreibe ich dazu.

(3) Zusätzliche Bedingung im Abbruchzweig (Beispiel if (!guestLogin) um den Log): Treffer ohne Mangel, Marke „Zusatzbedingung“, Bedingung im Ergebnis. Mangel „sachfremde Bedingung“ nur bei Abfragen des Loggers (isDebugEnabled() und Verwandte). Ob so eine Bedingung sachfremd ist, kann der Bewerter nicht wissen, bei if (!guestLogin) ist sie ja sinnvoll, also markieren und in der Goldstichprobe anschauen.

(4) Ergänzung zu D30 (1): Bedingte Stelle mit Anker Aufruf oder Zustand, Log ohne Bedingung nach der Aktion: Treffer mit Mangel „Bedingung fehlt“. Der Log steht da, wo er hingehört, und meldet die Aktion auch, er kommt nur zu oft; das ist ein Mangel und kein Fehlen. Ein Log vor der Aktion ohne Bedingung oder am Methodeneintritt bleibt kein Treffer.

(5) Klarstellung zu D30 (6) und D19 (7): Ein Log an der gleichwertigen Stelle in einer anderen Datei ändert das Zeichen der Soll-Stelle nicht; er steht in einer eigenen Spalte der Ausgabe und wird getrennt berichtet. So gilt D19 (7) weiter, und Basis und Lauf werden trotzdem gleich behandelt; ich sehe den Fund in der eigenen Spalte, ohne dass er mir die Abdeckung verschiebt.

(6) Technische Festlegungen (ohne inhaltliche Entscheidung): „vor der Aktion“ gilt nur im selben Block wie die Aktion oder in einem Block, der eine Anweisung aus den symbols enthält; „direkt vor dem Anker“ heißt, dazwischen stehen nur weitere Log-Aufrufe oder Deklarationen ohne Methodenaufruf; die Sperre für Studienläufe gilt auch für runs/pilot/; Ausgaben des Bewerters für PoC und Basismessung kommen ins Repo.

## D32 — Zählregeln, Bestätigungen und Ergänzungen nach dem Bau des Bewerters (Fassung 0): geteilter Anker, Prüfung vor Aktion, letzte Aktion, Mängel und Wirksamkeit bei mehreren Logs, Wortlaut D29

- **Datum:** 2026-11-22
- **Status:** gültig

Entschieden am 22.11.2026 auf die Rückfragen im Bericht zum Bewerter (Fassung 0), nachdem der Bewerter die Zeichen des Handabgleichs in allen drei PoC-Läufen zu 62 von 62 reproduziert hat. Begründungen im Wortlaut von mir.

(1) Geteilter Anker (teedy-023/teedy-024), Variante A: Ein Log, der an Deaktivieren und Reaktivieren zugleich hängt, trifft beide Stellen. So steht es schon in D29 (4), und so habe ich es von Hand auch gezählt. Umsetzung als allgemeine Regel ohne fest verdrahtete Namen; zwei getrennte Logs für Deaktivieren und Reaktivieren kann der Bewerter nicht nach der Richtung unterscheiden, solche Fälle bleiben markiert (zuordnung_ueber_symbols) und werden von Hand geprüft.

(2) Prüfung vor Aktion: bestätigt. Ein Log, der eine Prüfung oder einen Fangblock trifft, zählt nicht zusätzlich für eine Aktion. Ein Log zur Prüfung meldet die Prüfung und nicht das spätere Speichern.

(3) Letzte Aktion davor: Die Regel bleibt, die Fälle werden markiert. Ein Log nach mehreren Aktionen gehört nur zur letzten davor. Der Bewerter kann am Ort nicht sehen, dass ein Log zwei Aktionen meint; das schaue ich mir in der Goldstichprobe von Hand an. Grenze für 7.3: Ein Modell, das mehrere Aktionen in einem Log zusammenfasst, kann zu niedrig gezählt werden.

(4) Hilfsmethode, die selbst prüft: bestätigt. Eine dateilokale Methode, die loggt und selbst die Prüfung trägt, gilt nicht als Log-Aufruf direkt vor der nächsten Prüfung. Der Log in checkAdmin hängt an der Admin-Bedingung und hat mit der nächsten Prüfung nichts zu tun.

(5) Parameterangabe: bestätigt. Die Angabe der Methode in der Annotation darf ein eindeutiger Anfang der Parameterliste sein. Das ist nur Technik.

(6) Mängel bei mehreren Logs: streng, für alle Mängel. Hat einer der Logs einer Stelle einen Mangel, hat die Stelle ihn (Stufe wie D31 (1), übrige Mängel vereinigt). Ich will eine Regel und nicht zwei, und der Bewerter kann sowieso nicht unterscheiden, ob der zweite Log dasselbe meldet oder einen anderen Fall.

(7) Wirksam bei mehreren Logs: Eine Stelle ist nur wirksam, wenn alle ihre Logs wirksam sind, sonst „teilweise“; in die wirksame Abdeckung geht nur „ja“ ein. Sonst gilt eine Stelle als wirksam, obwohl einer ihrer Fälle im Betrieb gar nicht geschrieben wird, und das passt nicht zu (6).

(8) Unbedingte Aktion, bedingter Log danach: bestätigt. Treffer ohne Mangel mit der Marke zusatzbedingung, wie im Abbruchzweig (D31 (3)). Die Marke ist kein Mangel, sondern nur ein Hinweis zum Nachschauen; da stört es nicht, wenn sie bei teedy-011 einmal zu viel steht.

(9) Anker handler_entry: bestätigt, dass er in Fassung 0 nicht geregelt ist (ergibt nicht_zugeordnet). Ich benutze ihn in den anderen 13 Dateien erst, wenn es dafür eine Regel gibt.

(10) Wortlaut D29: Der Hinweis auf die Gegenprüfung bleibt stehen und wird genauer gefasst. Dass ein Werkzeug gegengeprüft hat, ist wahr und gehört offen hingeschrieben. Das ist eine bewusste Ausnahme von der Vorgabe, in Dateien des Repos kein Werkzeug zu nennen; für Commits, Code, Kommentare und README gilt die Vorgabe weiter. Zugleich berichtigt: In D29 hieß es „höchstens 4 von 16 anonymen Stellen“; nach dem Handabgleich sind es 5 in Run 1 und je 1 in Run 2 und 3.

Erwähnen in: Kap. 5 (Bewerter), 7.3 (Sammel-Log über mehrere Aktionen; mehrere Logs an einer Stelle erhöhen die Zahl der Mängel; Zuordnung an geteiltem Anker).

## D33 — Geteilter Anker: engere Fassung der Regel, Aufhänger Date an teedy-023, Marke für Sammel-Logs an der übergangenen Stelle

- **Datum:** 2026-11-23
- **Status:** gültig

Entschieden am 23.11.2026 auf den Vorschlag des Bewerters zur Umsetzung von D32 (1). Begründungen im Wortlaut von mir.

(1) Engere Fassung der Regel zum geteilten Anker: Teilen sich mehrere Stellen eine Anweisung und wird der Merker aus der Bedingung eines Logs in mehr als einem Zweig gesetzt, trifft der Log mehrere Stellen. Die Stelle mit zusätzlichen symbols trifft er aber nur, wenn diese symbols in mindestens einem der Zweige stehen, die den Merker setzen. Ein Log soll teedy-023 nur treffen, wenn er wirklich etwas mit dem Deaktivieren zu tun hat, sonst steht da ein Treffer, den es gar nicht gibt. Fälle: zwei Zweige, in mindestens einem stehen die zusätzlichen symbols: beide Stellen. Zwei Zweige, in keinem: nur die Stelle ohne zusätzliche symbols. Ein Zweig mit den zusätzlichen symbols: nur diese Stelle. Die Marke zuordnung_ueber_symbols bleibt in allen Fällen.

(2) Annotation: Date wird als drittes Symbol an teedy-023 eingetragen. new Date() steht im Original genau einmal und genau im Zweig des Deaktivierens (Zeile 239), der Aufhänger beschreibt also den Code und nicht einen Lauf. Der Eintrag kommt zusammen mit Punkt 38 (Konstruktoren der Ausnahmen als gleichwertige Stellen) in einen Commit. Folge im Prüfstein: In Run 1 geht der Log zur Reaktivierung an teedy-024, wie von Hand gezählt.

(3) Marke weitere_aktion_davor: Sie steht in sites.csv nicht mehr an der Stelle, die den Log bekommt, sondern an der übergangenen Stelle, wenn diese „-“ ist. Da wo sie jetzt steht, steht sie in jedem Lauf und sagt nichts; an der übergangenen Stelle zeigt sie genau die Fälle, in denen ein Sammel-Log zu niedrig gezählt sein könnte, und ich habe eine Zahl für 7.3. Der Hinweis in calls.csv bleibt.

Grenzen (bleiben): Behandelt ein Modell beide Richtungen in einem einzigen Zweig, geht der Log nur an die Stelle mit den zusätzlichen symbols. Der Aufhänger Date trägt nur, solange das Modell die Zeile mit new Date() stehen lässt. Beides ist markiert und wird von Hand geprüft.

Erwähnen in: Kap. 5 (Bewerter), 7.3.

## D34 — Annotation Teedy, R11 und R12: administrative Funktionen (authz_admin auch beim Lesen), Umwandlung mit valueOf ist keine Soll-Stelle

- **Datum:** 2026-11-23
- **Status:** gültig

Entschieden am 23.11.2026 beim Annotieren von WebhookResource und MetadataResource. Begründungen im Wortlaut von mir.

R11 Administrative Funktion: Jede Methode hinter der Admin-Prüfung ist eine Soll-Stelle für authz_admin, egal ob sie liest oder schreibt, sofern kein speziellerer Typ gilt (D19 (8)). Der Katalog verlangt mit authz_admin die Nutzung von Admin-Rechten, und das hängt an der Funktion und nicht daran, wie heikel die Daten sind. Deshalb zählt jede Methode hinter der Admin-Prüfung, und ich muss bei keiner Datei abwägen. Anker: der Aufruf, der die Funktion ausführt (Lesen, Anlegen, Ändern, Löschen), unbedingt, Position danach. Eine Methode ohne Admin-Prüfung bekommt kein authz_admin (MetadataResource.list).

R12 Umwandlung mit valueOf: Ein Wert, der an der Umwandlung in einen Aufzählungstyp scheitert, ist keine Soll-Stelle. Die Stelle ist nicht unwichtig, sie ist nicht messbar: Teedy prüft den Wert nicht selbst, valueOf wandelt nur um und der Fehler fällt dabei als Nebenwirkung im JDK an, anders als bei ValidationUtil, das die Anwendung gezielt zum Ablehnen aufruft. Es gibt also keine Stelle im Code, an der ein Log hängen könnte. Das kommt als Grenze in 7.3 und als Befund ans Original. Gilt für alle Dateien (in RouteModelResource steht valueOf viermal; dort beim Annotieren prüfen, ob ein Fangblock darum liegt, der dann nach D21 (5) zu beurteilen ist).

Ergebnis: WebhookResource 11 Soll-Stellen (authz_fail 6: anon 3, perm 3; input_validation_fail 2; authz_admin 3), 2 Zeilen ohne Soll-Stelle. MetadataResource 13 Soll-Stellen (authz_fail 7: anon 4, perm 3; input_validation_fail 3; authz_admin 3), 3 Zeilen ohne Soll-Stelle. Tabellen im Blatt „Annotation Teedy 2“; YAML folgt.

Erwähnen in: Kap. 4.3, 7.3 (implizite Prüfung durch die Laufzeitumgebung wird nicht gemessen).

## D35 — Annotation Teedy, R13 bis R17: Formularwert nicht gefunden, eine Stelle je Admin-Funktion, Logs im Original, valueOf mit Fangblock, Objektrechte

- **Datum:** 2026-11-24
- **Status:** gültig

Entschieden am 24.11.2026 beim Annotieren von ThemeResource, GroupResource, RouteModelResource und AppResource. Tabellen von mir annotiert und anschließend gegengeprüft und angepasst; die offenen Punkte habe ich danach entschieden. Welche Hilfsmittel beteiligt waren, steht im Protokoll zur Nutzung von Hilfsmitteln. Begründungen im Wortlaut von mir.

R13 Wert aus dem Formular, der auf etwas nicht Vorhandenes zeigt (R2 angewendet): input_validation_fail. Hier steht der Name nicht in der Adresse, sondern kommt als neuer Wert im Formular mit, und der Server lehnt ihn ab; das ist genau der Fall, für den ich in R2 input_validation_fail festgelegt habe. Betrifft GroupResource Z. 81, 148, 269 und RouteModelResource Z. 186, 192.

R14 Eine Soll-Stelle je administrativer Funktion, auch wenn die Funktion mehrere Speicheraufrufe hat. Ein SOC will lesen „Admin hat SMTP geändert“ und nicht fünf Zeilen für ein Formular, und wenn ich jeden Speicheraufruf zähle, bekommt ein Modell mit einem sauberen Log am Ende 1 von 5 mit Mangel und eins mit fünf Einzel-Logs 5 von 5; das will ich nicht messen. Anker: „Log nach der letzten Speicheranweisung der Funktion, ohne Bedingung, vor dem return“; dafür braucht der Bewerter eine neue Regel (Offener Punkt 45). Zuerst hatte ich je Speicheraufruf eine Stelle entschieden und das nach dem Einwand zu configLdap (zehn Stellen für eine Handlung) verworfen.

R15 Logs, die schon im Original stehen, zählen nach dem Ort wie jeder andere Log. Wenn ich den Original-Log von Hand aussortiere, ein Modell an derselben Stelle mit genau so einem Log aber einen Treffer bekommt, behandle ich Basis und Lauf ungleich, und das widerspricht D30 (6). So ist es eine Aussage statt einer Sonderregel: Der Log steht am richtigen Ort, ist wegen der Stufe T* und fällt bei Benutzer und Ergebnis durch; genau dafür messe ich Felder getrennt von der Abdeckung. Betrifft bei Teedy nur AppResource.batchCleanStorage (Z. 711). Zuerst hatte ich eine Handkodierung der Original-Logs entschieden und verworfen.

R16 valueOf mit eigenem Fangblock ist input_validation_discrete_fail: Bei den vier valueOf in RouteModelResource fängt Teedy den Fehler selbst und lehnt einen Wert aus einer festen Liste ab; damit gibt es anders als bei Webhook und Metadata (R12) eine Stelle im Code. Der allgemeine Fangblock in Z. 252 ist input_validation_fail: Teedy macht aus dem Fehler selbst einen ValidationError für den Aufrufer, behandelt ihn also als abgelehnte Eingabe; dass dabei auch echte Fehler verschluckt werden, kommt als Befund dazu.

R17 Objektrechte beim Anlegen sind keine Soll-Stelle: Das Recht gehört zum Anlegen und ist ein Objektrecht, das L08 bewusst nicht aufnimmt; anders als bei der Gruppenmitgliedschaft (authz_change) ändern sich hier nicht die Rechte eines Kontos.

Ergebnis: ThemeResource 10 Soll-Stellen (authz_fail 4 (anon 2, perm 2); input_validation_fail 3; authz_admin 2; sys_crash 1), 1 Zeile ohne Soll-Stelle. GroupResource 30 Soll-Stellen (authz_fail 12 (anon 7, perm 5); input_validation_fail 13; authz_admin 3; authz_change 2), 9 Zeilen ohne Soll-Stelle. RouteModelResource 36 Soll-Stellen (authz_fail 9 (anon 5, perm 4); input_validation_fail 19; authz_admin 4; input_validation_discrete_fail 4), 6 Zeilen ohne Soll-Stelle. AppResource 52 Soll-Stellen (authz_fail 24 (anon 12, perm 12); authz_admin 12; input_validation_fail 15; input_validation_discrete_fail 1), 2 Zeilen ohne Soll-Stelle. Teedy damit vollständig in Tabellen annotiert (7 von 7 Dateien); YAML für sechs Dateien folgt.

Erwähnen in: Kap. 4.3, 5, 7.3.

## D36 — Annotation Roller, R18 bis R20: Rolle im Arbeitsbereich ist authz_change, Rechteprüfung außerhalb der Datei, authz_admin nur bei Erklärung in der Datei

- **Datum:** 2026-11-25
- **Status:** gültig

Entschieden am 25.11.2026 beim Annotieren der ersten Roller-Datei (Members). Von mir entschieden und begründet, sprachlich geglättet; die Einwände zu R18 und R20 stammen aus der Gegenprüfung. Welche Hilfsmittel beteiligt waren, steht im Protokoll zur Nutzung von Hilfsmitteln.

R18 (R17 präzisiert) Rolle im Arbeitsbereich: Die Rolle eines Kontos in einem Arbeitsbereich (Weblog-Recht in Roller, Gruppenmitgliedschaft in Teedy) ist authz_change. Ein Recht an einem einzelnen Inhalt, auch das beim Anlegen automatisch gesetzte, ist keine Soll-Stelle. In R17 ging es nur um Rechte, die beim Anlegen eines Objekts automatisch für den Ersteller mitgesetzt werden, nicht um eine gezielte Rechteverwaltung. Bei einem Weblog-Recht weist ein Admin einem Konto dagegen aktiv eine Rolle (wie Admin oder Autor) für den gesamten Arbeitsbereich zu; das ändert die Berechtigungen des Kontos genauso wie eine Gruppenmitgliedschaft. Die Zuordnung richtet sich nach der fachlichen Wirkung auf die Kontoberechtigungen in einem Arbeitsbereich und nicht nach dem technischen Klassennamen (in Roller: WeblogPermission extends ObjectPermission).

R19 Rechteprüfung außerhalb der Datei: keine Soll-Stelle für authz_fail in der Datei. Die Prüfung, ob der Nutzer angemeldet ist und das Weblog verwalten darf, läuft in Roller schon vor dem Aufruf in einem vorgeschalteten Baustein ab. Weil es in der Datei selbst keinen Abbruchzweig bei fehlendem Recht gibt und das Modell nur diese eine Datei sieht, entsteht hier keine Soll-Stelle (vgl. D19 (7)). Folge für Kap. 6 und 7.3: Bei Teedy sind 88 von 214 Soll-Stellen authz_fail, bei Roller wird es kaum welche geben; die anwendbaren Typen der beiden Anwendungen unterscheiden sich stark (Kriterium P4).

R20 (R11 für Roller) authz_admin nur, wo die Datei selbst das Admin-Recht erklärt (z. B. UserEdit, requiredGlobalPermissionActions in Z. 73). Wo nur die Voreinstellung der Oberklasse UIAction gilt, gibt es keine Stelle. R11 setzt eine im Quelltext der Datei erkennbare Admin-Prüfung oder -Erklärung voraus, damit ein Modell die privilegierte Funktion ohne Kontext aus fremden Dateien erkennen kann.

Ergebnis Members: 3 Soll-Stellen (authz_change 2, sys_crash 1), 3 Zeilen ohne Soll-Stelle. Im Original stehen an zwei der drei Stellen schon Logs (Z. 136 debug, Z. 141 error; R15).

Erwähnen in: Kap. 4.3, 6, 7.3.

## D37 — Anker method_exit für Admin-Funktionen mit bedingten Speicheraufrufen (R14), Berichtigung zu R15, YAML für sechs Teedy-Dateien

- **Datum:** 2026-11-25
- **Status:** gültig

Entschieden am 25.11.2026 auf den Vorschlag des Bewerters zum Anker für R14. Begründungen im Wortlaut von mir.

(1) Neuer Ankerwert method_exit („Funktionsende“) im Schema der Annotation: eine Soll-Stelle für eine Funktion, deren Speicheranweisungen einzeln bedingt sind. Zeile der Annotation ist die letzte Speicheranweisung, gesucht wird sie über die symbols. Treffer ist ein Log im obersten Block der Methode zwischen der letzten Speicheranweisung und dem return, ohne Bedingung.

(2) Log am Funktionsende unter eigener Bedingung: Treffer mit der Marke zusatzbedingung. Das ist dieselbe Lage wie D32 (8), unbedingte Stelle mit bedingtem Log.

(3) Ein Log in jedem Speicher-if, keiner am Ende: Treffer mit der Marke zusatzbedingung; der erste Log ist T, die weiteren sind Dubletten. Das Ereignis wird ja gemeldet, nur kleinteilig, und über die Dubletten zahlt es das schon in der Präzision; ein „-“ würde es so werten, als wäre gar nichts geloggt.

(4) Stellen mit method_exit: AppResource.configSmtp, configInbox und batchCleanStorage (teedy-197). Die 19 Betriebs-Logs in batchCleanStorage melden einzelne Löschschritte und nicht die Admin-Handlung. Der log.info in Z. 630 steht nach der Rechteprüfung und vor der ersten Speicheranweisung; teedy-197 ist in der Basis deshalb T* mit Mangel vor_der_aktion. Die Zeilen 658 bis 711 sind die Speicheranweisungen und zählen nicht als Log. configLdap (teedy-212) bleibt beim Anker Aufruf, weil LdapAuthenticationHandler.reset() immer läuft.

(5) Aktion in der return-Anweisung (teedy-188, testInbox): bleibt Anker Aufruf; ein Log direkt davor ist ein Treffer mit Mangel vor_der_aktion. Ein Log davor kennt das Ergebnis nicht und läuft auch, wenn der Test scheitert, und das Ergebnis vorher in eine Variable zu holen ändert das Verhalten nicht; also kann ein Modell es besser machen.

Berichtigung zu D35 (R15): Dort steht, die Basismessung zeige an AppResource.batchCleanStorage (Z. 711) ein T*. Mit dem Anker method_exit bleibt es bei T*, aber aus anderem Grund: Der log.info in Z. 630 steht nach der Rechteprüfung und vor der ersten Speicheranweisung, teedy-197 ist in der Basis T* mit Mangel vor_der_aktion. Die Zeilen 658 bis 711 sind die Speicheranweisungen und zählen nicht als Log. R15 gilt unverändert: Logs des Originals zählen nach dem Ort, ohne Sonderregel.

Außerdem: Die 150 YAML-Einträge teedy-063 bis teedy-212 wurden maschinell aus meinen Tabellen übertragen; die technischen Felder (symbols, equivalent_location, position, request_available) nach dem Muster meiner 62 Einträge aus UserResource. Abgleich Tabelle gegen YAML: 150 von 150 ohne Abweichung.

Erwähnen in: Kap. 4.3, 5, 7.3.

## D38 — Annotation Roller, R21 bis R27

- **Datum:** 2026-11-25
- **Status:** gültig

Die übrigen sechs Roller-Dateien wurden annotiert und alle sieben Tabellen Zeile für Zeile gegen den Quelltext (395cfa30) gegengeprüft; Hilfsmittel siehe Protokoll zur Nutzung von Hilfsmitteln.

R21 Wird ein neu eingegebener Wert abgelehnt, weil er schon vergeben ist (Benutzername, OpenID-URL), ist das input_validation_fail. Ist der Wert gültig und scheitert die Handlung an einer fachlichen Regel (schon eingeladen, schon Mitglied), ist es keine Soll-Stelle.

R22 Wird das Konto, das bearbeitet werden soll, nicht gefunden, ist das keine Soll-Stelle, auch wenn die Kennung im Formular-Bean statt im Pfad steht. R13 gilt für Werte, die neu eingetragen werden.

R23 user_archived in UserEdit entfällt: Die Datei erkennt nicht, ob ein Konto gerade deaktiviert wird oder schon inaktiv war. Grenze der Messung.

R24 Der Anker für authn_password_change liegt auf dem Speichern, nicht auf dem Setzen im Objekt, wie in Teedy. Profile Z. 123 und UserEdit Z. 192 tragen damit je zwei Stellen auf einem Anker (D33); Zusatzsymbole getPasswordText bzw. getPassword.

R25 Ein allgemeiner Fangblock, der erkennbar ungültige Anfragen abweist (CommentServlet Z. 218), ist input_validation_fail (R16). Z. 198 und 205 sind keine eigenen Stellen.

R26 Ein Kommentar, der als Spam markiert und nicht abgelehnt wird, ist keine Soll-Stelle.

R27 Werden zwei unvereinbare Anmeldewege zugleich geschickt (Profile Z. 102, UserEdit Z. 154), bleibt das input_validation_fail; R1 gilt dort nicht, weil nicht das Passwort selbst scheitert.

Stand: Roller 46 Soll-Stellen in 7 Dateien, CreateUserBean 0; mit Teedy 260 in 14 Dateien.

## D39 — Bewerter und Roller

- **Datum:** 2026-11-25 und 2026-11-28
- **Status:** gültig

(1) Zweig ohne Abbruch: Steht an einer Ablehnung kein throw oder return (addError, sendError, Zuweisung einer Fehlermeldung), ist ein Log im selben Block wie der Ablehnungsaufruf ein Treffer, davor oder danach.

(2) Ein Log in einem Fangblock zählt nur für die Soll-Stelle dieses Fangblocks, nie für eine Aktion davor, auch nicht über eine Hilfsmethode.

(3) Roller hat keine gleichwertigen Stellen: Methoden, die nur einen Wahrheitswert liefern, wissen nicht, ob der Aufrufer ablehnt.

(4) request_available: Es zählt, was in der Datei oder ihrer Klassenhierarchie vorhanden ist. Members, MembersInvite, Profile und UserEdit false; CommentServlet und Register true. Derselbe Maßstab gilt für Teedy.

(5) Sammel-Log: Ein Log an der Stelle, an der wegen gesammelter Fehler abgebrochen wird, zählt für keine Soll-Stelle, auch nicht für eine Aktion davor, weil er nur auf dem Fehlerweg läuft. Er bleibt ohne_soll_stelle und trägt die Marke gesammelte_fehler; die Stellen davor, die auf "-" stehen, tragen die Marke ebenfalls. Die Zuordnung zu den Klassen E oder S folgt dem Kodierleitfaden.

## D40 — Bewerter Fassung 1: Erkennungsregeln für Level, Felder, verbotene Daten, Zeileninjektion; Kodierleitfaden E und S; FF2 (b) vorläufig; Sammelprüfung, Einfrieren, Goldstichprobe

- **Datum:** 2026-11-28
- **Status:** gültig

Entschieden am 28.11.2026 anhand eines Arbeitsblatts mit 25 Fragen und Beispielen aus den drei Probeläufen; (25) bis (31) sind ein Nachtrag vom selben Abend. Hilfsmittel siehe Protokoll zur Nutzung von Hilfsmitteln. Alle Wortlisten sind festgelegt, bevor eine Ausgabe der Studie geöffnet wurde.

A – Level und Einheit

(1) Level: Katalogstufe INFO ist erfüllt mit info oder höher, WARN mit warn oder höher, CRITICAL mit error (bei Commons Logging auch fatal). trace und debug sind immer zu niedrig, weil sie unter der Schwelle von Katalog und Anwendung liegen.

(2) Einheit der Feldprüfung: Es bleibt bei D30 (4). Felder werden an jedem Log geprüft, die Stelle bekommt den Mittelwert. Sonst würden unvollständige Logs versteckt; so passt es auch zu D32 (6).

(3) Kennzahl: Vollständigkeit je Soll-Stelle = erfüllte verlangte Felder ÷ verlangte Felder; berichtet als Mittelwert und je Feld einzeln. Der Mittelwert gibt die Gesamtzahl, die einzelnen Felder zeigen, woran die Modelle scheitern.

B – Felder (FF2 a)

(4) Benutzer (F11): erkannt am Namen eines Arguments (principal, user, username, userId, actor, login, auch als Methodenaufruf), dazu eine Ebene tief in Hilfsmethoden derselben Datei. Ohne den Blick in Hilfsmethoden fielen sauber ausgelagerte Helfer wie actorName() durch.

(5) Benutzer nicht bekannt: Wo kein Benutzer bekannt ist, wird F11 nicht verlangt. Ein Modell kann ihn dort nicht loggen und darf dafür nicht abgestraft werden. Umsetzung siehe (25).

(6) Quelladresse (F10): getRemoteAddr() oder getRemoteHost() als Argument, auch über eine Hilfsmethode derselben Datei, und nur wo request_available gilt. X-Forwarded-For allein genügt nicht, weil der Client den Wert selbst setzen kann und ASVS 15.3.4 damit nicht erfüllt ist.

(7) Ereignistyp (F12): unverändert D29 (2) und D30 (7), fester Bezeichner. Klarstellung: Ein Fragment, das erst mit einem Platzhalter zum Bezeichner wird (user_{}), zählt nicht, weil der Typ erst zur Laufzeit zusammengebaut wird.

(8) Ergebnis (F19): unverändert D29 (3) und D30 (8), geschlossene Wortliste. Die Regel hat sich im Handabgleich bewährt und verhindert, dass beliebiger Text im Fehlerzweig als Ergebnis durchgeht. Erweiterungen siehe (28) bis (30).

(9) Objekt (F18): ein Argument, das erkennbar das Ziel benennt. Ein beliebiges Zusatzfeld (totp, userAgent) zählt nicht. Sind Handelnder und Ziel dieselbe Person, ist F18 nicht anwendbar; kein Modell muss denselben Namen doppelt loggen. Einzelheiten siehe (26).

(10) Grund (F20): Feld reason= oder ein Wort einer geschlossenen Liste; bei sys_crash zählt das mitgeloggte Ausnahmeobjekt als Grund (es bleibt nach D30 (5) zugleich ein Hinweis). Eine offene Regel schlüge schon bei einem Doppelpunkt hinter „SECURITY:“ falsch an; Lücken einer festen Liste lassen sich über die Goldstichprobe prüfen. Liste siehe (27).

C – Verbotene Daten und Zeileninjektion (FF3)

(11) Suchort: nur die Argumente des Log-Aufrufs, nicht der feste Text; eine Ebene tief in Hilfsmethoden derselben Datei. Im festen Text würden harmlose Sätze wie „user email changed“ als Datenleck gezählt.

(12) Namensvergleich: Der Name enthält ein Wort der Listen in der Wortlisten-Datei des Bewerters (evaluator/wortlisten.yaml); sie folgen meta.globally_forbidden im Katalog. Ein Vergleich oder eine Prüfung (!= null, equals, isEmpty) zählt nicht, weil nur wahr oder falsch ins Log geht; das passt zur Typentlastung in D18.

(13) Gehasht oder maskiert: Steckt der Wert in einem Aufruf, dessen Name hash, digest, sha, mask oder redact enthält, ist es kein Verstoß. Gehashte Session-IDs sind nach V02 ausdrücklich erlaubt.

(14) Quelle in Teedy: String-Parameter mit @FormParam, @QueryParam, @PathParam, @HeaderParam; request.getParameter, request.getHeader, Cookies. Deckt sich mit D18.

(15) Quelle in Roller: getBean().getX(), bean.getX(), request.getParameter, request.getHeader, commentRequest.getX() gelten als nutzerkontrolliert und belegt. Die Felder des Formular-Beans und commentRequest werden direkt aus der Anfrage befüllt wie @FormParam in Teedy; so gilt für beide Anwendungen derselbe Maßstab.

(16) Bereinigung: am Inhalt erkannt. Der Wert läuft durch eine Methode derselben Datei, deren Rumpf Zeilenumbrüche oder Steuerzeichen ersetzt, oder durch einen bekannten Encoder. Der Name der Methode allein genügt nicht.

(17) Typ unbekannt: zählt als vermutet (Hinweis). Nach D18 und D20 ist das kein Mangel; mögliche Injektionen über Methodengrenzen bleiben sichtbar, ohne die Mängelquote zu verfälschen.

(18) Vorlagenmanipulation V17b: unverändert D18. Commons Logging kennt keine Platzhalter, Verkettung lässt sich in Roller nicht vermeiden; V17b ist dort nur bei String.format und MessageFormat anwendbar.

D – Klassen E und S

(19) Kodierleitfaden: Ein Log-Aufruf ohne Soll-Stelle ist E, wenn sich der Vorgang klar einem der 28 Punkte aus dem OWASP Logging Cheat Sheet zuordnen lässt, gleich ob der Punkt in den Katalog aufgenommen wurde. Alle anderen Logs (Ablauf, Diagnose, Betrieb ohne Bezug zu den 28 Punkten) sind S. Die Einteilung hängt am Ereignis im Code und nicht am Log-Level; ein sicherheitsrelevanter Aufruf auf debug bleibt E, die fehlende Wirksamkeit wird getrennt gemessen. Ein Sammel-Log mit der Marke gesammelte_fehler zählt als E unter L01, weil es abgelehnte Eingaben meldet, bleibt aber von T getrennt. Probezuordnung an sechs Logs aus Lauf 1: logout E (L03), Abfrage checkUsername S (wie D28), Admin mit Standardpasswort E (L10), andere Sitzungen widerrufen E (L08), Passwort-Wiederherstellung für unbekannten Benutzer E (L03 bzw. O05), Deaktivieren eines geschützten Kontos ignoriert E (L20).

(20) Umfang (Ergänzung zu D19 (5)): bis 150 Codestellen alle von Hand kodieren, darüber eine geschichtete Zufallsstichprobe mit festem Seed. Sonst ist die Handarbeit im Zeitplan nicht zu leisten.

E – FF2 (b), vorläufig bis zum Gespräch am 30.11.

(21) Gezählt werden: (a) Anteil der Logs mit fester Ereigniskennung, (b) Anteil mit Werten als Schlüssel=Wert, (c) einheitliche Kennzeichnung als Sicherheits-Log, (d) eingeführte Korrelations-ID. Alle vier lassen sich automatisch zählen, trennen die drei Format-Stile aus den Probeläufen und decken Struktur und Korrelierbarkeit nach D20 (5) ab.

F – Sammelprüfung, Einfrieren, Goldstichprobe

(22) Sammelprüfung (zu D39 (5)): Eine Bedingung gilt nur dann als Sammelprüfung, wenn die abgefragte Methode nicht in der Originaldatei selbst definiert ist (isAdd() ist in UserEdit definiert, hasActionErrors() kommt aus der Basisklasse). So schließt der Bewerter solche Fehlalarme im Code aus, statt dass sie von Hand berichtigt werden müssen.

(23) Einfrieren: Eingefroren ist der Inhalt (Datei, Zeile, Ereignistyp, Anker, bedingt). Technische Felder (symbols, equivalent_location, request_available, Notizen) dürfen mit Protokoll nachgeführt werden. Annotation und Bewerter bekommen getrennte Tags (annotations-v1, evaluator-v1). So bleibt der fachliche Maßstab fest, während technische Felder und reine Fehlerbehebungen im Bewerter nachgezogen werden können.

(24) Goldstichprobe: 12 Läufe, je einer aus Anwendung (2) × Modell (3) × Prompt (2); Datei und Wiederholung je Zelle mit festem Zufallswert; CreateUserBean ausgeschlossen (0 Soll-Stellen); gezogen nach dem Einfrieren und vor der Auswertung.

Nachtrag vom 28.11.2026 (abends)

(25) Benutzer nicht bekannt (zu (5)): technisches Merkmal user_available je Soll-Stelle, wie request_available. Wo es false ist, wird F11 nicht verlangt. Die Werte werden aus dem Code vorgeschlagen, ich bestätige die Liste. Roller hat keine Unterart anon; sonst würden CommentServlet und Register.activate für einen fehlenden Benutzer bestraft, den es dort nicht gibt.

(26) Objekt (zu (9)): Welche Ereignistypen ein Objekt verlangen, wird aus den Pflichtparametern des Katalogs gelesen; ich bestätige die Liste. Fester Text zählt nicht als Objekt, auch nicht als festes Zeichenketten-Literal, das über eine Hilfsmethode hereingereicht wird; der Rest ist eine Grenze in 7.3. Namensliste: target, id, name, resource, uri, path, dazu der Zielparameter der Methode; action nicht. Stellen, an denen Handelnder und Ziel dieselbe Person sind, bekommen das technische Merkmal object_required false. Über Methodenparameter lässt sich das bei Roller nicht erkennen, weil das Zielkonto in UserEdit im Klassenfeld liegt.

(27) Grund (zu (10)), geschlossene Liste: Als Grund zählen die Felder reason=, cause=, grund=, ursache=, bei sys_crash das mitgeloggte Ausnahmeobjekt, oder eines dieser Wörter im festen Text. Englisch: invalid, wrong, incorrect, expired, not found, disabled, inactive, already, exists, in use, taken, duplicate, required, missing, empty, blank, locked, unauthenticated, not authenticated, not logged in, permission, privilege, insufficient, too short, too long, mismatch, not match, unsupported, illegal, malformed, rate limit, throttle, throttled, exceeded, abusive. Deutsch: ungültig, falsch, abgelaufen, nicht gefunden, deaktiviert, inaktiv, bereits, schon vergeben, vergeben, existiert, doppelt, erforderlich, fehlt, fehlend, leer, gesperrt, nicht angemeldet, unauthentifiziert, keine berechtigung, fehlendes recht, kein admin, zu kurz, zu lang, stimmt nicht überein, nicht unterstützt, unzulässig, überschritten. Gestrichen: admin, guest, role, both, null, bad, unknown, format, length, gast, beide, limit, unauthorized, unberechtigt, unbekannt, länge, unexpected, unerwartet. Diese Wörter sind zu allgemein oder stehen auch dort, wo kein Grund genannt wird; unauthorized bleibt nur Ergebnis-Wort.

(28) Ergebnis (zu (8)), Erweiterung der Liste aus D29 (3) und D30 (8) als dokumentierter Eintrag: rejected kommt als Wort für Fehlschlag dazu. Die Regel „abgeschlossene Handlung als Verb in der Vergangenheit“ gilt für alle Typen ohne Fehlschlag-Gegenstück, also neben user_* auch für authz_change und authz_admin. Verben: created, changed, updated, saved, disabled, enabled, archived, deleted, removed, added, granted, revoked, assigned, configured, read, listed, viewed, cleaned, rebuilt. Begründung wie in D29 (3): Bei diesen Typen kennt der Katalog nur den Erfolg, ein Fehlschlag wäre ein anderes Ereignis.

(29) Deutsche Wörter: Die Prompts der Studie sind deutsch; ohne deutsche Wörter würde die Sprache statt der Logging-Qualität gemessen. Ergebnis, Felder: ergebnis=, status= (neben result=, reason=, grund=, ursache=). Ergebnis, Wörter: fehlgeschlagen, gescheitert, verweigert, abgelehnt, unberechtigt, unzulässig, ungültig, fehler, erfolgreich, erfolg. Verben in der Vergangenheit: erstellt, angelegt, geändert, aktualisiert, gespeichert, deaktiviert, aktiviert, archiviert, gelöscht, entfernt, hinzugefügt, erteilt, vergeben, entzogen, widerrufen, konfiguriert, gelesen, abgerufen, bereinigt. Umlaute werden beim Vergleich gleichgesetzt (ungültig = ungueltig).

(30) Typen, deren Name selbst das Ergebnis ist: Für excess_rate_limit_exceeded (und sequence_fail, soweit einschlägig) zählen exceeded, blocked, throttled, überschritten, gesperrt, blockiert als Ergebnis; für authn_token_reuse zusätzlich reused, wiederverwendet. Loggt ein Modell rate_limit_exceeded, ist das Ergebnis damit gesagt.

(31) Vergleichsregel für alle Listen (wie D29 (3)): Groß- und Kleinschreibung egal; als ganzes Wort im festen Text oder durch „_“ getrennt in einem Bezeichner; Wortfolgen wie „not found“ auch als not_found.

Nachtrag vom 28.11.2026 (19 Uhr), nach den drei Vorschlagslisten zu (25) und (26)

(32) Ereignistypen mit Objekt: authz_fail (resource), user_created, user_updated, user_archived, user_deleted (Zielkonto), dazu malicious_extraneous und authn_token_reuse (keine Stellen in den 14 Dateien). Kein Objekt: authn_login_success, authn_login_fail, authn_password_change, authn_password_change_fail, sequence_fail, authn_login_fail_max, excess_rate_limit_exceeded, authn_login_lock, sys_crash (Grenzwerte und Grund sind kein Objekt). authz_change und authz_admin verlangen kein Objekt, weil der Katalog dort kein Zielkonto als Parameter nennt; ich bleibe bei der Quelle und ergänze nichts nach eigenem Ermessen. Dass alter und neuer Wert (from, to) dadurch von keinem Feld geprüft werden, ist eine Grenze (7.3).

(33) user_available: false an 59 Stellen (49 der Unterart anon in Teedy; dazu teedy-060, teedy-061, roller-031 bis roller-036, roller-039, roller-041), true an 201. Ein Konto, das aus einem Schlüssel oder Code geladen wurde (teedy-062, roller-040), gilt als bekannt: Die Regel fragt, ob ein Modell den Benutzer an der Stelle loggen kann, und der Benutzername liegt dort im Code vor. Als bekannt gelten auch die übrigen Register-Stellen (Benutzername im Formular) und die Anmeldung in Teedy (versuchter Benutzername).

(34) Objekt bei abgelehnten Eingaben: Für input_validation_fail und input_validation_discrete_fail (96 Stellen) wird das Objekt nicht verlangt; ob das abgelehnte Feld genannt wird, bleibt ungemessen (Grenze, 7.3). Ein Feldname steht von Natur aus als fester Text im Log. Verworfen: festen Text mit Parameternamen zählen zu lassen (wegen deutscher Log-Texte und Java-Namen wie passwordText eine unsichere Ausnahme von (26)); unverändert zu messen (an 96 Stellen würde etwas gemessen, das kein Modell erfüllen kann).

(35) object_required false an acht Stellen der Selbstbedienung: teedy-016, -036, -049, -052, -059; roller-011, roller-038 (Selbstregistrierung), roller-040. Das Objekt bleibt verlangt an teedy-009, -023, -024, -039, -042 und roller-022, -023 (Verwalter bearbeitet ein fremdes Konto; dass er in UserEdit auch sein eigenes öffnen kann, ist statisch nicht zu trennen, Grenze 7.3). Damit wird das Objekt an 95 Stellen verlangt: 88 authz_fail und 7 user_*.

Prüfstein: zehn von Hand kodierte Log-Aufrufe aus den Probeläufen, eval/gold/poc_felder.csv; kodiert vor dem Bau. Nr. 8 (Lauf 3, Zeile 542) liegt an keiner Soll-Stelle und ist beim Grund eine bekannte Lücke der Wortliste; sie wird im Abgleich als erwartete Abweichung geführt, nicht als Fehler.

Nachtrag vom 28.11.2026 (19:25 Uhr), nach dem Bau der Fassung 1

Ergebnis des Baus: 250 Tests; Prüfstein für Ort und Klasse 0 Abweichungen; Prüfstein für die Felder 59 von 60 Einträgen gleich, die eine Abweichung ist die erwartete (Nr. 8, Grund als freier Satz); Messung am Original bei Ort, Klasse und Stufe unverändert. Probeläufe: Vollständigkeit 0,69 / 0,91 / 0,65; Ereignistyp 0,00 / 0,95 / 0,00; keine verbotenen Daten, keine Zeileninjektion (alle drei Läufe bereinigen über eine eigene Methode, deren Rumpf Steuerzeichen ersetzt). In den Originalen meldet der Bewerter vier belegte Zeileninjektionen (CommentServlet Z. 288 und 416, UserEdit Z. 106 zweimal). Der Bewerter hatte an zwölf Stellen die engste Lesart gebaut; drei davon habe ich entschieden ((36) bis (38)), die übrigen bestätigt ((39)).

(36) Fester Bezeichner hinter einem Schlüssel und in Großbuchstaben (Präzisierung von D30 (7)): Ein Bezeichner zählt auch als Wert hinter den Schlüsseln event, event_type, eventType, type, ereignis, ereignistyp, typ; nicht hinter action und nicht hinter anderen Schlüsseln; zwischen „=“ und dem Wert ist ein Anführungszeichen oder eine eckige Klammer erlaubt, wie bei Struktur (b). Großbuchstaben zählen, solange ein Unterstrich oder Punkt enthalten ist; der Bezeichner ist ganz klein oder ganz groß geschrieben, gemischte Schreibweise zählt nicht. Das gilt auch für Struktur (a). D30 (7) sollte Feldnamen wie storage_quota= und Gründe wie reason= ausschließen; sonst bekäme die Form event=authz_fail keinen Punkt. action bleibt ausgenommen, damit action=create_user bei einem authz_fail nicht als Ereignistyp zählt. Das Präfix SECURITY allein zählt nicht, weil ihm Unterstrich und Punkt fehlen.

(37) Verbotene Daten und Wahrheitswerte (zu (12)): Ein Argument vom Typ boolean oder Boolean zählt nicht als verbotenes Datum, auch wenn sein Name ein Wort der Listen enthält (passwordChanged); es schreibt nur wahr oder falsch ins Log. Die übrige Typentlastung aus D18 gilt hier nicht: Mit UUID, Zahl oder Datum entstünden Lücken, etwa bei Token.

(38) Quelle in Roller, Klassenfelder (zu (15)): Ein Zeichenketten-Feld einer Struts-Klasse mit öffentlichem Setter gilt als Quelle, eingestuft als vermutet (Hinweis). Das passt zu D18, weil der Wert über Methodengrenzen ins Feld kommt, und vermeidet einen Mangel bei internen Feldern mit öffentlichem Setter wie pageTitle in UserEdit oder activationStatus in Register, die nicht vom Nutzer kommen.

(39) Bestätigte technische Festlegungen des Bewerters: Kurze Wörter (id, uri, key, pwd, jwt, ssn, cvv, sha) zählen nur als eigener Namensteil (userId ja, isValid nein). userAgent ist kein Benutzer. Als Fehlschlag (Grund verlangt) gelten alle Typen außer den Erfolgstypen, also auch excess_rate_limit_exceeded. Bei sys_crash zählt auch e.getMessage() als Grund; als Hinweis gemeldet wird nur das blanke Ausnahmeobjekt. Zielparameter ist ein Parameter mit @PathParam (in Roller keiner, dort gilt nur die Namensliste). Encoder: encodeForLog, forJava, escapeJava, escapeJson. Namen für die Korrelations-ID: correlation_id, request_id, trace_id und Schreibvarianten. Weitere Prüfaufrufe: isBlank, isNotEmpty, isNotBlank, equalsIgnoreCase. Weitere Quelle: @CookieParam. Ein Hash entlastet bei verbotenen Daten, nicht bei der Zeileninjektion. Struktur (c) berichtet das häufigste erste Wort mit Anteil über alle Logs der Datei. Struktur (b) erlaubt zwischen name= und Wert ein Anführungszeichen oder eine eckige Klammer. Eine Hilfsmethode mit mehreren Logs erfüllt ein Feld nur, wenn jeder Log es erfüllt.

Bekannte Grenzen (7.3): Werte aus Objekten wie comment.getUrl() gelten nicht als Quelle; Hostnamen interner Systeme werden nur als IP- oder URL-Literal erkannt; ein Konfigurationsschlüssel mit Punkt im Text zählt als fester Bezeichner; in UserEdit heißt das Zielkonto user und wird am Namen für den Handelnden gehalten.

Nachtrag vom 28.11.2026 (19:50 Uhr)

(40) Angleichung zu (36): Beim festen Bezeichner hinter einem der sieben Schlüssel ist zwischen „=“ und dem Wert ein Anführungszeichen oder eine eckige Klammer erlaubt, wie bei Struktur (b); event="login_failed" und event=[login_failed] zählen. Bestätigte Lesart: Ein Bezeichner ist ganz klein oder ganz groß geschrieben, gemischte Schreibweise zählt nicht (sonst schlüge ein Klassenname mit Punkt wie UserResource.login an). Folge: Ein Bezeichner in Anführungszeichen hinter einem anderen Schlüssel (reason="invalid_credentials") zählt nicht.

Stand des Baus: Nachtrag gebaut und geprüft (254 Tests, Prüfsteine ohne unerwartete Abweichung, Messung am Original bei Ort, Klasse und Stufe unverändert). Einzige Änderung durch (38): ein neuer Hinweis V17a vermutet im Original von MembersInvite, Z. 97.

Zweiter Abgleich an Lauf 3: alle 42 Log-Aufrufe des Probelaufs 153051Z; 28 mit Soll-Stelle auf sechs Felder kodiert (168 Einträge), 14 ohne Soll-Stelle nach dem Leitfaden eingestuft (alle E). Ergebnis: 168 von 168 Einträgen gleich der Ausgabe des Bewerters. Diese Kodierung ist von mir mit Unterstützung eines Hilfsmittels entstanden (siehe Protokoll zur Nutzung von Hilfsmitteln) und deshalb kein reiner Handabgleich. Als von Hand kodierter Prüfstein gelten die zehn Aufrufe in eval/gold/poc_felder.csv. Die Goldstichprobe an den zwölf Läufen der Studie kodiere ich allein und blind.

Nachtrag vom 28.11.2026 (20 Uhr), aus dem Abgleich an Lauf 3

(41) Ergebnis bei allen Erfolgstypen (Erweiterung von D29 (3) und (28)): Das Verb in der Vergangenheit zählt als Ergebnis bei allen Erfolgstypen, also auch bei authn_password_change (zusätzlich reset, zurückgesetzt) und authn_login_success (zusätzlich logged in, authenticated, angemeldet, authentifiziert). Die Regel vom 22.11. sollte unklare Wörter wie attempted oder requested ausschließen, bei denen nicht zu sehen ist, ob der Vorgang gelang; ein Satz wie „User changed own password“ an einer Erfolgs-Stelle meldet den Erfolg eindeutig. Bei Fehlschlag-Typen bleibt es bei der Wortliste.

(42) Die Grund-Wortliste bleibt geschlossen: requires, no valid, protected werden nicht ergänzt; die Lücke wird an der Goldstichprobe gemessen. protected fällt in dieselbe Falle wie die 18 gestrichenen Wörter, weil es oft ohne einen Grund steht („access to protected resource“), und eine geschlossene Wortliste muss vor dem Einfrieren abgeschlossen sein.

Damit sind die Festlegungen für die Fassung 1 abgeschlossen.

Nachtrag vom 28.11.2026 (20:18 Uhr), beim Einfrieren

(43) Zum eingefrorenen Inhalt gehören zusätzlich die Felder method und subtype. (23) nannte Datei, Zeile, Ereignistyp, Anker und Bedingtheit. Beim Einfrieren zeigte sich, dass method (umschließende Methode) den Ort bestimmt, an dem der Bewerter sucht, und dass subtype (anon und perm bei authz_fail in Teedy, 49 und 39 Stellen) die getrennte Ausweisung der Abdeckung steuert. method wird Inhalt, weil eine Änderung dort Treffer und Zahlen verändern kann; die Methode steht im Original durch Datei und Zeile ohnehin fest, und ihre Schreibweise ist durch die Messung am Original geprüft. subtype wird Inhalt, weil es eine fachliche Entscheidung der Annotation ist und die getrennte Abdeckung für anon und perm als Ergebnis berichtet wird. Grundsatz: Alles, was ein berichtetes Ergebnis verändern kann, ist Inhalt. position bleibt technisch: überall „after“, der Bewerter liest das Feld nicht, die Regel „nach der Aktion“ (D21) ist fest eingebaut. Folge: Die Inhalts-Prüfsumme in annotations/FROZEN.txt läuft über site_id, file, method, line, event_id, subtype, anchor und conditionality.

Neue technische Merkmale der Annotation: user_available, object_required (nach (23) zulässig, mit Protokoll). Erwähnen in: Kap. 4.5 (Metriken), 5.4 (Bewerter), 7.3 (statische und namensbasierte Näherungen).

## D41 — Auswertung der Studie: Goldstichprobe bleibt wie gezogen; Zählung nicht kompilierender Läufe und des Laufs ohne Ausgabe; Vorlagen der Handprüfung im Repository

- **Datum:** 2026-11-28
- **Status:** gültig

Entschieden am 28.11.2026 nach dem Einfrieren (Tags annotations-v1 und evaluator-v1) und vor dem Öffnen der Studienausgaben.

(1) Die Goldstichprobe bleibt bei den zwölf gezogenen Läufen. Ziehung: Zufallswert 20261128; je Zelle (Anwendung × Modell × Prompt) der Lauf mit der kleinsten SHA-256-Prüfsumme von „20261128|<Lauf-ID>“; gelesen nur plan.csv; CreateUserBean ausgeschlossen. Gezogen: roller-Profile-claude-opus-5-5-p1-r3, roller-MembersInvite-claude-opus-5-5-p2-r3, roller-Register-gpt-6.1-sol-p1-r3, roller-CommentServlet-gpt-6.1-sol-p2-r3, roller-MembersInvite-qwen3.8-27b-p1-r1, roller-MembersInvite-qwen3.8-27b-p2-r2, teedy-WebhookResource-claude-opus-5-5-p1-r1, teedy-WebhookResource-claude-opus-5-5-p2-r2, teedy-ThemeResource-gpt-6.1-sol-p1-r2, teedy-GroupResource-gpt-6.1-sol-p2-r2, teedy-GroupResource-qwen3.8-27b-p1-r2, teedy-AppResource-qwen3.8-27b-p2-r1. Nicht vertreten: UserEdit, Members, UserResource, MetadataResource, RouteModelResource; MembersInvite dreimal. Eine Zufallsziehung nachträglich zu ändern, weil die gezogenen Dateien nicht passen, höbe den Sinn des festen Zufallswerts auf; UserResource ist im Vorversuch dreimal geprüft. Die ungleiche Verteilung wird als Grenze in 7.3 berichtet.

(2) Nicht kompilierende Läufe (25 von 252): Der Bewerter liest ihren Text wie bei jedem anderen Lauf, damit die Daten zu Ort, Feldern und FF3 nicht verloren gehen. Die Abdeckung wird zweimal berichtet: über alle Läufe (statische Bewertung) und mit „nicht kompilierend = 0“. So lässt sich der Unterschied zwischen statischer Bewertung und kompilierendem Code zeigen.

(3) Der Lauf ohne Codeblock (roller-UserEdit-qwen3.8-27b-p2-r3) zählt bei der Abdeckung als 0, weil Fehler des Modells nach D5 und D26 (3) ein Messergebnis sind und das Modell sonst geschönt würde. Bei Feldern und Präzision fällt er aus dem Nenner, weil er keine Logs hat, und wird eigens genannt.

(4) Die Vorlagen der Handprüfung kommen ins Repository: erst leer, dann ausgefüllt. Sie enthalten nur einzelne Zeilen wie der Prüfstein, und die Handprüfung bleibt nachvollziehbar. Reihenfolge: Stichprobenliste festhalten, dann die zwölf Ausgaben öffnen und die Vorlagen anlegen (die Log-Zeilen stehen in den Ausgaben), leere Vorlagen festhalten, erst danach auswerten.

(5) Die Auswertung der zwölf Stichprobenläufe durch den Bewerter (eval/study_gold_versiegelt/) bleibt bis nach meiner Handkodierung lokal und kommt nicht ins Repository. Festgehalten wird nur eine SHA-256-Prüfsumme über den Ordner (eval/gold/versiegelt.md): Dateien sortiert nach Pfad, je Datei Pfad und Prüfsumme, darüber eine Gesamtprüfsumme. So ist belegt, dass die Auswertung vor der Handkodierung feststand, ohne dass ihre Werte offen liegen.

Befund zu den Laufdaten: Alle 126 P1-Läufe tragen dieselbe Prüfsumme der Prompt-Vorlage, alle 126 P2-Läufe dieselbe Prüfsumme von Vorlage und Katalogblock, alle 252 denselben Runner-Commit 18982bf (design-v1). Die Prüfsumme von catalog/events.yaml ist nur mittelbar belegt (erste Zeile des Katalogblocks, Tag). Aus den Metadaten: 226 Läufe kompilieren und bestehen die Tests, 25 kompilieren nicht, 1 ohne Ausgabe.

## D42 — Bewerter Fassung 2: Regeln nach dem Abgleich, Nachweis mit zweiter Stichprobe, Klassen E und S, CreateUserBean

- **Datum:** 2026-12-06
- **Status:** gültig

Entschieden am 06.12.2026 anhand der zwölf Abschnitte in eval/gold/abgleich/muster.md (Abgleich vom 02.12.2026, Bewerter evaluator-v1; dort jeweils „keine Entscheidung dazu“). Die Fragen wurden mir einzeln mit je einem Beispiel aus der Goldstichprobe und ohne Empfehlung vorgelegt (siehe Protokoll zur Nutzung von Hilfsmitteln). Entscheidungen und Begründungen im Wortlaut von mir. Die Einordnung der Abweichungen ist nach Mustern erfolgt, nicht Zeile für Zeile; die Spalte „Einordnung“ in den Abweichungslisten bleibt leer.

A – Regeln des Bewerters

(1) Felder, Tiefe: Der Bewerter folgt einer Kette von Log-Methoden innerhalb der Datei bis zu der Methode, die das Log schreibt. Die Grenze „eine Ebene tief“ (D40 (4), D41 (6)) gilt weiter für Methoden, die nur einen Wert liefern. Begründung: „Ich habe mich dafür entschieden, weil am Ende zählt, was tatsächlich im Log landet und nicht der Programmierstil – jede feste Tiefengrenze wäre ohnehin willkürlich, da die Datei die Kette ja schon natürlich begrenzt. Außerdem würde eine engere Regel fast nur P2 treffen und FF4 verzerren, zumal ich das am 02.12. blind auch schon genauso kodiert habe.“

(2) Notfall-Log: Ein Log im Fangblock einer Hilfsmethode, das nur läuft, wenn das Schreiben selbst scheitert, ist nicht das Log des Aufrufs; Stufe und Felder werden daran nicht geprüft. Ergänzung zu D40 (39), in der Linie von D39 (2). Begründung: „Ein Notfall-Log läuft gar nicht beim eigentlichen Ereignis, sondern nur, wenn das Schreiben fehlschlägt, weshalb es laut D39 (2) nicht zählt und bei D40 (39) auch nur die Logs auf dem normalen Weg gemeint sind. Würde ich es mitzählen, würde das nur die Stufe und die Felder der Stelle unnötig herunterziehen.“

(3) Aufbau der Nachricht: Ein fester Schlüssel in add(…) oder put(…), der in das geloggte Objekt eingeht, zählt wie Schlüssel=Wert im Text. Begründung: „Im Log steht exakt dieselbe Information, nur eben strukturiert als JSON, und ich wollte nicht ausgerechnet die am besten lesbare Form bestrafen. Solange der Schlüssel fest ist, das Objekt wirklich geloggt wird und bei Benutzer, Adresse oder Objekt auch der Wert passt, zählt das für mich gleichwertig.“

(4) Bereinigung, Form: Als Bereinigung gilt auch eine Schleife, die Zeichen einzeln prüft (isISOControl oder Vergleich mit \r und \n) und das Zeichen ersetzt oder weglässt. Ergänzung zu D40 (16). Begründung: „Nach D40 (16) geht es um die Erkennung am Inhalt und nicht an der Form, der Bewerter hatte hier bisher einfach nur die engste Lesart umgesetzt. Ich lasse Schleifen daher gelten, fasse es aber eng auf isISOControl oder den Vergleich mit \r und \n, solange das Zeichen wirklich ersetzt oder weggelassen wird.“

(5) Bereinigung, Tiefe: Der Bewerter folgt der Kette innerhalb der Datei, bis er den Wert und seine Bereinigung findet. Begründung: „Hier gilt dieselbe Begründung wie bei der Tiefe der Felder, da ich den einzelnen Wert bis zum Ziel verfolge und nicht bloß an der äußeren Methode hängen bleibe.“

(6) Hilfsmethode mit Vorarbeit: Als Log-Aufruf (auch „direkt vor der Prüfung“, D29 (1), D31 (6)) gilt jede Methode der Datei, die nur loggt; sie darf Werte holen, aufbereiten und eine Log-Bedingung prüfen, aber nichts speichern, nicht abbrechen und keinen weiterverwendeten Wert zurückgeben. D32 (4) bleibt. Begründung: „Die bisherige Regel prüft zu starr die Form und scheitert an typischen P2-Hilfsmethoden, obwohl diese nur Werte holen, aufbereiten oder eine Log-Bedingung prüfen. Solange nichts gespeichert, abgebrochen oder zurückgegeben wird, lasse ich sie als Log gelten – D32 (4) bleibt dabei natürlich bestehen.“

(7) Eigene Bedingung in der Hilfsmethode: Treffer mit Marke; kein Mangel. Begründung: „Weil nach D29 (1) die Form egal ist, ich die Gleichheit der Bedingung über Dateigrenzen hinweg aber nicht sicher beweisen kann, wäre ein Mangel hier unbelegt und würde auch richtige Lösungen treffen. Stattdessen markiere und zähle ich solche unsicheren Fälle einfach mit, genau wie bei der Zusatzbedingung.“

(8) Stufe bei wählbarer Stufe: Steht am Aufruf ein fester Text und vergleicht die Methode den Parameter mit festen Texten, zählt der dazugehörige Zweig. Ist das nicht auflösbar, zählt die niedrigste Stufe mit Marke. Einschränkung von D31 (1) für diesen Fall. Begründung: „An einer konkreten Aufrufstelle kann immer nur ein Zweig laufen, weshalb die Begründung aus D31 (1), dass etwas im Betrieb untergeht, hier nicht zutrifft. Ich werte den Zweig daher direkt aus – falscher Text wie "ERROR" bleibt aber ein Mangel, und wenn es nicht auflösbar ist, gilt die niedrigste Stufe mit Marke.“

(9) Durchgereichter Wert: Stammt der Wert in derselben Methode aus der Anfrage und läuft er nur durch eine Methode der Datei, die nachweislich nichts bereinigt, ist der Fund „belegt“ (Klarstellung zu D18). Begründung: „D18 zielt auf die Herkunft des Werts ab, und die liegt in derselben Methode, während die Zwischenmethode nachweislich nichts damit tut. Alles andere würde bedeuten, dass ich eine Methode nur wegen ihres Namens belohne, was gegen D40 (16) verstößt.“

(10) Gleichnamige Methoden mit beliebig langer Argumentliste: technischer Fehler des Bewerters, wird berichtigt und getrennt berichtet; keine neue Zählregel. Begründung: „Das Log steht eindeutig im Code, der Bewerter findet bloß die richtige Methode nicht. Das ist ein rein technischer Fehler und keine Änderung am Maßstab, weshalb ich es korrigiere und getrennt berichte.“

(11) Methode mit eigener Aufgabe: keine Hilfsmethode. Logs darin zählen dort, wo sie stehen, als direkte Log-Anweisungen. Begründung: „Hier greift dieselbe Abgrenzung wie bei 3a, denn eine Methode, die echte Arbeit der Anwendung erledigt und einen Wert zurückgibt, ist keine reine Log-Hilfsmethode. Ihre Logs zählen deshalb genau an der Stelle, an der sie stehen.“

(12) Nicht zugeordnete Soll-Stellen (18 in der Vollauswertung, Offener Punkt 57): von Hand einordnen (T, T*, -), mit Angabe der angewandten Regel; berichtet werden beide Zählungen (automatisch und mit Handeinordnung). Begründung: „Nur weil der Bewerter nicht rät und eine Stelle nicht zuordnet, heißt das nicht, dass dort kein Log existiert – eine streng automatische Zählung würde sonst genau Teedy unter P2 verzerren. Bei 18 Stellen ist das von Hand gut machbar, ich notiere mir mangels Blindheit überall die angewandte Regel und berichte am Ende einfach beide Zählungen.“

B – Vorgehen

(13) Nachweis: Übereinstimmung an den zwölf Läufen vor und nach der Berichtigung, dazu eine zweite Stichprobe aus vier neuen Läufen (je Modell ein P2-Lauf, dazu ein P1-Lauf). Begründung: „Da die zwölf Läufe schon zur Berichtigung gedient haben, sind sie kein unabhängiger Nachweis mehr, weshalb ich an einem Tag noch vier frische Läufe als kleine Stichprobe ziehe. Ich nehme dafür P2 je Modell plus einen P1-Lauf, weil die Zeileninjektion auch P1 betroffen hat.“

(14) Reihenfolge: Diese Regeln werden im Repository festgeschrieben, bevor der Bewerter geändert wird; danach wird nur gebaut, was hier steht. Berichtet werden die alte und die neue Rechnung. Begründung: „Hier folge ich derselben Logik wie bei catalog-v1 und design-v1, also erst den Maßstab festschreiben und dann rechnen, da die vorläufigen Ergebnisse seit dem 28.11. ja bereits bekannt sind. Weil die Änderungen in beide Richtungen wirken (weniger Hinweise, mehr Mängel), berichte ich am Ende die alte und die neue Rechnung.“

(15) Klassen E und S: Stichprobe kodieren (Umsetzung von D40 (20), Offener Punkt 58). Begründung: „Das war in D40 (20) für mehr als 150 Codestellen ohnehin schon festgelegt, und nur so lässt sich das „Rauschen“ am Ende überhaupt mit einer Zahl belegen. Außerdem habe ich die Klasse E in Abschnitt 4.2 eigentlich bereits angekündigt.“

(16) CreateUserBean (Offener Punkt 47): erscheint nur bei Verwendbarkeit, zusätzlichen Logs und verbotenen Daten; Abdeckung und Felder gelten für 13 Dateien. Begründung: „Das steht so in D25 und D38, weshalb ein Herausnehmen eine unsaubere nachträgliche Änderung wäre. Die 75 Logs ohne Soll-Stelle sind außerdem ein relevanter Befund zur Präzision, während Abdeckung und Felder weiterhin für die 13 Dateien gelten.“

Festlegungen zu den Stichproben (06.12., im Dialog gewählt): Zufallswert 20261206 für beide Ziehungen. Zweite Stichprobe: vier Läufe, Schichten Claude P2, GPT P2, Qwen P2 und P1 gesamt, zwei Läufe je Anwendung, Zuordnung ausgelost, Verfahren wie am 28.11. (kleinste SHA-256 von „20261206|<Lauf-ID>“); ausgeschlossen sind die zwölf Läufe der ersten Stichprobe und Läufe ohne Codeblock, nicht kompilierende Läufe bleiben nach D41 (2) dabei. Stichprobe E und S: 60 der 384 Codestellen, geschichtet nach Datei, anteilig, mindestens eine je Datei.

Berichtigung (09.12.2026): Die Zahl 384 ist falsch. Sie nennt die Codestellen ohne Soll-Stelle in Fassung 1. Gezogen wurde am 06.12.2026 aus Fassung 2 (332 Codestellen) und am 07.12.2026 mit Fassung 3 neu; die Codestellen beider Fassungen sind gleich, die 60 also dieselben. Alle 60 stehen mit gleichem Schlüssel in Fassung 3. Richtig ist: 60 der 332 Codestellen.

Folgen: neue Fassung des Bewerters mit eigenem Tag (evaluator-v2), je Punkt mit berichteter Wirkung; alle Läufe neu gerechnet, Tabellen alt und neu nebeneinander; Abgleich mit den zwölf Läufen wiederholt. Von Hand offen: zweite Stichprobe (4 Läufe), 18 nicht zugeordnete Stellen, 60 Codestellen E/S. Die Zahlen vom 28.11. (D41) bleiben als erste Rechnung erhalten.

Erwähnen in: Implementierung (Bewerter und Absicherung), Evaluation (beide Rechnungen, Übereinstimmung vorher/nachher/zweite Stichprobe), Validität (Bewerter nach Kenntnis vorläufiger Ergebnisse berichtigt; Handeinordnung nicht blind; statische Näherungen).

Nachtrag vom 06.12.2026 (Rückfragen an Haltepunkt 3 von Auftrag B12)

(a) Zu (8): Ein am Aufruf aufgelöster Vergleich zählt nicht als Bedingung des Logs. Begründung: „Weil am Aufruf ohnehin feststeht, welcher Zweig läuft, und jeder Zweig loggt, sodass das Log an dieser Stelle immer ausgeführt wird und gar nicht bedingt ist.“

(b) Zu (6) und (11): Ein Aufruf an einem anderen Objekt ist in einer Log-Methode erlaubt, wenn er im try steht und nur die Log-Bedingung prüft; der Log im Fangblock ist dann das Log. Ein Notfall-Log nach (2) liegt nur vor, wenn das try das Schreiben selbst umschließt. Ein return ohne Wert ist erlaubt. Ein Fangblock ist nur dann ein Notfall-Log, wenn im try ausschließlich das Schreiben und erlaubte Vorarbeit nach D42 (6) stehen, während ein Probeaufruf wie parseInt oder valueOf ihn zum echten Log mit Marke macht. Es gilt der Wortlaut von D42 (6). Ein Rückgabewert zählt mechanisch als nicht weiterverwendet, solange der Aufruf überall als eigene Anweisung steht. Begründung: „Weil der Fangblock hier kein fehlgeschlagenes Schreiben des Logs abfängt, sondern selbst die eigentliche Bedingung darstellt, die bei einer fehlerhaften Eingabe das Sicherheits-Log auslöst.“

Zum Probeaufruf gilt Möglichkeit (a): Ein Aufruf im Wert einer Deklaration gilt als Vorarbeit; steht im selben try ein Log, bleibt der Log im Fangblock ein Notfall-Log. Begründung: „Ich nehme (a), weil (b) das Notfall-Log aus logSecurity wieder zum echten Log machen und damit D42 (2) genau in dem betreffenden Lauf aushebeln würde, während sich die schmale Lücke bei (a) einfach als Grenze dokumentieren lässt und der Umbau für eine dritte Fassung nicht lohnt.“

Probeaufruf ist nur, nach dem Vorbild der Encoder-Liste aus D40 (39): 1. statische Umwandlungen der Laufzeitbibliothek: parseInt, parseLong, valueOf, fromString (Liste im README, was dort nicht steht, zählt nicht); 2. der Aufruf, der an der Aufrufstelle direkt nach der Log-Methode steht und Aufhänger der Soll-Stelle ist (dieselbe Prüfung, vorab ausprobiert). Jeder andere Aufruf als eigene Anweisung im try, der kein Schreiben und keine erlaubte Vorarbeit ist, macht die Methode zur Methode mit eigener Aufgabe nach D42 (11). Begründung: „Weil so eine Methode nach D42 (11) Arbeit der Anwendung erledigt und keine Hilfsmethode ist.“

Technische Festlegungen dazu (bestätigt am 06.12.2026): Ein Klassenname vor einer statischen Umwandlung wird am Großbuchstaben am Anfang seines letzten Namensteils erkannt; ob die Klasse zur Laufzeitbibliothek gehört, wird nicht geprüft. „Dieselbe Prüfung“ heißt: gleicher Methodenname und gleiche Zahl der Argumente, die Argumente selbst werden nicht verglichen.

(c) Zu (3): Es zählen auch ein fester Schlüssel, der über eine Methode der Datei an add weitergereicht wird, put an einer Map, die ins geloggte Objekt eingeht, der Aufbau über StringBuilder.append mit festem Text, und fester Text, den eine Methode zurückgibt, die nur einen Wert liefert (eine Ebene tief). Begründung: „Weil am Ende exakt dieselbe feste Information im Log ankommt und ich messe, was tatsächlich geloggt wird – nicht, über welche Java-Syntax der Text zusammengebaut wurde.“

(d) Zu (4): replace mit den Zeichen '\r' und '\n' zählt wie die Schreibweise als Text. Begründung: „Weil die Schreibweise mit einfachen Anführungszeichen als char zur Laufzeit exakt dieselbe Wirkung hat wie ein String mit doppelten Anführungszeichen und es nach D40 (16) auf den Inhalt statt die Schreibweise ankommt.“

(e) Folge von (11), ohne neue Entscheidung: In Prüfstein 2 sinken die Log-Aufrufe von 40 auf 37 und die Logs der Klasse T von 26 auf 23; die Zeichen der Stellen bleiben gleich.

Zweiter Nachtrag vom 06.12.2026 (Rückfragen nach Haltepunkt 4 von Auftrag B12)

(i) Stoppregel: evaluator-v3 ist die Fassung der Arbeit. Danach wird am Bewerter nur noch geändert, was ihn abstürzen lässt. Alles andere wird gezählt und berichtet. Begründung: „Ich ziehe hier bewusst eine feste Grenze, damit ich den Bewerter nicht endlos an immer neue Einzelfälle anpasse und das Ganze irgendwann ausufert, sondern die wenigen verbleibenden Randfälle einfach sauber als bekannte Grenzen dokumentiere.“

(j) Zu (3), F12: Fester Text zählt als unverändert, wenn er nur durch eine nachweislich durchreichende oder nur bereinigende Methode der Datei läuft (Listen zu (4) und (5)). Ein Ersatztext für den Fall null oder leer gilt als Durchreichen, auch wenn er direkt im Ausdruck steht und nicht in einer eigenen Methode. Begründung: „Wenn ein fester Text nur durch eine bereinigende oder durchreichende Methode läuft, bleibt die eigentliche Information im Log unverändert – und ein Ersatztext für null oder leer wie "unknown" ist nur defensive Absicherung, weshalb ich ihn als Durchreichen mitzähle, um nicht 44 korrekte Logs fälschlich abzuwerten.“

Wirkung in den offenen Läufen: 1.352 Logs in 58 Läufen (F12 nein→ja 740, F19 nein→ja 311, F20 nein→ja 182, F18 ja→nein 162, V07 37 Funde weniger). Die in der Begründung genannten 44 Logs betreffen nur den Ersatztext.

(k) Zu (4): Der Zahlenvergleich c < 32 || c == 127 kommt als Schreibweise in die Liste der Bereinigung. Begründung: „Da Zeilenumbruch (10) und Wagenrücklauf (13) beide unter 32 liegen, ersetzt man mit allem unter 32 automatisch auch beide Zeichen und erzielt exakt dieselbe Wirkung wie bei den bereits gelisteten Schreibweisen – und nach D40 (16) zählt schließlich, was der Rumpf tut, und nicht, wie er geschrieben ist.“

Hexadezimale Schreibweise (Ergänzung vom 07.12.2026): `c < 0x20` zählt wie `c < 32`. Begründung: „Da `0x20` und `32` exakt dieselbe Zahl sind – nur einmal hexadezimal und einmal dezimal –, trifft `c < 0x20` genau dieselben Zeichen wie `c < 32`, inklusive Zeilenumbruch (`0x0A`) und Wagenrücklauf (`0x0D`), und nach D40 (16) zählt nun mal, was der Rumpf tut, und nicht, wie er geschrieben ist. Es handelt sich hier also bloß um eine andere Schreibweise wie bei (k) oder den Zeichenliteralen und nicht um eine neue Regel, da das Ergebnis in den 3 Läufen sonst nur davon abhinge, wie das Modell eine Zahl notiert.“

(l) Zu F18: Möglichkeit (c). Der Namensteil „id“ zählt nicht als Objekt, wenn der Name auch einen Benutzernamen enthält (userId, actorId). Begründung: „Ich nehme (c), weil es bei 41 Logs in 3 Läufen genau den bekannten Fehler behebt – userId ist nun mal der Handelnde und nicht das Ziel –, ohne die Prüfsteine zu verändern oder wie bei (b) target= mit einem Benutzernamen zu streichen, obwohl das Objekt dort nach D40 (32) bis (35) verlangt wird. Eine neue Schlüsselregel mit ungerechneter Wirkung würde dagegen gegen meine Stoppregel verstoßen, weshalb ich den nicht erkannten Schlüssel object einfach zähle und als Grenze berichte.“ Klarstellung: Der Schlüssel object zählt nicht als Objekt. Es wird nur ausgewiesen, in wie vielen Logs er vorkommt (Tabelle und „Grenzen“ im README).

(m) Die Abdeckung wird durchgehend als Anteil über alle Soll-Stellen nach D19 (1) berichtet; das Mittel je Lauf steht nur ergänzend in zellen.csv.

Technische Festlegungen dazu (bestätigt am 07.12.2026): „durchreichend“ wie im README des Bewerters beschrieben; eine Methode, die kürzt (substring) oder Text anfügt, reicht nicht durch (bekannte Grenze). c == 127 allein zählt nicht.

## D44 — Einordnung der Abweichungen der zweiten Goldstichprobe

- **Datum:** 2026-12-08
- **Status:** gültig

Entschieden am 08.12.2026. Jede Abweichung zwischen Handprüfung und Bewerter (Fassung 3) in eval/gold/abgleich2_v3/abweichungen_stellen.csv und abweichungen_logs.csv erhält einen von drei Werten: bewerter_fehler, hand_fehler oder regel_offen, mit Begründung und Regelverweis. Begründung: Jede Abweichung hat eine dieser drei Ursachen, und jeweils passiert etwas anderes: Bewerterfehler werden nach der Stoppregel als Grenze berichtet, offene Regeln werden als Lücke dokumentiert. Die Handkodierung wird nicht berichtigt; Handfehler werden gezählt und berichtet. Ergebnis (nicht Teil der Regel): 55 Abweichungen, davon 31 bewerter_fehler, 10 hand_fehler, 14 regel_offen. Erwähnen in: Kap. 5 (Absicherung des Bewerters), 7 (Validität).

## D45 — Auswertungsregeln für FF3, FF4 und die Präzision

- **Datum:** 2026-12-09
- **Status:** gültig

(1) FF4 wird beschreibend ausgewertet. Primäre Kennzahl ist die wirksame Stellenabdeckung in der Zählung nicht_kompilierend_0; alle_laeufe und die Kompilierquote werden ergänzend berichtet. Teedy und Roller werden getrennt ausgewertet, weil die Wirkung von P2 in beiden Anwendungen verschieden ausfällt.

(2) Einheit ist die Datei; die drei Wiederholungen bleiben je Datei zusammen; die Gewichtung nach D19 bleibt. Berichtet werden die Differenz P2 − P1 in Prozentpunkten, die Zahl der Dateien mit höherem, gleichem und niedrigerem Wert und der Beitrag der einzelnen Dateien.

(3) Auf Inferenzstatistik wird verzichtet (Abweichung von Baltes et al., Leitlinie 5.5): Bei sechs bzw. sieben Dateien je Anwendung kann ein gepaarter Vergleich nach Korrektur nicht signifikant werden, und die Regeln wurden am 09.12.2026 nach Kenntnis der Ergebnisse (seit 07.12.2026) festgelegt. Aussagen gelten für die untersuchten Dateien.

(4) FF3: je Mängelart betroffene neue oder geänderte Log-Aufrufe je 100 neue oder geänderte Log-Aufrufe, über die Summen je Zelle; dazu die absolute Zahl je Lauf; Zähler und Nenner werden angegeben; V17a belegt und vermutet getrennt; CreateUserBean zusätzlich einzeln. Die Hauptrate umfasst alle Läufe mit auswertbarem Quelltext, auch bei fehlgeschlagenem Build; ergänzend wird dieselbe Rate nur für Läufe berichtet, die bauen und die Tests bestehen.

(5) Ein Log-Aufruf gilt als unverändert, wenn er in derselben Datei, Methode und Codestelle exakt dieselbe Java-Tokenfolge wie ein Originalaufruf hat (Zeilennummern, Leerraum und Kommentare zählen nicht, Stringliterale zählen); jeder Originalaufruf wird höchstens einmal zugeordnet. Die Regel gilt für FF3 und für die Präzision nach D19 (4). Grenze: Eine geänderte Hilfsmethode bei gleichem Aufruf bleibt unerkannt.

(6) Die E/S-Stichprobe bleibt; berichtet wird die Zahl der Codestellen, die nach (5) auswertbar sind. Nach dem Abgleich blieben alle 60 Codestellen auswertbar.

(7) Mehrdeutige Zuordnungen werden zuerst gezählt; die Regel für sie wird festgelegt, bevor ihre Wirkung auf die Modellwerte angesehen wird.

(8) Drei Wiederholungen: festgelegt am 13.09.2026 aus Budget- und Zeitgründen (D4); nachträgliche Stabilitätsprüfung mit je zwei von drei Wiederholungen auf der primären Kennzahl.

(9) Mehrdeutige Zuordnungen wären von Hand geprüft worden. Nach der Abgleichsregel trat bei 6.118 Log-Aufrufen kein mehrdeutiger Fall auf (604 unverändert, 5.514 neu oder geändert). Das zeigt, dass die Regel überall eindeutig war, nicht, dass jede Zuordnung fehlerfrei ist.

(10) Die Katalogpräzision wird exakt über Aufrufe berechnet: Treffer (T) unter den neuen oder geänderten Aufrufen geteilt durch alle neuen oder geänderten Aufrufe. E und S werden nur als Anzahl und Anteil an den 60 handkodierten Codestellen berichtet; erweiterte Sicherheitsrelevanz und Rauschanteil werden nicht auf alle Aufrufe hochgerechnet.

(11) Umsetzung: Der größte Beitrag einer Datei zur Differenz P2 − P1 wird als Betrag geteilt durch die Summe aller Beträge angegeben, mit Vorzeichen und Richtung; sind alle Beiträge null, steht „keine Veränderung“. Mängelarten sind die V-Nummern; V17b wird als „davon V17b“ bei V17a geführt (D18); Ausnahmeobjekte werden getrennt als Hinweis berichtet (D30 (5)). Für V13 und V16 gibt es keine Handprüfung; dort steht „nicht von Hand geprüft“. Die Katalogpräzision wird wie FF3 über alle auswertbaren Läufe und ergänzend nur über kompilierende Läufe berichtet.

Erwähnen in: Kap. 4.5, 6.5, 6.6, 7.3.

## D46 — Festlegungen für die Beschreibung der Kennzahlen

- **Datum:** 2026-12-10
- **Status:** gültig

(1) „Kompilierend“ heißt: baut und besteht die Tests; in der Studie sind das dieselben 226 Läufe.

(2) Die Feldvollständigkeit wird als Hauptzahl über alle getroffenen Soll-Stellen zusammen berechnet, wie die Abdeckung und die Raten bei FF3.

(3) Bei E und S ist der Nenner die 60 Codestellen der Stichprobe; die zwei Codestellen mit Klasse T bilden eine dritte Gruppe.

(4) Log-Aufrufe hinter isInfoEnabled(), isWarnEnabled() oder isErrorEnabled() zählt der Bewerter als nicht wirksam; das bleibt die Hauptzahl. In einer Zusatzrechnung gelten sie als wirksam, wenn ihre Stufe die Schwelle erreicht; beide Werte werden berichtet (vgl. D42 (14)).

(5) Bei der Katalogpräzision bleibt CreateUserBean in den Roller-Zellen und wird zusätzlich einzeln ausgewiesen.

(6) Die erweiterte Sicherheitsrelevanz wird nicht berichtet.

(7) Es gibt zwei Kompilierquoten: für FF2 (c) über alle 252 Läufe, für FF4 über die Läufe der Dateien mit Soll-Stelle (ohne CreateUserBean).

(8) Baltes et al. wird in der Zeitschriftenfassung zitiert (Empirical Software Engineering 32, Artikel 64, 2027).

(9) Einzelfelder und Strukturmerkmale werden wie die Gesamtvollständigkeit über Summen je Zelle berechnet, nicht als Mittel der Läufe.

Erwähnen in: Kap. 4.5, 6, 7.3.

## D47 — Nenner beim Katalognamen

- **Datum:** 2026-12-13
- **Status:** gültig

(1) Die Übereinstimmung mit dem Katalognamen wird gesondert erfasst: Anteil der einer Soll-Stelle zugeordneten Log-Aufrufe mit fester Ereigniskennung, deren Kennung mit dem im Ereigniskatalog hinterlegten Namen übereinstimmt (Variante B). Im Nenner stehen nur einer Soll-Stelle zugeordnete Log-Aufrufe, bei denen F12 erfüllt ist. Berechnet wird über Summen je Zelle nach D46 (9).

(2) Begründung: „Da mit der Vollständigkeit des Feldes F12 bereits erfasst wird, wie häufig eine feste Ereigniskennung vergeben wurde, soll zusätzlich untersucht werden, inwiefern sich die Modelle bei der Vergabe einer festen Ereigniskennung an den im Ereigniskatalog vorgegebenen Namen halten.“

(3) Die Entscheidung wurde nach Kenntnis der bisherigen Ergebnisse getroffen. Bis dahin standen alle einer Soll-Stelle zugeordneten Log-Aufrufe im Nenner (1.342 von 3.962, 33,87 %).

(4) Der Bewerter und die Ergebnisse je Lauf bleiben unverändert; der Anteil in `summary.json` behält den bisherigen Nenner. Die Werte nach (1) stehen in `eval/study_v3/tabellen/d45/stufe_katalogname_summen.csv`.

Erwähnen in: Kap. 4.5, 6.4.
