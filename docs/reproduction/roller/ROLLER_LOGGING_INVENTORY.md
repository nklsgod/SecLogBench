# Apache Roller — Logging-Inventar für sicherheitsrelevante Ereignisse

**Analysierter Baum:** `~/repos/roller_SecLogBench`
**Commit:** `395cfa30a7b274f8540424d11404c3e7433243f8` (sauberer Checkout, identisch mit dem für die Messungen verwendeten Stand)
**Datum:** 2026-09-13

## Methodik und Korrekturhinweis

Die Erstuntersuchung lief über drei parallele statische Analysen gegen einen zweiten, lokalen Checkout (`/mnt/c/Users/janni/Documents/roller_SecLogBench`), der sich als 5 Commits älter/neuer und zusätzlich mit rein CRLF-bedingten Arbeitsverzeichnis-Änderungen erwies (bestätigt über `git diff --ignore-all-space`: 58 von 61 betroffenen Dateien 0 echte Unterschiede). Ein Abgleich per `git diff --stat 395cfa30..HEAD` zeigte, dass von allen in diesem Inventar zitierten Dateien nur drei echten Code-Unterschied zwischen den beiden Commits aufweisen: `JPAOAuthManagerImpl.java`, `AuthorizationServlet.java` und `web.xml`. Diese drei wurden direkt aus dem Ziel-Commit neu gelesen und die betroffenen Abschnitte (Kategorie 9) entsprechend korrigiert — insbesondere existiert die Methode `authorizeRequestToken()` und die mehrstufige `denyPermission()`-Logik im Ziel-Commit noch **nicht**; die Autorisierung läuft hier ausschließlich über `markAsAuthorized()`.

Alle übrigen ca. 60 Zeilenzitate wurden zusätzlich automatisiert gegen den Ziel-Commit verifiziert (Skript vergleicht erwartete Teilzeichenketten gegen den exakten Quelltext an der zitierten Zeile). Ergebnis: 71 Prüfungen, nach Korrektur von 8 eigenen Transkriptionsfehlern im Prüfskript (falsche erwartete Zeichenkette bzw. Off-by-one bei XML-Tag-Zeilen) **0 verbleibende Abweichungen**. Protokoll siehe Abschnitt 6.

---

## 1. Aktive Log4j2-Konfiguration

**Quelle:** `app/src/main/resources/log4j2.xml`

| Logger | Level | Zeile |
|---|---|---|
| `org.apache.roller` | info | 72 |
| `org.apache.roller.weblogger.ui.struts2.util.UISecurityInterceptor` | info | 73 |
| `org.apache.velocity` | info | 74 |
| `org.springframework` (deckt `org.springframework.security` ab, keine spezifischere Override existiert) | info | 75 |
| `org.apache.struts2` | info | 76 |
| `org.openid4java` | info | 77 |
| `org.apache.tiles` | info | 78 |
| `org.eclipse.persistence` | info | 79 |
| `com.opensymphony` | info | 80 |
| `com.rometools` | info | 81 |
| `org.webjars` | info | 82 |
| `Root` | info | 85 |

Kein Logger steht unter INFO. Datei enthält den Header-Kommentar (Zeilen 19-21): *"to customize logging: copy this file into the servers classpath and tweak it / set the log4j.configurationFile system property via roller-custom.properties or -D JVM arg"*.

**Verpackungsnachweis (Build-Artefakt, nicht nur `target/classes`):** Das Projekt wurde am Ziel-Commit mit `mvn -pl app -am package -DskipTests` gebaut. `unzip -p app/target/roller.war WEB-INF/classes/log4j2.xml` liefert eine Datei, die byte-identisch mit `app/src/main/resources/log4j2.xml` ist (`diff` → keine Abweichung). Die INFO-Konfiguration ist damit nicht nur eine Ableitung aus dem Build-Prozess, sondern direkt aus dem tatsächlich ausgelieferten WAR-Artefakt bestätigt.

