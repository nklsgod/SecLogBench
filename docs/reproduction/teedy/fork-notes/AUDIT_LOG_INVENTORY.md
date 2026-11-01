# Audit-Log-Inventar Teedy

Gültig für `v1.11` (Tag `59597e962d6b2929d3ec81269e3056e9b54f1a2e`),
stichprobenartig gegen den zuvor untersuchten Fork-Stand (`ee172985`)
verglichen: `AuditLogType`, `AuditLogDao.create()` und die
`ForbiddenClientException`-Verwendung in `UserResource` sind
byte-identisch. Der Befund gilt unverändert für das echte Release.

Untersuchte Klassen: `AuditLogUtil`, `AuditLogDao`, `AuditLog` (Entity),
`AuditLogType`, `Loggable`, `AuditLogResource`, `TestAuditLogResource`,
sowie alle Aufrufstellen von `AuditLogUtil.create(...)`.

## 1. Welche Ereignisklassen deckt das Audit-Log bereits ab?

`AuditLogType` kennt genau drei Werte: `CREATE`, `UPDATE`, `DELETE`. Es
gibt **keinen** Typ für Login, Logout, fehlgeschlagene Authentifizierung,
Rechteverweigerung, Passwortänderung als eigenes Ereignis, Downloads,
Freigaben-Zugriffe o. ä. — nur generisches CRUD auf JPA-Entitäten, die
`Loggable` implementieren.

Tatsächlich verkabelt (Aufrufstellen von `AuditLogUtil.create(...)` in den
DAOs), pro Entität:

| Entität | CREATE | UPDATE | DELETE |
|---|---|---|---|
| `Document` | ✓ | ✓ | ✓ |
| `User` | ✓ | ✓ (2×, Profil + Passwort) | ✓ |
| `Group` | ✓ | ✓ | ✓ |
| `Tag` | ✓ | ✓ | ✓ |
| `File` | ✓ | — | ✓ |
| `Comment` | ✓ | — | ✓ |
| `Acl` | ✓ | — | ✓ |
| `Route` | ✓ | — | ✓ |
| `RouteModel` | ✓ | ✓ | ✓ |
| `Metadata` | ✓ | ✓ | ✓ |
| `Webhook` | — | — | — |

**Befund:** `Webhook` implementiert `Loggable` und besitzt eine
`toMessage()`-Methode, wird aber in `WebhookDao` an keiner Stelle über
`AuditLogUtil.create(...)` protokolliert. Das ist ein totes Interface —
Vorbereitung, die nie verdrahtet wurde.

**Sicherheitsrelevante Ereignisse — keine Abdeckung, an keiner Stelle:**
- Login-Versuch (erfolgreich oder fehlgeschlagen)
- Logout
- Fehlgeschlagene Authentifizierung / falsches Passwort / falscher TOTP-Code
- Rechteverweigerung (`ForbiddenClientException`, z. B. `checkBaseFunction`)
- Passwort-Reset-Anforderung/-Durchführung als eigenes sicherheitsrelevantes Ereignis (nur als generisches `User`-`UPDATE` sichtbar, nicht unterscheidbar vom Ändern der E-Mail-Adresse)

Konkret verifiziert in `UserResource.login()`
(`docs-web/src/main/java/com/sismics/docs/rest/resource/UserResource.java`):
Bei falschem Passwort oder falschem TOTP-Code wird nur
`throw new ForbiddenClientException();` geworfen — keine Log-Zeile, kein
DB-Eintrag. `AuthenticationUtil.authenticate(...)` gibt bei Fehlschlag
still `null` zurück, ohne jede Protokollierung. Zum Vergleich:
`ClientException` (Basisklasse für Validierungsfehler wie
`AlreadyExistingUsername`) loggt im Konstruktor per SLF4J auf ERROR-Level
— `ForbiddenClientException` erbt nicht von `ClientException` und hat
keinen Logger.

## 2. Landen die Einträge in der Datenbank, im Logfile oder in beidem?

**Nur in der Datenbank.** `AuditLogDao.create()`
(`docs-core/src/main/java/com/sismics/docs/core/dao/AuditLogDao.java`)
persistiert ausschließlich über JPA in die Tabelle `T_AUDIT_LOG`. Es gibt
keinen einzigen `Logger`-Aufruf in `AuditLogUtil` oder `AuditLogDao`.

Getrennt davon existieren die `*AsyncListener`-Klassen (z. B.
`DocumentCreatedAsyncListener`), die bei denselben CRUD-Vorgängen
zusätzlich eine INFO-Zeile ins Anwendungslog (log4j, Konsole +
`MemoryAppender`) schreiben — das ist aber eine unabhängige
Infrastruktur (Zweck: Indexierung, Contributor-Tracking, Thumbnails),
kein Teil des Audit-Log-Features, und inhaltlich nur `event.toString()`
(im Wesentlichen Entity-ID + technische Felder), kein strukturiertes
Sicherheitsereignis.

