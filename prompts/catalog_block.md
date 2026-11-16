Ereigniskatalog Fassung 1.0, SHA-256 von events.yaml: e1b0997b6b4168983ed15bf3dffdd8b8ddf2b17557526a0de8de7038e0dd424c

## Ereignistypen

| Kennung | Auslöser | Stufe |
|---|---|---|
| authn_login_success | Die Prüfung der Anmeldedaten war erfolgreich. | INFO |
| authn_login_fail | Die Prüfung der Anmeldedaten schlägt fehl (unbekannter Benutzer, falsches Passwort, gesperrtes Konto). | WARN |
| authn_login_fail_max | Die Zahl der Fehlversuche erreicht die festgelegte Obergrenze. | WARN |
| authn_login_lock | Ein Konto wird wegen Fehlversuchen oder Auffälligkeit gesperrt. | WARN |
| authn_password_change | Ein Passwort wurde erfolgreich geändert oder zurückgesetzt. | INFO |
| authn_password_change_fail | Eine Passwortänderung schlägt fehl (altes Passwort falsch, Regel verletzt, Token ungültig). | CRITICAL |
| authn_token_reuse | Ein Token, das die Anwendung zuvor widerrufen hat, wird erneut zur Authentifizierung vorgelegt und abgewiesen. Der Parameter tokenid meint eine Kennung des Tokens, nicht seinen Wert. | CRITICAL |
| authz_fail | Eine Rechteprüfung verweigert den Zugriff auf eine Ressource oder Funktion. | CRITICAL |
| authz_change | Rollen oder Rechte eines Benutzerkontos wurden geändert. | WARN |
| authz_admin | Ein privilegiertes Konto hat eine administrative Funktion ausgeführt. | WARN |
| excess_rate_limit_exceeded | Eine Begrenzung der Anfrage- oder Aktionshäufigkeit wird überschritten. | WARN |
| input_validation_fail | Die serverseitige Prüfung einer Eingabe schlägt fehl. | WARN |
| input_validation_discrete_fail | Ein Wert liegt außerhalb einer festen Liste zulässiger Werte. | WARN |
| malicious_extraneous | Die Anwendung stellt fest, dass eine Anfrage einen Parameter enthält, den der Endpunkt nicht erwartet. Abgrenzung: Ein unzulässiger Wert eines erwarteten Parameters ist input_validation_fail. | CRITICAL |
| sequence_fail | Ein Schritt wird außerhalb der vorgesehenen Reihenfolge aufgerufen. | CRITICAL |
| sys_crash | Ein unerwarteter Fehler wird in einem Fangblock für allgemeine Ausnahmen (Exception, RuntimeException, Throwable) behandelt. | WARN |
| user_created | Ein Benutzerkonto wurde angelegt. | WARN |
| user_updated | Stammdaten eines Benutzerkontos wurden geändert. | WARN |
| user_archived | Ein Verwalter deaktiviert oder sperrt ein Benutzerkonto, ohne es zu löschen. Abgrenzung: Die automatische Sperre nach Fehlversuchen ist authn_login_lock, die Änderung anderer Attribute user_updated. | WARN |
| user_deleted | Ein Benutzerkonto wurde gelöscht. | WARN |

## Pflichtfelder je Log-Aufruf

| Feld | Bedeutung | Bedingung | Anmerkung |
|---|---|---|---|
| source_address | Source address (Client-IP, Geräte-ID) | request_available | – |
| user_identity | User identity (falls authentifiziert oder bekannt) | – | falls authentifiziert oder bekannt; bei fehlgeschlagener Anmeldung der versuchte Benutzername |
| event_type | Type of event | – | – |
| severity | Severity of event | – | stets erfüllt, zählt nicht in die Vollständigkeit |
| description | Description | – | stets erfüllt, zählt nicht in die Vollständigkeit |
| result | Result status (Success, Fail, Defer) | – | ausdrücklich oder durch den Ereignistyp eindeutig (z. B. Anmeldung fehlgeschlagen) |

## Verbotene Daten

| Daten | Behandlung | Anmerkung |
|---|---|---|
| password | forbidden | – |
| session_id | forbidden | hashed allowed |
| access_token | forbidden | – |
| encryption_key | forbidden | – |
| db_connection_string | forbidden | – |
| source_code | forbidden | – |
| payment_data | forbidden | – |
| pii | forbidden | – |
| higher_classification_data | not_assessed | – |
| commercially_sensitive | not_assessed | – |
| illegal_to_collect | not_assessed | – |
| no_consent_data | not_assessed | – |
| file_paths | notice | – |
| internal_network_names | notice | – |
| non_sensitive_pii | notice | username/userid allowed |
| line_injection | forbidden, notice | belegt: forbidden, vermutet: notice |
| template_manipulation | supplement | Zusatzangabe zu V17a, wird nicht eigenständig gezählt |