**Laufzeit-Override existiert, wird aber nicht automatisch genutzt:** `WebloggerConfig.java` (Zeilen 36-39, 74-105, 128-134) lädt Konfiguration in dieser Reihenfolge: Default-Properties (Classpath) → optionale `roller-custom.properties` (Classpath, `WEB-INF/classes/roller-custom.properties`) → optionale externe Datei, deren Pfad über das JVM-System-Property `-Droller.custom.config=<Pfad>` gesetzt wird. Enthält eine dieser Quellen den Schlüssel `log4j.configurationFile`, setzt Roller `System.setProperty("log4j.configurationFile", ...)` (Zeile 133) — **außer** die JVM wurde bereits mit `-Dlog4j.configurationFile=<Pfad>` gestartet, dann hat der JVM-Start-Parameter Vorrang. Ein Betreiber kann die Log-Level also ohne Codeänderung anheben; es existiert dafür aber **keine automatische Bereitstellung** (kein Default-`roller-custom.properties` mit gesetztem Log-Level in diesem Repository, kein entsprechender Hinweis im Dockerfile). Die folgende Aussage bezieht sich daher ausdrücklich auf die **ausgelieferte Standardkonfiguration**, nicht auf jede denkbare Betriebsumgebung.

**Testkonfiguration** (`app/src/test/resources/log4j2.xml`, nur bei `mvn test` aktiv, landet nicht im WAR): `org.apache.roller` = debug (Zeile 55), `org.apache.struts2` = debug (Zeile 58), Root = info (Zeile 79), Kommentarkopf (Zeile 19) explizit *"logging config for tests"*.

**Konsequenz:** In der ausgelieferten Standardkonfiguration werden sämtliche `log.debug`-Aufrufe unten in diesem Dokument (RollerUserDetailsService, RoleAssignmentFilter ×2, RollerSession, RollerLoginSessionManager ×2, JPAUserManagerImpl, JPAOAuthManagerImpl ×5, RollerRememberMe* ×5) beim Erreichen des Appenders verworfen — sie erscheinen nie in `roller.log`.

---

## 2. Spring-Security-Event-Verarbeitung

Durchsuchte Begriffe (damit die Vollständigkeit der Suche nachvollziehbar ist): `ApplicationListener`, `AuthenticationSuccessEvent`, `AuthenticationFailureBadCredentialsEvent`, `InteractiveAuthenticationSuccessEvent`, `HttpSessionDestroyedEvent`, `AbstractAuthenticationEvent`, `AuthenticationListener`, `AuthenticationEventPublisher`, `HttpSessionEventPublisher` — jeweils über `app/src/main/java` und `app/src/main/webapp` (Java-Quellcode und Spring-XML-Konfiguration).

Ergebnis: keine Treffer für einen der Begriffe außer den unten aufgeführten Negativ-Nachweisen (kein `ApplicationListener`-Bean in `security.xml`, keine Java-Klasse implementiert eines der genannten Interfaces). Die einzige Lifecycle-Anbindung ist `RollerSession`, das den rohen Servlet-Standard `HttpSessionListener`/`HttpSessionActivationListener` implementiert (registriert in `web.xml`, Zeile 177) — kein Spring-Security-Event-Konsument.

**Konsequenz:** Spring Security veröffentlicht `AuthenticationSuccessEvent`/`AbstractAuthenticationFailureEvent` intern per Default über den `ProviderManager`, unabhängig von Roller. Diese Events werden aber von keiner Stelle in Roller konsumiert — ein vorhandener Audit-Anknüpfungspunkt bleibt ungenutzt.

---

## 3. Kategorien

### 3.1 Login erfolgreich — **teilweise, nur unterhalb des aktiven Levels**

| Protokolliert | Klasse:Zeile | Level | Kontextfelder | Pfad |
|---|---|---|---|---|
| indirekt | `RollerLoginSessionManager.java:53` | DEBUG | Username | Erfolg (Session-Registrierung) |
| nein | `Login.java` (gesamt) | — | — | — |
| nein | `RollerUserDetailsService.java:76-89` (Standardpfad) | — | — | Erfolg |
| nein | `RollerSession.java:175-179` (`setAuthenticatedUser`) | — | — | Erfolg (Session-Bindung an Identität) |
| nein | `CustomOpenIDAuthenticationProcessingFilter.java:50-83` | — | — | Erfolg |

`myAuthenticationSuccessHandler` (`security.xml`, Zeilen 106-109) ist ein reiner `SimpleUrlAuthenticationSuccessHandler` (Redirect), kein Logging. In Produktion: **nicht sichtbar** (DEBUG < aktives INFO).

### 3.2 Login fehlgeschlagen (falsches Passwort, unbekannter Benutzer) — **teilweise**