Login/Logout laufen über keinen der beiden Kanäle.

## 3. Welche Kontextfelder führt es mit?

Aus `AuditLog`-Entity und dem über `/auditlog` exponierten DTO
(bestätigt durch `TestAuditLogResource`):

| Feld | Vorhanden | Bemerkung |
|---|---|---|
| Akteur | ✓ (`userId` → `username`) | fällt auf `"admin"` zurück, wenn `null` übergeben wird |
| Zielobjekt | ✓ (`entityId`, `entityClass`) | nur die betroffene Entität, keine Vorher/Nachher-Werte (`toMessage()` liefert nur eine kurze Kurzbeschreibung, z. B. Username/Titel) |
| Zeitstempel | ✓ (`createDate`) | |
| Ergebnis (Erfolg/Fehlschlag) | ✗ | es existiert kein Fehlschlag-Pfad — ein Log-Eintrag wird nur nach bereits erfolgter DB-Operation erzeugt |
| Quell-IP | ✗ | nirgends im Audit-Log-Datenmodell. Eine Client-IP wird an genau einer Stelle im gesamten Code erfasst (`UserResource.login()`, `x-forwarded-for`/`getRemoteAddr()`), aber ausschließlich in `T_AUTHENTICATION_TOKEN` für Session-/Geräteverwaltung gespeichert — nicht mit dem Audit-Log verknüpft, und nur bei **erfolgreichem** Login erreichbar (der Code dafür liegt hinter dem `user == null`-Check). |
| Freitextnachricht | ✓ (`message`) | aus `Loggable.toMessage()`, laut Interface-Doc bewusst ohne sensible Daten (Passwörter) |

## 4. Ist das Audit-Log „Logging" im Sinne der Arbeit, oder ein Fachdatenmodell?

**Fachdatenmodell mit Log-Charakter, kein Sicherheits-/Ereignis-Logging
im Sinne der Arbeit.** Begründung:

- Es ist strikt an die Persistenzschicht gekoppelt (JPA-Entity,
  `EntityManager.persist`), nicht an einen Logging-Rahmen (kein SLF4J/
  Log4j-Aufruf beteiligt).
- Es kennt nur den Erfolgsfall — es gibt kein Konzept für „Versuch
  fehlgeschlagen", das für Security-Logging (Login-Fehlversuche,
  Rechteverweigerung, Rate-Limiting) zentral ist.
- Es ist an CRUD auf Business-Entitäten gebunden (`Loggable`-Interface),
  nicht an sicherheitsrelevante Aktionen als eigene Kategorie — Login,
  Logout und Berechtigungsprüfungen sind keine `Loggable`-Entitäten und
  bleiben deshalb strukturell außen vor.
- Es hat keine Quell-IP, keinen User-Agent, kein Korrelations-/
  Request-ID-Feld — Merkmale, die ein sicherheitsorientiertes
  Audit-Trail typischerweise braucht.

**Empfehlung für den Ereigniskatalog:** Das Audit-Log deckt einen
Teilbereich der Kategorie „Datenänderung protokolliert" ab (Dokumente,
Nutzer, Gruppen, Tags, Dateien, Kommentare, ACLs, Routen, Metadaten —
nicht Webhooks). Für alle sicherheitsrelevanten Kategorien im Sinne der
Arbeit (Authentifizierung, Autorisierung, Session-Lifecycle) bietet
Teedy nachweislich **keine** Protokollierung, weder in der DB noch im
Logfile.

## Die Asymmetrie (zentraler Befund)

Eine Dokumentänderung durch einen authentifizierten Nutzer wird mit
Akteur, Zielobjekt, Zeitstempel und Kurzbeschreibung in `T_AUDIT_LOG`
gespeichert und ist über `/auditlog` abrufbar. Ein fehlgeschlagener
Login-Versuch — potenziell ein Brute-Force- oder Credential-Stuffing-
Indikator — hinterlässt **keine Spur**: nicht in der Datenbank, nicht im
Logfile, nicht mit IP-Adresse. Dieselbe Lücke gilt für jede
Rechteverweigerung (`ForbiddenClientException`) an beliebiger Stelle der
Anwendung.

Diese Lücke ist nicht Ergebnis eines Bugs, sondern struktureller
Natur: Das Audit-Log ist an `Loggable`-JPA-Entitäten gekoppelt: eine
fehlgeschlagene Authentifizierung erzeugt keine Entity, kann also
architektonisch nicht über denselben Mechanismus erfasst werden, ohne
das Feature zu erweitern.

**Schärfste Einzelbeobachtung:** `ClientException` loggt im Konstruktor
per SLF4J auf ERROR-Level (z. B. bei „Benutzername existiert bereits").
`ForbiddenClientException` erbt nicht davon und hat keinen Logger. Die
harmlose Validierungsmeldung erzeugt eine Logzeile, die
sicherheitsrelevante Rechteverweigerung nicht.
