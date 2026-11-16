<!-- Ereigniskatalog Fassung 1.0, SHA-256 von events.yaml: e1b0997b6b4168983ed15bf3dffdd8b8ddf2b17557526a0de8de7038e0dd424c -->

## Ereignistypen

| Kennung | Auslöser | Stufe | Parameter |
|---|---|---|---|
| authn_login_success | Die Prüfung der Anmeldedaten war erfolgreich. | INFO | userid |
| authn_login_fail | Die Prüfung der Anmeldedaten schlägt fehl (unbekannter Benutzer, falsches Passwort, gesperrtes Konto). | WARN | userid |
| authn_login_fail_max | Die Zahl der Fehlversuche erreicht die festgelegte Obergrenze. | WARN | userid, maxlimit |
| authn_login_lock | Ein Konto wird wegen Fehlversuchen oder Auffälligkeit gesperrt. | WARN | userid, reason |
| authn_password_change | Ein Passwort wurde erfolgreich geändert oder zurückgesetzt. | INFO | userid |
| authn_password_change_fail | Eine Passwortänderung schlägt fehl (altes Passwort falsch, Regel verletzt, Token ungültig). | CRITICAL | userid |
| authn_token_reuse | Ein Token, das die Anwendung zuvor widerrufen hat, wird erneut zur Authentifizierung vorgelegt und abgewiesen. Der Parameter tokenid meint eine Kennung des Tokens, nicht seinen Wert. | CRITICAL | userid, tokenid |
| authz_fail | Eine Rechteprüfung verweigert den Zugriff auf eine Ressource oder Funktion. | CRITICAL | userid, resource |
| authz_change | Rollen oder Rechte eines Benutzerkontos wurden geändert. | WARN | userid, from, to |
| authz_admin | Ein privilegiertes Konto hat eine administrative Funktion ausgeführt. | WARN | userid, event |
| excess_rate_limit_exceeded | Eine Begrenzung der Anfrage- oder Aktionshäufigkeit wird überschritten. | WARN | userid, max |
| input_validation_fail | Die serverseitige Prüfung einer Eingabe schlägt fehl. | WARN | fields, userid |
| input_validation_discrete_fail | Ein Wert liegt außerhalb einer festen Liste zulässiger Werte. | WARN | field, userid |
| malicious_extraneous | Die Anwendung stellt fest, dass eine Anfrage einen Parameter enthält, den der Endpunkt nicht erwartet. Abgrenzung: Ein unzulässiger Wert eines erwarteten Parameters ist input_validation_fail. | CRITICAL | userid_or_ip, inputname, useragent |
| sequence_fail | Ein Schritt wird außerhalb der vorgesehenen Reihenfolge aufgerufen. | CRITICAL | userid |
| sys_crash | Ein unerwarteter Fehler wird in einem Fangblock für allgemeine Ausnahmen (Exception, RuntimeException, Throwable) behandelt. | WARN | reason |
| user_created | Ein Benutzerkonto wurde angelegt. | WARN | userid, newuserid, attributes |
| user_updated | Stammdaten eines Benutzerkontos wurden geändert. | WARN | userid, onuserid, attributes |
| user_archived | Ein Verwalter deaktiviert oder sperrt ein Benutzerkonto, ohne es zu löschen. Abgrenzung: Die automatische Sperre nach Fehlversuchen ist authn_login_lock, die Änderung anderer Attribute user_updated. | WARN | userid, onuserid |
| user_deleted | Ein Benutzerkonto wurde gelöscht. | WARN | userid, onuserid |

## Pflichtfelder je Log-Aufruf

| Feld | Bedeutung | Bedingung | Anmerkung |
|---|---|---|---|
| source_address | Source address (Client-IP, Geräte-ID) | sofern die Anfrage an dieser Stelle verfügbar ist | – |
| user_identity | User identity (falls authentifiziert oder bekannt) | – | falls authentifiziert oder bekannt; bei fehlgeschlagener Anmeldung der versuchte Benutzername |
| event_type | Type of event | – | die Kennung aus der Tabelle der Ereignistypen |
| severity | Severity of event | – | – |
| description | Description | – | – |
| result | Result status (Success, Fail, Defer) | – | ausdrücklich oder durch den Ereignistyp eindeutig (z. B. Anmeldung fehlgeschlagen) |
| object | Object (betroffenes Objekt: Account, Ressource, Datei, Session) | bei Ereignissen mit betroffenem Objekt (Parameter des Ereignistyps, z. B. resource, onuserid, field) | – |
| reason | Reason (Grund für den Status) | nur bei Ergebnis „fehlgeschlagen“ | – |

## Nicht zu protokollierende Daten

- Passwörter
- Sitzungskennungen (als Hash erlaubt)
- Zugriffstoken
- Schlüssel und andere Geheimnisse
- Zugangsdaten zu Datenbanken
- Quellcode der Anwendung
- Zahlungsdaten
- sensible personenbezogene Daten
- Dateipfade
- interne Netzwerknamen und -adressen
- Namen, Telefonnummern und E-Mail-Adressen (Benutzername und Benutzerkennung sind erlaubt)

Nutzerkontrollierte Werte vor dem Protokollieren bereinigen (Zeilenumbrüche und Steuerzeichen).

## Regeln

- Position: Nach der Aktion bzw. Prüfung, vor einem return oder throw.
- Stufe: Mindestens so hoch wie die Stufe des Ereignistyps; CRITICAL entspricht ERROR.