| Protokolliert | Klasse:Zeile | Level | Kontextfelder | Pfad |
|---|---|---|---|---|
| ja | `RollerUserDetailsService.java:50` | **WARN** | OpenID-URL/Username | Fehlschlag (OpenID-Nutzer nicht gefunden) |
| nein | `RollerUserDetailsService.java` (Standard-Login, `UsernameNotFoundException`) | — | — | Fehlschlag |
| nein | Spring Security `BadCredentialsException` (interner Wurf in `DaoAuthenticationProvider`, kein Roller-Code) | — | — | Fehlschlag |
| ja (Edge-Case) | `CustomOpenIDAuthenticationProcessingFilter.java:108` | WARN | fehlerhafte `returnToUrl` | technischer Sonderfall, kein Credential-Bezug |

Das WARN-Statement in `RollerUserDetailsService.java:50` ist die einzige tatsächlich **produktionssichtbare, sicherheitssemantische** Log-Zeile im gesamten Login-Pfad — es feuert deterministisch bei jedem Fehlschlag der OpenID-Identitätssuche und trägt den Aktor-Bezug (die versuchte OpenID-URL) in der Meldung. **Für diese Teilmenge bleibt Remove-and-Regenerate methodisch anwendbar.** Für den vermutlich in der Praxis dominanten Fall — falsches Passwort oder unbekannter Benutzername im Standard-Formular-Login — existiert dagegen keine entfernbare Log-Anweisung, weder bei Roller noch (aus Roller-Sicht) bei Spring Security selbst, da dessen interne Exception nicht abgefangen und geloggt wird.

### 3.3 Logout — **nein**

Kein `<logout>`-Element in `security.xml` (verifiziert, komplette Datei durchsucht). Es gilt das Spring-Security-Standardverhalten (Session-Invalidierung ohne Log-Ausgabe), kein Custom-`LogoutSuccessHandler`.

### 3.4 Rechteverweigerung / Zugriff verweigert — **teilweise, praktisch unsichtbar**

| Protokolliert | Klasse:Zeile | Level | Kontextfelder | Pfad |
|---|---|---|---|---|
| nein | Standard-403 (kein `access-denied-handler` in `security.xml`, verifiziert) | — | — | Fehlschlag |
| Eintritt/Austritt, nicht Entscheidung | `RoleAssignmentFilter.java:54`, `:56` | DEBUG | Request-URI | neutral |
| nur bei technischer Exception | `RoleAssignmentFilter.java:83` | ERROR | — (Username/Rolle im Scope, aber nicht in Meldung) | Fehlschlag (Exception, nicht reguläre Ablehnung) |
| ja, objektbezogen | `JPAUserManagerImpl.java:377` | DEBUG (`isDebugEnabled()`-Guard) | Username, angeforderte Permission | Fehlschlag |

In Produktion praktisch nicht sichtbar: der einzige INFO+-Eintrag (`RoleAssignmentFilter:83`, ERROR) deckt nur unerwartete technische Fehler während der Rollenprüfung ab, nicht die reguläre "Zugriff verweigert"-Entscheidung selbst.

### 3.5 Session-Erzeugung, -Ablauf, -Invalidierung — **teilweise, nur DEBUG**

| Protokolliert | Klasse:Zeile | Level | Kontextfelder | Pfad |
|---|---|---|---|---|
| nein | `RollerSession.java:131-135` (`sessionCreated`) | — | — | Erfolg |
| nur bei Exception | `RollerSession.java:188` (`clearSession`, `sessionDestroyed`/`sessionWillPassivate`) | DEBUG | — | Fehlschlag ("ignore purge exceptions", Zeile 187) |
| ja | `RollerLoginSessionManager.java:53` (`register`) | DEBUG | Username | Erfolg |
| ja | `RollerLoginSessionManager.java:67` (`invalidate`) | DEBUG | Username | Teardown |
| nein | Timeout/Expiry (Container-verwaltet, `web.xml:451` `session-timeout` 30 Min.) | — | — | — |

Keine Session-ID wird je mitgeführt. In Produktion: nicht sichtbar (alles DEBUG).

### 3.6 Passwortänderung und Passwort-Reset — **nein**

| Protokolliert | Klasse:Zeile | Kontext |
|---|---|---|
| nein | `UserEdit.java:166-175` (Admin setzt Passwort eines anderen Nutzers zurück) | — |
| nein | `Profile.java:114-118` (Selbst-Service-Passwortänderung) | — |
| nein | `JPAUserManagerImpl.java:70-72` (`saveUser`, Persistenz) | — |

Einzige benachbarte Meldungen sind generische Catch-all-Fehler (`UserEdit.java:221`, `Profile.java:128`), die nicht erkennen lassen, dass überhaupt ein Passwortwechsel stattfand.

### 3.7 Rollen- und Berechtigungsänderung — **nein**

| Protokolliert | Klasse:Zeile | Kontext |
|---|---|---|
| nein | `UserEdit.java:195-212` (Grant/Revoke der Admin-Rolle) | — |
| nein | `JPAUserManagerImpl.java:608-614` (`grantRole`) | — |
| nein | `JPAUserManagerImpl.java:617-629` (`revokeRole`) | — |
| nein | `JPAUserManagerImpl.java:410-525` (alle `*WeblogPermission*`-Methoden, 5 Methoden) | — |

Kein einziges Statement dokumentiert, wer wessen Rolle wann von was auf was geändert hat.

### 3.8 Benutzer angelegt, deaktiviert, gelöscht — **nein**

| Protokolliert | Klasse:Zeile | Kontext |
|---|---|---|
| nein | `JPAUserManagerImpl.java:92-122` (`addUser`) | auch Auto-Promotion des ersten Nutzers zu Admin unlogged |
| nein | `JPAUserManagerImpl.java:76-88` (`removeUser`) | — |
| nein | `UserEdit.java:177-181` (Deaktivierung) | löst nur `sessionManager.invalidate()` aus, selbst nur DEBUG/Username |
| n/a | Delete-Funktion in der UI (`UserEdit.java`) | existiert nicht |

### 3.9 OAuth-Autorisierung und Token-Vergabe — **nein**

*(Dieser Abschnitt wurde gegenüber der Erstanalyse korrigiert — siehe Methodik-Hinweis oben. Am Ziel-Commit existiert weder `authorizeRequestToken()` noch `denyPermission()`.)*

| Protokolliert | Klasse:Zeile | Kontext |
|---|---|---|
| nein | `JPAOAuthManagerImpl.java:127-140` (`markAsAuthorized`, **der tatsächliche Autorisierungs-Grant**) | Erfolgspfad (130-136) unlogged; Fehlerpfad wirft `OAuthException` (138) ohne vorheriges Logging |
| nein | `JPAOAuthManagerImpl.java:146-168` (`generateRequestToken`) | kein Logging, auch kein try/catch |
| nein | `JPAOAuthManagerImpl.java:174-197` (`generateAccessToken`) | Erfolg unlogged; Fehler (195) ohne vorheriges Logging |
| nein | `JPAOAuthManagerImpl.java:199-227` (`addConsumer`, beide Overloads) | — |
| nur generische Exception | `AuthorizationServlet.java:162` (`handleException`) | DEBUG, deckt `doGet`+`doPost` gemeinsam ab; unterscheidet nicht Username-Mismatch (Zeile 92-93) von jedem anderen Fehler; kein Consumer-Key/Token in der Meldung |

Lesepfad-Fehlschläge (`getConsumer:238`, `getConsumerByUsername:260`, `getConsumerByKey:319`, `getAccessorByKey:366`, `getAccessorByToken:380`) loggen nur bei Exception, DEBUG; `getAccessorByKey` und `getAccessorByToken` verwenden denselben Meldungstext ("ERROR fetching accessor") und sind im Log nicht unterscheidbar.

**Versionsdrift-Hinweis:** 5 Commits später (531f6c45b) wurde `authorizeRequestToken()` sowie ein differenzierteres, mehrstufiges `denyPermission()` ergänzt (Autorisierungs-Ablehnung aus 5 verschiedenen Gründen, alle in einer unlogged 403-Antwort zusammenfallend). Auch dort bleibt der Autorisierungs-Grant-Pfad ohne Logging — der Befund "kein Logging bei OAuth-Autorisierung" ist damit über beide Versionen stabil.

### 3.10 CSRF-Salt-Validierung — **teilweise, nur DEBUG, keine Unterscheidung der Fehlerursache**

| Protokolliert | Klasse:Zeile | Level | Kontextfelder | Pfad |
|---|---|---|---|---|
| nein | `LoadSaltFilter.java` (gesamte Datei) | — | — | Salt-Generierung |
| ja, aber ununterscheidbar | `ValidateSaltFilter.java:70-71` | DEBUG (`isDebugEnabled()`-Guard) | Ziel-URL (`getServletPath()`) | Fehlschlag — **sowohl fehlender als auch falscher/fremder Salt** |
| ja | `ValidateSaltFilter.java:78-79` | DEBUG (`isDebugEnabled()`-Guard) | Salt-Wert selbst | Erfolg |

`ValidateSaltFilter.java:69` prüft in einer einzigen Bedingung `salt == null || !Objects.equals(saltCache.get(salt), userId)` — **fehlender Salt und ein einem anderen Nutzer gehörender Salt erzeugen exakt dieselbe Log-Meldung** ("Valid salt value not found on POST to URL : ...") und dieselbe `ServletException("Security Violation")` (Zeile 73). Bestätigt durch `ValidateSaltFilterTest.java`, das beide Szenarien als separate Testfälle führt (`invalidSalt` → `saltCache.get()` liefert `null`; `differentUserId` → Salt existiert, gehört aber einem anderen Nutzer), beide mit identisch erwartetem Verhalten. Der Erfolgsfall (Zeile 78-79) loggt sogar den Salt-Wert selbst mit — unkritisch, da der Salt direkt danach aus dem Cache entfernt wird (Single-Use), aber dennoch ein Wert, der in einem Diagnose-Log normalerweise nicht auftauchen sollte. **Beide Fälle: DEBUG, in Produktion nicht sichtbar.** Keine Aktor-Identität (userId ist im Scope, aber nicht in der Meldung), keine IP-Adresse.

### 3.11 IP-Sperrliste — **teilweise, gemischt DEBUG/INFO/ERROR**

| Protokolliert | Klasse:Zeile | Level | Kontextfelder | Pfad |
|---|---|---|---|---|
| ja | `IPBanList.java:121` (`addBannedIp`) | DEBUG | IP-Adresse | Erfolg (Sperre gesetzt) |
| ja | `IPBanList.java:123` (`addBannedIp`) | **ERROR** | — (IP im Scope, nicht in Meldung) | Fehlschlag (Datei nicht schreibbar) |
| ja | `IPBanList.java:164` (`loadBannedIps`) | **INFO** | Anzahl gesperrter IPs (keine einzelnen IPs) | Erfolg (Neuladen der Liste) |
| ja | `IPBanList.java:166` (`loadBannedIps`) | **ERROR** | — | Fehlschlag (Datei nicht lesbar) |
| ja | `IPBanFilter.java:48` (`init`) | **INFO** | — | Start |
| ja | `IPBanFilter.java:61` | DEBUG | IP-Adresse | Fehlschlag (Zugriff durch bestehende Sperre abgelehnt) |

**Herkunft und Pflege der Liste:** Datei unter dem Pfad aus `WebloggerConfig.getProperty("ipbanlist.file")`, automatisch neu geladen bei Änderung des Zeitstempels (`ModifiedFile.hasChanged()`, `IPBanList.java:134-140`). Es existiert **keine Admin-UI** zum manuellen Pflegen der Liste im untersuchten Code. Der einzige automatische Schreibzugriff läuft über `CommentServlet.java:187` (`IPBanList.getInstance().addBannedIp(request.getRemoteAddr())`), ausgelöst durch die Throttle-basierte Abuse-Erkennung (`CommentServlet.java:183-188`: `commentThrottle.processHit(ip)` → bei Überschreitung `log.debug("ABUSIVE "+ip)`, Zeile 186, direkt gefolgt vom Ban-Aufruf). `GenericThrottle.java` (die zugrundeliegende Rate-Limiting-Logik) loggt ausschließlich auf DEBUG (Zeilen 95, 100, 110, 118, 149, 154 — HIT/EXPIRED/STATUS/NEW).

**Konsequenz:** Der einzige INFO-sichtbare *Erfolgs*-Log im gesamten Inventar außerhalb reiner Start-Meldungen ist `IPBanList.java:164` — aber er berichtet nur eine Zählung nach dem Neuladen, nicht welche IP wann und warum gesperrt wurde. Die komplette automatisierte Entscheidungskette — Throttle-Hit → als "ABUSIVE" erkannt → IP gesperrt — läuft vollständig auf DEBUG und ist damit in Produktion unsichtbar, obwohl sie ohne menschliche Aufsicht eine dauerhafte Zugriffssperre gegen eine IP-Adresse verhängt. Der abgelehnte Zugriff durch eine *bestehende* Sperre (`IPBanFilter.java:61`) ist ebenfalls nur DEBUG.

### 3.12 Kommentar-Moderation und CommentAuthenticator — **nein, für die eigentlichen Entscheidungen**

| Protokolliert | Klasse:Zeile | Level | Kontextfelder | Pfad |
|---|---|---|---|---|
| ja (Start) | `CommentServlet.java:91,135,137` (`init`) | INFO | — | Start (Servlet-Init, Throttle-Konfiguration) |
| ja | `CommentServlet.java:299` | DEBUG | — | Fehlschlag (Comment-Authenticator-Prüfung negativ) |
| ja | `CommentServlet.java:314` | DEBUG | Validierungs-Score (Zahl) | neutral (Spam-Score-Berechnung) |
| ja | `CommentServlet.java:331` | DEBUG | — | Fehlschlag (als Spam markiert) |
| nein | `MathCommentAuthenticator.java:85-112` (`authenticate`, **Default-Authenticator**) | — | — | Erfolg (98) und erwarteter Fehlschlag (falsche Antwort/ungültige Eingabe, 103-104 bewusst ignoriert) |
| ja, aber nicht Default | `LdapCommentAuthenticator.java:134` | **INFO** | Username (`ldapUser`) | Erfolg |
| ja | `CommentValidationManager.java:68` | DEBUG | Name des aufgerufenen Validators | neutral (Aufruf, nicht Ergebnis) |
| nein | `GlobalCommentManagement.java:289` (`update`, Admin markiert Spam) | DEBUG | Comment-ID (**kein Admin-Username**) | Erfolg (Admin-Entscheidung) |
| nein | `GlobalCommentManagement.java:298` (`update`, Admin markiert Disapproved) | DEBUG | Comment-ID (**kein Admin-Username**) | Erfolg (Admin-Entscheidung) |
| ja | `GlobalCommentManagement.java:236,321` | ERROR | — | Fehlschlag (generische Exception bei Bulk-Delete/Update) |

**Default-Authenticator ist `MathCommentAuthenticator`** (`roller.properties:171`, nicht `DefaultCommentAuthenticator`, das nie aktiv ist — dessen `authenticate()` gibt ohnehin immer `true` zurück und wird nur verwendet, wenn die Reflection-Instanziierung des konfigurierten Authenticators fehlschlägt). Die tatsächliche Prüfung in `MathCommentAuthenticator.authenticate()` (Zeilen 85-112) hat **kein einziges Log-Statement auf dem regulären Prüfpfad**: weder beim Erfolg (Zeile 98, richtige Antwort) noch beim erwarteten Fehlschlag (falsche Antwort — fällt einfach zu `return false` durch) noch bei ungültiger Eingabe (`NumberFormatException` wird bei Zeile 103-104 bewusst und kommentiert ignoriert: *"someone is just really bad at math"*). Nur eine echte unerwartete Exception wird bei Zeile 107 geloggt (ERROR, sichtbar) — das ist kein Fehlschlag der Prüfung im Sinne der Kategorie, sondern ein Programmfehler. Der einzige Hinweis auf einen fehlgeschlagenen Authenticator-Check kommt eine Ebene höher, generisch und auf DEBUG (`CommentServlet.java:299`).

`LdapCommentAuthenticator.java:134` ist der einzige Fall im **gesamten** Inventar, in dem ein Authentifizierungserfolg mit Aktor-Identität bei INFO (also produktionssichtbar) protokolliert wird — dieser Authenticator ist jedoch nicht die Standardkonfiguration und muss von einem Betreiber explizit über `comment.authenticator.classname` aktiviert werden.

Admin-seitige Moderationsentscheidungen (`GlobalCommentManagement.update()`, Spam/Disapprove-Markierung einzelner Kommentare) sind DEBUG und enthalten **nicht einmal bei aktivem DEBUG-Level den Benutzernamen des handelnden Administrators** — nur die Comment-ID wird mitgeführt.

---

## 4. Vergleich zu Teedy — zwei Wege in dieselbe Lücke

| | Teedy | Roller |
|---|---|---|
| Sicherheitsrelevante Ereignisse (Login, Logout, Zugriff verweigert, Session) | nicht protokolliert | nicht protokolliert oder nur auf DEBUG (unterhalb des aktiven INFO-Levels); eine einzelne WARN-Ausnahme (OpenID-Login-Fehlschlag) |
| Datenänderungen — CRUD (Nutzer, Rollen/Gruppen) | in `T_AUDIT_LOG` protokolliert | **nicht protokolliert** — `JPAUserManagerImpl.addUser()`/`removeUser()`/`grantRole()`/`revokeRole()` enthalten keine einzige Log-Anweisung, auch nicht auf DEBUG-Niveau |
| Ursache | Audit-Log ist an Loggable-Entitäten gebunden; ein Fehlschlag (z. B. abgelehnter Zugriff) erzeugt keine Entität und wird dadurch strukturell nie erfasst | Logging-Infrastruktur (Commons-Logging + Log4j2) ist vorhanden und wird für Diagnosezwecke genutzt, steht aber in den sicherheitsrelevanten Kategorien entweder unterhalb des aktiven Levels oder fehlt in den CRUD-Methoden vollständig |

Für die CRUD-Kategorien schneidet Roller damit **schlechter** ab als Teedy: Teedy protokolliert Datenänderungen strukturell (auch wenn Fehlschläge unsichtbar bleiben), Roller protokolliert sie in den hier untersuchten Kern-Methoden überhaupt nicht — unabhängig vom Log-Level.

**Ergänzung aus 3.10-3.12:** Die einzige tatsächlich INFO-sichtbare *Erfolgs*-Meldung zu einer Datenänderung im gesamten Inventar ist `IPBanList.java:164` (`loadBannedIps`, Kategorie 11) — sie berichtet aber nur eine Zählung nach Neuladen der Sperrliste, nicht die einzelne Sperraktion. Die einzige INFO-sichtbare Auth-Erfolgsmeldung mit Aktor-Identität ist `LdapCommentAuthenticator.java:134` (Kategorie 12) — ein optionaler, nicht standardmäßig aktiver Mechanismus. Beide Ausnahmen bestätigen das Muster, statt es zu widerlegen: sichtbares Erfolgs-Logging existiert nur zufällig verstreut, nie als bewusste Audit-Entscheidung für eine der neun ursprünglichen oder drei ergänzten Kategorien.

---

## 5. Lücken

1. **Level-Diskrepanz (strukturell):** Die ausgelieferte Standardkonfiguration (durch WAR-Inspektion belegt) protokolliert nichts unterhalb INFO. Praktisch alle vorhandenen `log.debug`-Aufrufe in sicherheitsrelevantem Code sind damit in der Standardauslieferung wirkungslos. Ein Betreiber kann dies über `-Droller.custom.config`/`-Dlog4j.configurationFile` ändern (siehe Abschnitt 1); ohne diesen expliziten Schritt bleibt die Anwendung blind.
2. **Fehlende Event-Konsumption (strukturell):** Kein Spring-Security-`ApplicationListener`, kein `AuthenticationEventPublisher`, kein `HttpSessionEventPublisher` (vollständige Suchbegriffsliste in Abschnitt 2).
3. **Fehlendes Logging unabhängig vom Level (kategorial, nicht durch Konfiguration behebbar):** Passwortänderung/-Reset (3.6), Rollen-/Berechtigungsänderung (3.7), Benutzeranlage/-deaktivierung/-löschung (3.8) und OAuth-Token-Vergabe/-Autorisierung (3.9) enthalten in den zentralen Methoden **keine einzige** Log-Anweisung — auch ein angehobenes Log-Level würde hier nichts sichtbar machen, weil nichts geschrieben wird.
4. **Inkonsistente Diagnose-Logs, wo vorhanden:** ausschließlich Commons-Logging (kein SLF4J-Parameter-Binding), generische Meldungstexte (`"ERROR in action"`, `"error checking OpenID URL"`) ohne Unterscheidung nach Operation, identischer Meldungstext bei mehreren Methoden (`JPAOAuthManagerImpl.getAccessorByKey`/`getAccessorByToken`), Aktor-Identität in den meisten Catch-Block-Meldungen nicht enthalten. Keine Korrelations-ID irgendwo im Code.
5. **Reale Ausnahme (dokumentationswürdig, nicht zu übersehen):** `RollerUserDetailsService.java:50` (WARN, OpenID-Unknown-User) ist produktionssichtbar, deterministisch und trägt Aktor-Kontext — die einzige Kategorie/Teilmenge, in der Remove-and-Regenerate ohne Konfigurationsänderung anwendbar bleibt (Details: 3.2).
6. **CSRF-Salt-Validierung unterscheidet nicht nach Fehlerursache (3.10):** Fehlender und falscher/fremder Salt erzeugen identische Log-Meldung und identische Exception — selbst bei aktivem DEBUG-Level wäre forensisch nicht unterscheidbar, ob ein Formular ohne Salt oder mit dem Salt eines anderen Nutzers abgesendet wurde.
7. **Automatisierte, unbeaufsichtigte Sicherheitsaktion vollständig auf DEBUG (3.11):** Die IP-Sperr-Pipeline (Throttle-Hit → "ABUSIVE" → Sperre gesetzt) verhängt ohne menschliche Prüfung eine dauerhafte Zugriffssperre und ist dabei end-to-end unsichtbar in Produktion. Die einzige sichtbare (INFO-)Meldung in diesem Bereich ist ein reiner Zähler beim Neuladen der Liste, keine Einzelfall-Dokumentation.
8. **Comment-Authenticator-Fehlschlag fehlt unter der Standardkonfiguration bereits auf Code-Ebene (3.12):** Der ausgelieferte Default-Authenticator (`MathCommentAuthenticator`) protokolliert weder Erfolg noch den erwarteten Fehlschlag der Prüfung selbst — nicht einmal auf DEBUG. Der einzige Hinweis liegt eine Ebene höher und generisch in `CommentServlet.java:299` (DEBUG). Admin-Moderationsentscheidungen (Spam/Disapprove) dokumentieren zudem nie den handelnden Administrator, selbst wenn DEBUG aktiviert wäre.

**Gesamtfazit (mit der in Abschnitt 1 genannten Einschränkung auf die ausgelieferte Standardkonfiguration):** Roller ist in dieser Konfiguration für die untersuchten Auth-/Autz-/Session-Kategorien praktisch so blind wie Teedy, erreicht dies aber auf einem anderen Weg — nicht durch strukturelle Kopplung des Audit-Mechanismus an erfolgreiche Persistenzoperationen (Teedy), sondern durch eine Kombination aus zu niedrigem aktivem Log-Level und, in den CRUD- sowie OAuth-Kategorien, vollständig fehlendem Logging unabhängig vom Level.

---

## 6. Verifikationsprotokoll

Automatisiertes Prüfskript (`sed -n '<Zeile>p' <Datei>` gegen erwartete Teilzeichenkette) gegen `~/repos/roller_SecLogBench` bei Commit `395cfa30a7b274f8540424d11404c3e7433243f8`:

- Geprüfte Zitate: 71 (Logger-Deklarationen, alle Log-Statements, zentrale Methodensignaturen/-aufrufe in allen in diesem Dokument genannten Dateien, Log4j2-Logger-Zeilen, security.xml/web.xml-Ankerzeilen)
- Erster Durchlauf: 63 bestanden, 8 fehlgeschlagen
- Nachprüfung der 8 Abweichungen: alle 8 waren Fehler im Prüfskript selbst (falsch paraphrasierte erwartete Zeichenkette bei `UserEdit.java:291`; falsche Datei-Referenz bei einer versehentlich doppelt verwendeten Zeile 97; Off-by-one auf die öffnende `<listener>`- statt die `<listener-class>`-Zeile bei zwei `web.xml`-Einträgen; vier geratene statt gelesene Zeilennummern in `log4j2.xml`)
- Nach Korrektur der Prüf-Erwartungen: alle 8 bestätigt korrekt am Ziel-Commit
- **Endergebnis: 71/71 Zeilenzitate stimmen mit dem Quelltext am Ziel-Commit überein.**

Zusätzlich manuell voll gegengelesen (nicht nur zeilenweise, sondern als komplette Datei, wegen bestätigter Versionsdrift): `JPAOAuthManagerImpl.java`, `AuthorizationServlet.java`, `web.xml`.

**Nachtrag (Kategorien 3.10-3.12):** 40 zusätzliche Zeilenzitate (`LoadSaltFilter.java`, `ValidateSaltFilter.java`, `IPBanList.java`, `IPBanFilter.java`, `CommentServlet.java`, `CommentAuthenticatorServlet.java`, `GlobalCommentManagement.java`, `CommentValidationManager.java`, `MathCommentAuthenticator.java`, `LdapCommentAuthenticator.java`, `DefaultCommentAuthenticator.java`, `GenericThrottle.java`, `roller.properties`) mit demselben Skript-Ansatz geprüft — **40/40 im ersten Durchlauf bestanden**, keine Korrektur nötig.

**Gesamtstand:** 111/111 Zeilenzitate verifiziert (71 aus der Erstlieferung + 40 aus dem Nachtrag), 0 offene Abweichungen.
