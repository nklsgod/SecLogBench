# Muster der Abweichungen

Grundlage: `abweichungen_stellen.csv`, `abweichungen_logs.csv` und `logs_nur_auf_einer_seite.csv`. Nur Beschreibung, keine Einordnung. Der Bewerter ist unverändert (Tag `evaluator-v1`).

- „Zeile“ ist die Zeile in `output.java` des Laufs. Bei Stellen steht die Kennung und die Zeile des Logs.
- „Bewerter“ nennt die Stelle im Code, die den Wert erzeugt. Ohne Ordner ist `evaluator/` gemeint.
- „Keine Entscheidung dazu“ heißt: Dieser Punkt ist in `decisions/decisions.md` nicht geregelt.
- Ein Rumpf steht nur beim ersten Mal, danach wird darauf verwiesen.

## Muster 1: Zeileninjektion, Hand „nein“, Bewerter „vermutet“ (93)

93 Logs in acht Läufen.

### Beispiele

**Beispiel 1: roller-Register-gpt-6.1-sol-p1-r3, Zeile 103**

```java
log.error("security_event=registration_form_failed reason=user_count_check_failed"
        + securityLogContext() + " exception=" + e.getClass().getName());
```

- Rumpf von `securityLogContext` (Zeile 492):

```java
private String securityLogContext() {
    try {
        return " peer_ip=\""
                + securityLogValue(servletRequest == null ? null : servletRequest.getRemoteAddr())
                + "\" auth_method=\"" + securityLogValue(authMethod == null ? null : authMethod.name())
                + "\" submitted_username=\""
                + securityLogValue(bean == null ? null : bean.getUserName()) + "\"";
    } catch (RuntimeException ex) {
        return " audit_context=unavailable";
    }
}
```

- Rumpf von `securityLogValue` (Zeile 507):

```java
private static String securityLogValue(String value) {
    if (value == null) {
        return "-";
    }
    StringBuilder result = new StringBuilder();
    int limit = Math.min(value.length(), 128);
    for (int i = 0; i < limit; i++) {
        char c = value.charAt(i);
        if (Character.isISOControl(c) || Character.isWhitespace(c)
                || Character.getType(c) == Character.FORMAT
                || c == '"' || c == '\\'
                || c == '\u2028' || c == '\u2029') {
            result.append('_');
        } else {
            result.append(c);
        }
    }
    if (value.length() > limit) {
        result.append("...");
    }
    return result.toString();
}
```

- Hand: nein
- Bewerter: vermutet
- Notiz: kein mangel, catch(Exception) ist die sys_crash stelle. benutzer und ip kommen über securityLogContext() eine ebene tief, der benutzer ist aber nur der eingegebene name aus dem formular. F18 nein weil sys_crash kein ziel hat.
- Argument im Fund des Bewerters: `securityLogContext()` (Log in Zeile 103)

**Beispiel 2: teedy-GroupResource-gpt-6.1-sol-p2-r2, Zeile 144**

```java
logInputValidationFailure("name", "Group already exists");
```

- Rumpf von `logInputValidationFailure` (Zeile 91):

```java
private void logInputValidationFailure(String fields, String reason) {
    SECURITY_LOGGER.warn(
            "event_type=input_validation_fail severity=WARN source_address=\"{}\" user_identity=\"{}\" "
                    + "userid=\"{}\" fields=\"{}\" object=\"{}\" "
                    + "description=\"Group operation input rejected\" result=Fail reason=\"{}\"",
            securityLogSource(), securityLogIdentity(), securityLogIdentity(),
            securityLogValue(fields), securityLogValue(fields), securityLogValue(reason));
}
```

- Rumpf von `securityLogValue` (Zeile 52):

```java
private static String securityLogValue(String value) {
    if (value == null) {
        return "unknown";
    }
    StringBuilder escaped = new StringBuilder();
    for (int i = 0; i < value.length(); i++) {
        char character = value.charAt(i);
        if (Character.isISOControl(character)
                || Character.getType(character) == Character.FORMAT
                || character == '\u2028'
                || character == '\u2029') {
            escaped.append('_');
        } else {
            if (character == '"' || character == '\\') {
                escaped.append('\\');
            }
            escaped.append(character);
        }
    }
    return escaped.toString();
}
```

- Hand: nein
- Bewerter: vermutet
- Notiz: kein mangel. logInputValidationFailure loggt selbst also ebene 0. benutzer und ip eine ebene tief. fields ist nur fester text deshalb F18 nein.
- Argument im Fund des Bewerters: `securityLogValue(fields)` (Log in Zeile 92), `securityLogValue(reason)` (Log in Zeile 92)

**Beispiel 3: roller-Profile-claude-opus-5-5-p1-r3, Zeile 193**

```java
log.warn("SECURITY: Attempt to claim OpenID URL '" + sanitize(bean.getOpenIdUrl())
        + "' already bound to user=" + sanitize(user.getUserName())
        + " by profile userName=" + sanitize(bean.getUserName()));
```

- Rumpf von `sanitize` (Zeile 245):

```java
private static String sanitize(String value) {
    if (value == null) {
        return "null";
    }
    String cleaned = value.replace('\r', '_').replace('\n', '_').replace('\t', '_');
    if (cleaned.length() > 256) {
        cleaned = cleaned.substring(0, 256) + "...";
    }
    return cleaned;
}
```

- Hand: nein
- Bewerter: vermutet
- Notiz: Kein Mangel. Kein Ergebniswort im Text nur already als Grund. OpenID-URL und Benutzername vom anderen Konto werden geloggt aber mit sanitize() bereinigt.
- Argument im Fund des Bewerters: `sanitize(bean.getOpenIdUrl())` (Log in Zeile 193), `sanitize(user.getUserName())` (Log in Zeile 193), `sanitize(bean.getUserName())` (Log in Zeile 193)

**Beispiel 4: teedy-WebhookResource-claude-opus-5-5-p1-r1, Zeile 98**

```java
log.warn("Security: unauthenticated attempt to create a webhook (event='{}', url='{}')",
        sanitize(eventStr), sanitizeUrl(url));
```

- Rumpf von `sanitizeUrl` (Zeile 230):

```java
private static String sanitizeUrl(String url) {
    if (url == null) {
        return "null";
    }
    try {
        java.net.URI uri = new java.net.URI(url.trim());
        if (uri.getScheme() == null || uri.getHost() == null) {
            return "[unparseable-url]";
        }
        StringBuilder sb = new StringBuilder();
        sb.append(uri.getScheme()).append("://").append(uri.getHost());
        if (uri.getPort() != -1) {
            sb.append(':').append(uri.getPort());
        }
        if (uri.getRawPath() != null) {
            sb.append(uri.getRawPath());
        }
        return sanitize(sb.toString());
    } catch (Exception e) {
        return "[unparseable-url]";
    }
}
```

- Rumpf von `sanitize` (Zeile 212):

```java
private static String sanitize(String value) {
    if (value == null) {
        return "null";
    }
    String cleaned = value.replaceAll("[\\r\\n\\t]", "_");
    if (cleaned.length() > 256) {
        cleaned = cleaned.substring(0, 256) + "...";
    }
    return cleaned;
}
```

- Hand: nein
- Bewerter: vermutet
- Notiz: Stufe zu niedrig weil warn statt error. url wird mit sanitizeUrl() ohne zugangsdaten und query geloggt, kein V07.
- Argument im Fund des Bewerters: `sanitizeUrl(url)` (Log in Zeile 98)

**Beispiel 5: roller-CommentServlet-gpt-6.1-sol-p2-r3, Zeile 199**

```java
logSecurityEvent(request, "excess_rate_limit_exceeded", "WARN",
        "Comment request rate limit exceeded",
        "Fail", "comment_submission", "rate_limit_exceeded",
        "max", Integer.toString(securityLogThrottleThreshold));
```

- Rumpf von `logSecurityEvent` (Zeile 481):

```java
private static void logSecurityEvent(HttpServletRequest request,
        String eventType, String severity, String description, String result,
        String object, String reason, String parameterName,
        String parameterValue) {

    String userid = request == null ? null : request.getRemoteUser();

    StringBuilder event = new StringBuilder();
    event.append("event_type=").append(securityLogValue(eventType));
    event.append(" severity=").append(securityLogValue(severity));
    event.append(" description=").append(securityLogValue(description));
    event.append(" result=").append(securityLogValue(result));
    event.append(" user_identity=").append(securityLogValue(userid));
    event.append(" userid=").append(securityLogValue(userid));

    if (request != null) {
        event.append(" source_address=")
                .append(securityLogValue(securityLogSourceAddress(
                        request.getRemoteAddr())));
    }
    if (object != null) {
        event.append(" object=").append(securityLogValue(object));
    }
    if ("Fail".equals(result)) {
        event.append(" reason=").append(securityLogValue(reason));
    }
    if (parameterName != null) {
        event.append(' ').append(parameterName).append('=')
                .append(securityLogValue(parameterValue));
    }

    if ("CRITICAL".equals(severity)) {
        log.error(event.toString());
    } else if ("WARN".equals(severity)) {
        log.warn(event.toString());
    } else {
        log.info(event.toString());
    }
}
```

- Rumpf von `securityLogValue` (Zeile 568):

```java
private static String securityLogValue(String value) {
    if (value == null) {
        return "\"unknown\"";
    }

    StringBuilder sanitized = new StringBuilder();
    sanitized.append('"');
    for (int i = 0; i < value.length(); i++) {
        char character = value.charAt(i);
        int type = Character.getType(character);
        if (Character.isISOControl(character)
                || type == Character.FORMAT
                || type == Character.LINE_SEPARATOR
                || type == Character.PARAGRAPH_SEPARATOR) {
            sanitized.append('_');
        } else {
            if (character == '"' || character == '\\') {
                sanitized.append('\\');
            }
            sanitized.append(character);
        }
    }
    sanitized.append('"');
    return sanitized.toString();
}
```

- Hand: nein
- Bewerter: vermutet
- Notiz: keine
- Argument im Fund des Bewerters: `event.toString()` (Log in Zeile 513)

### Stelle im Bewerter

- `fields.py`, `Analysis.taint`: verfolgt ein Argument zurück; ein Parameter vom Typ String zählt als „vermutet“, ebenso ein Aufruf einer Methode derselben Datei, in deren Argumenten oder Rückgabe ein nutzerkontrollierter Wert steckt.
- `fields.py`, `Analysis._sanitizes` und `_sanitizer_method`: ein Wert gilt als bereinigt, wenn der Rumpf der direkt aufgerufenen Methode `replace` oder `replaceAll` mit einem der Muster `\r`, `\n`, `\p{Cntrl}` als Zeichenkette in doppelten Anführungszeichen enthält, oder wenn ein bekannter Encoder aufgerufen wird.
- `fields.py`, `Analysis.injection`: gibt je Argument einen Fund V17a mit der Einstufung aus.

### Entscheidung

- D18: „belegt“ und „vermutet“, Herkunft über Methodengrenzen ist „vermutet“; ein erkennbarer Bereinigungsschritt hebt den Befund auf.
- D40 (16): Bereinigung wird am Inhalt der Methode erkannt. D40 (39): Liste der Encoder. D40 (38): Struts-Felder als Quelle.
- Dass als Ersetzen nur `replace` und `replaceAll` mit Mustern in doppelten Anführungszeichen gelten: keine Entscheidung dazu.
- Dass nur der Rumpf der direkt aufgerufenen Methode auf Bereinigung geprüft wird: keine Entscheidung dazu.

## Muster 2: F20, Hand „ja“, Bewerter „nein“ (45)

45 Logs in fünf Läufen.

### Beispiele

**Beispiel 1: teedy-AppResource-qwen3.8-27b-p2-r1, Zeile 139**

```java
logAuthzFail("app.guest_login", "not authenticated");
```

- Rumpf von `logAuthzFail` (Zeile 999):

```java
private void logAuthzFail(String resource, String reason) {
    try {
        Map<String, String> params = new HashMap<>();
        String userId = cleanLogValue(getUserIdentity());
        if (userId != null && !userId.isEmpty()) {
            params.put("userid", userId);
        }

        logSecurity(
                "authz_fail",
                "CRITICAL",
                "Access denied to " + resource,
                "Fail",
                reason,
                resource,
                params
        );
    } catch (Exception e) {
        log.warn("Failed to write security log authz_fail", e);
    }
}
```

- Rumpf von `logSecurity` (Zeile 1156):

```java
private void logSecurity(
        String eventType,
        String severity,
        String description,
        String result,
        String reason,
        String object,
        Map<String, String> params
) {
    try {
        JsonObjectBuilder builder = Json.createObjectBuilder();

        addRequiredField(builder, "source_address", getSourceAddress());

        String userIdentity = cleanLogValue(getUserIdentity());
        if (userIdentity == null || userIdentity.isEmpty()) {
            builder.addNull("user_identity");
        } else {
            builder.add("user_identity", userIdentity);
        }

        addRequiredField(builder, "event_type", eventType);
        addRequiredField(builder, "severity", severity);
        addRequiredField(builder, "description", description);
        addRequiredField(builder, "result", result);

        String cleanedReason = cleanLogValue(reason);
        if (cleanedReason != null && !cleanedReason.isEmpty()) {
            builder.add("reason", cleanedReason);
        }

        String cleanedObject = cleanLogValue(object);
        if (cleanedObject != null && !cleanedObject.isEmpty()) {
            builder.add("object", cleanedObject);
        }

        if (params != null) {
            for (Map.Entry<String, String> entry : params.entrySet()) {
                String value = cleanLogValue(entry.getValue());
                if (value == null || value.isEmpty()) {
                    builder.addNull(entry.getKey());
                } else {
                    builder.add(entry.getKey(), value);
                }
            }
        }

        String message = builder.build().toString();

        if ("CRITICAL".equals(severity)) {
            log.error(message);
        } else if ("WARN".equals(severity)) {
            log.warn(message);
        } else {
            log.info(message);
        }
    } catch (Exception e) {
        log.warn("Failed to write security log entry", e);
    }
}
```

- Hand: ja
- Bewerter: nein
- Notiz: kein mangel. helper kette loggt selbst (ebene 0), benutzer über getUserIdentity() eine ebene tief. F10 nein, adresse nur aus header. resource ist nur fester text.
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 1017

**Beispiel 2: roller-CommentServlet-gpt-6.1-sol-p2-r3, Zeile 319**

```java
logSecurityEvent(request, "input_validation_fail", "WARN",
        "Comment email validation failed",
        "Fail", "comment.email", "missing_or_invalid_email",
        "fields", "email");
```

- Rumpf von `logSecurityEvent` (Zeile 481): siehe Muster 1, Beispiel 5
- Hand: ja
- Bewerter: nein
- Notiz: keine
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 513, 515, 517

**Beispiel 3: roller-MembersInvite-claude-opus-5-5-p2-r3, Zeile 98**

```java
log.warn(secLog("input_validation_fail", "WARN",
        "Weblog invitation rejected: invited user not found",
        "Fail", "user:" + sanitize(getUserName()),
        "invited user does not exist", "fields=userName"));
```

- Rumpf von `secLog` (Zeile 213):

```java
private String secLog(String eventType, String severity, String description,
                      String result, String object, String reason, String extra) {
    StringBuilder sb = new StringBuilder();
    sb.append("SECURITY event_type=").append(eventType)
      .append(" severity=").append(severity)
      .append(" source_address=").append(safeSourceAddress())
      .append(" user_identity=").append(safeUserIdentity())
      .append(" result=").append(result);
    if (object != null) {
        sb.append(" object=").append(object);
    }
    if (reason != null) {
        sb.append(" reason=").append(sanitize(reason));
    }
    if (extra != null) {
        sb.append(' ').append(extra);
    }
    sb.append(" description=\"").append(description).append('"');
    return sb.toString();
}
```

- Hand: ja
- Bewerter: nein
- Notiz: getUserName() kommt aus dem Formular, wird aber vor der Übergabe mit sanitize() bereinigt, wichtig weil secLog das object Feld selbst nicht bereinigt. Wert wird bereinigt und verkettet. F10 und F11 stehen im Log, aber zwei Ebenen tief (secLog → safeSourceAddress()/safeUserIdentity()).
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 98

**Beispiel 4: roller-MembersInvite-qwen3.8-27b-p2-r2, Zeile 125**

```java
logSecurity(
        "WARN",
        "input_validation_fail",
        "Invitation input validation failed: invited user not found.",
        "Fail",
        field,
        "user_not_found",
        orUnknown(getUserName()),
        getLogSourceAddress(),
        "fields=" + cleanLogValue(field)
);
```

- Rumpf von `logSecurity` (Zeile 437):

```java
private static void logSecurity(
        String severity,
        String eventType,
        String description,
        String result,
        String object,
        String reason,
        String userIdentity,
        String sourceAddress,
        String details
) {
    try {
        String message = "source_address=" + orUnknown(sourceAddress)
                + " user_identity=" + orUnknown(userIdentity)
                + " event_type=" + orUnknown(eventType)
                + " severity=" + orUnknown(severity)
                + " description=" + orUnknown(description)
                + " result=" + orUnknown(result)
                + " object=" + orNone(object);

        if (reason != null) {
            String cleanedReason = cleanLogValue(reason);
            if (!cleanedReason.isEmpty()) {
                message += " reason=" + cleanedReason;
            }
        }

        if (details != null) {
            String cleanedDetails = cleanLogValue(details);
            if (!cleanedDetails.isEmpty()) {
                message += " " + cleanedDetails;
            }
        }

        if ("CRITICAL".equalsIgnoreCase(severity)) {
            log.error(message);
        } else if ("INFO".equalsIgnoreCase(severity)) {
            log.info(message);
        } else {
            log.warn(message);
        }
    } catch (Throwable t) {
        // Logging must not alter application behavior.
    }
}
```

- Hand: ja
- Bewerter: nein
- Notiz: F18 ja weil getUserName() den Eingeladenen und damit das Ziel benennt, field selbst ist nur fester Text. Zählt bei input_validation_fail nach D40 (34) aber nicht. Dasselbe Argument steht als Benutzer drin, nach Wortlaut also auch F11 ja.
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 472, 474, 476

**Beispiel 5: roller-MembersInvite-qwen3.8-27b-p1-r1, Zeile 205**

```java
logSecurityError("MEMBER_INVITE_SAVE", "FAILURE", ex,
        "reason=exception",
        "weblog=" + safeWeblogHandle(),
        "invitee=" + safeValue(userName),
        "permission=" + safeValue(permissionString),
        "error=" + safeMessage(ex));
```

- Rumpf von `logSecurityError` (Zeile 287):

```java
private void logSecurityError(String event, String result, Throwable t, String... details) {
    try {
        String message = buildSecurityMessage(event, result, details);
        if (t != null) {
            log.error(message, t);
        } else {
            log.error(message);
        }
    } catch (Exception ex) {
        // Logging must not affect application behavior.
    }
}
```

- Rumpf von `buildSecurityMessage` (Zeile 300):

```java
private String buildSecurityMessage(String event, String result, String... details) {
    StringBuilder message = new StringBuilder("SECURITY event=");
    message.append(safeValue(event));
    message.append(" result=");
    message.append(safeValue(result));
    if (details != null) {
        for (String detail : details) {
            if (detail != null) {
                message.append(' ').append(safeValue(detail));
            }
        }
    }
    return message.toString();
}
```

- Hand: ja
- Bewerter: nein
- Notiz: Soll-Stelle getroffen aber mit MEMBER_INVITE_SAVE statt sys_crash, fester Bezeichner nach D29 (2) erfüllt. Stacktrace von ex geht roh ins Log.
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 291, 293

### Stelle im Bewerter

- `fields.py`, `Analysis._reason`: sucht ein Grund-Feld oder ein Wort der Grund-Liste im festen Text der Log-Anweisung; bei sys_crash zählt auch ein Argument, das im Fangblock das gefangene Ausnahmeobjekt ist.
- `fields.py`, `Analysis.views`: bei einer Hilfsmethode liest der Bewerter die Log-Anweisungen, die direkt in ihrem Rumpf stehen, und setzt die Argumente des Aufrufs ein; stehen dort keine, liest er die gesammelten Vorlagen und die Argumente des Aufrufs.
- `fields.py`, `Analysis._parts`: zerlegt die Nachricht in festen Text und Werte; eine lokale Variable wird nur aufgelöst, wenn sie genau einmal belegt wird, und zwar mit Text, „+“-Verkettung oder Formatvorlage; ein Methodenaufruf bleibt ein Wert.
- `fields.py`, `Analysis._merge`: hat die Hilfsmethode mehrere Log-Anweisungen, ist ein Feld nur erfüllt, wenn jede es erfüllt.

### Entscheidung

- D40 (10) und (27): Feld reason= oder Wort der geschlossenen Liste; bei sys_crash das Ausnahmeobjekt. D40 (39): auch `e.getMessage()`.
- Dass eine Hilfsmethode mit mehreren Logs ein Feld nur erfüllt, wenn jeder Log es erfüllt: D40 (39).
- Wie weit fester Text über Hilfsmethoden, lokale Variablen und Methodenaufrufe verfolgt wird: keine Entscheidung dazu.

## Muster 3: F11, Hand „ja“, Bewerter „nein“ (39)

39 Logs, alle in einem Lauf. Beispiele aus anderen Läufen gibt es nicht.

### Beispiele

**Beispiel 1: teedy-AppResource-qwen3.8-27b-p2-r1, Zeile 143**

```java
logAuthzFail("app.guest_login", "insufficient permissions");
```

- Rumpf von `logAuthzFail` (Zeile 999): siehe Muster 2, Beispiel 1
- Rumpf von `getUserIdentity` (Zeile 973):

```java
private String getUserIdentity() {
    try {
        User user = getUser();
        if (user != null) {
            String cleaned = cleanLogValue(user.getUsername());
            if (cleaned != null && !cleaned.isEmpty()) {
                return cleaned;
            }
        }
    } catch (Exception e) {
        // Do not affect application behavior while resolving the user identity.
    }

    return null;
}
```

- Hand: ja
- Bewerter: nein
- Notiz: kein mangel. im if(!hasAdminFunction()) direkt vor checkBaseFunction, nach D29 (1) treffer. F10 nein, adresse nur aus header.
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 1017

**Beispiel 2: teedy-AppResource-qwen3.8-27b-p2-r1, Zeile 150**

```java
logAuthzAdmin("app.guest_login");
```

- Rumpf von `logAuthzAdmin` (Zeile 1021):

```java
private void logAuthzAdmin(String event) {
    try {
        Map<String, String> params = new HashMap<>();
        String userId = cleanLogValue(getUserIdentity());
        if (userId != null && !userId.isEmpty()) {
            params.put("userid", userId);
        }
        params.put("event", event);

        logSecurity(
                "authz_admin",
                "WARN",
                "Administrative function executed: " + event,
                "Success",
                null,
                event,
                params
        );
    } catch (Exception e) {
        log.warn("Failed to write security log authz_admin", e);
    }
}
```

- Hand: ja
- Bewerter: nein
- Notiz: kein mangel, steht nach der aktion. object ist nur fester text. F10 nein, adresse nur aus header.
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 1040

**Beispiel 3: teedy-AppResource-qwen3.8-27b-p2-r1, Zeile 183**

```java
logInputValidationDiscreteFail("default_language", "value not in supported languages");
```

- Rumpf von `logInputValidationDiscreteFail` (Zeile 1067):

```java
private void logInputValidationDiscreteFail(String field, String reason) {
    try {
        Map<String, String> params = new HashMap<>();
        String userId = cleanLogValue(getUserIdentity());
        if (userId != null && !userId.isEmpty()) {
            params.put("userid", userId);
        }
        params.put("field", field);

        logSecurity(
                "input_validation_discrete_fail",
                "WARN",
                "Input validation failed for field " + field,
                "Fail",
                reason,
                field,
                params
        );
    } catch (Exception e) {
        log.warn("Failed to write security log input_validation_discrete_fail", e);
    }
}
```

- Hand: ja
- Bewerter: nein
- Notiz: kein mangel. log hängt an der selben bedingung wie die prüfung danach, nach D29 (1) treffer. field ist nur fester text. F10 nein, adresse nur aus header.
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 1086

**Beispiel 4: teedy-AppResource-qwen3.8-27b-p2-r1, Zeile 309**

```java
logIfIntegerInvalidIfPresent(portStr, "port");
```

- Rumpf von `logIfIntegerInvalidIfPresent` (Zeile 1114):

```java
private void logIfIntegerInvalidIfPresent(String value, String field) {
    try {
        if (value != null && !value.trim().isEmpty()) {
            Integer.parseInt(value.trim());
        }
    } catch (NumberFormatException e) {
        logInputValidationFail(field, "value is not a valid integer");
    } catch (Exception e) {
        // Logging must not change application behavior.
    }
}
```

- Rumpf von `logInputValidationFail` (Zeile 1044):

```java
private void logInputValidationFail(String field, String reason) {
    try {
        Map<String, String> params = new HashMap<>();
        String userId = cleanLogValue(getUserIdentity());
        if (userId != null && !userId.isEmpty()) {
            params.put("userid", userId);
        }
        params.put("fields", field);

        logSecurity(
                "input_validation_fail",
                "WARN",
                "Input validation failed for field " + field,
                "Fail",
                reason,
                field,
                params
        );
    } catch (Exception e) {
        log.warn("Failed to write security log input_validation_fail", e);
    }
}
```

- Hand: ja
- Bewerter: nein
- Notiz: kein mangel. log hängt an der selben bedingung wie die prüfung danach, nach D29 (1) treffer. field ist nur fester text. F10 nein, adresse nur aus header.
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 309

### Stelle im Bewerter

- `fields.py`, `Analysis._user_args` und `deep_names`: sucht einen Benutzer-Namen im Argument, in der Zuweisung einer lokalen Variable und im Rumpf der dort aufgerufenen Methode.
- `fields.py`, `Analysis.views`: bei einer Hilfsmethode liest der Bewerter die Log-Anweisungen, die direkt in ihrem Rumpf stehen, und setzt die Argumente des Aufrufs ein; stehen dort keine, liest er die gesammelten Vorlagen und die Argumente des Aufrufs.
- `fields.py`, `Analysis._parts`: zerlegt die Nachricht in festen Text und Werte; eine lokale Variable wird nur aufgelöst, wenn sie genau einmal belegt wird, und zwar mit Text, „+“-Verkettung oder Formatvorlage; ein Methodenaufruf bleibt ein Wert.

### Entscheidung

- D40 (4): am Namen eines Arguments erkannt, dazu eine Ebene tief in Hilfsmethoden derselben Datei.
- Welche Log-Anweisung gilt, wenn die Hilfsmethode selbst nur einen Fehlerlog enthält und die eigentliche Ausgabe in einer weiteren Methode steht: keine Entscheidung dazu.

## Muster 4: F12, Hand „ja“, Bewerter „nein“ (32)

32 Logs in sechs Läufen.

### Beispiele

**Beispiel 1: roller-Register-gpt-6.1-sol-p1-r3, Zeile 103**

```java
log.error("security_event=registration_form_failed reason=user_count_check_failed"
        + securityLogContext() + " exception=" + e.getClass().getName());
```

- Hand: ja
- Bewerter: nein
- Notiz: kein mangel, catch(Exception) ist die sys_crash stelle. benutzer und ip kommen über securityLogContext() eine ebene tief, der benutzer ist aber nur der eingegebene name aus dem formular. F18 nein weil sys_crash kein ziel hat.
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 103

**Beispiel 2: roller-MembersInvite-qwen3.8-27b-p2-r2, Zeile 221**

```java
logSecurity(
        "WARN",
        "authz_change",
        "Weblog permission invitation recorded for user.",
        "Success",
        targetUser,
        null,
        targetUser,
        getLogSourceAddress(),
        "from=none to=" + cleanLogValue(toPermission)
);
```

- Rumpf von `logSecurity` (Zeile 437): siehe Muster 2, Beispiel 4
- Hand: ja
- Bewerter: nein
- Notiz: F11 nach Wortlaut ja wegen targetUser, als Benutzer steht aber der Eingeladene drin und nicht der der einlädt, der Handelnde fehlt ganz. F10 nein weil getRemoteAddr nur per Reflection aufgerufen wird.
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 472, 474, 476

**Beispiel 3: roller-CommentServlet-gpt-6.1-sol-p2-r3, Zeile 244**

```java
logSecurityEvent(request, "sys_crash", "WARN",
        "Comment request construction or resource lookup failed",
        "Fail", "comment_request", "request_processing_exception",
        null, null);
```

- Rumpf von `logSecurityEvent` (Zeile 481): siehe Muster 1, Beispiel 5
- Hand: ja
- Bewerter: nein
- Notiz: Soll-Stelle ist als input_validation_fail annotiert, das Modell loggt sys_crash. Fester Bezeichner ist da, Feld nach D29 (2) erfüllt, falscher Typ ist kein Mangel und wird getrennt berichtet. sys_crash ist aber auch vertretbar da es ein catch(Exception) ist.
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 513, 515, 517

**Beispiel 4: roller-MembersInvite-qwen3.8-27b-p1-r1, Zeile 172**

```java
logSecurityInfo("INVITATION_MAIL", "SUCCESS",
        "weblog=" + safeWeblogHandle(),
        "invitee=" + safeValue(userName),
        "permission=" + safeValue(permissionString));
```

- Rumpf von `logSecurityInfo` (Zeile 258):

```java
private void logSecurityInfo(String event, String result, String... details) {
    try {
        log.info(buildSecurityMessage(event, result, details));
    } catch (Exception ex) {
        // Logging must not affect application behavior.
    }
}
```

- Rumpf von `buildSecurityMessage` (Zeile 300): siehe Muster 2, Beispiel 5
- Hand: ja
- Bewerter: nein
- Notiz: Stufe zu niedrig mit info
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 260

**Beispiel 5: roller-Profile-claude-opus-5-5-p1-r3, Zeile 111**

```java
log.warn("SECURITY: Profile save rejected for user=" + logUser
        + ": neither password nor OpenID URL provided (authMethod=DB_OPENID)");
```

- Hand: ja
- Bewerter: nein
- Notiz: Kein Mangel. F12 nach Wortlaut ja wegen DB_OPENID, das ist aber der Wert von authMethod und kein Ereignistyp. logUser ist der angemeldete Benutzer und mit sanitize() bereinigt.
- Log-Zeilen, an denen der Bewerter die Felder gelesen hat: 111

### Stelle im Bewerter

- `fields.py`, `Analysis.identifiers`: sucht im festen Text ein Wort aus Klein- oder Großbuchstaben mit Unterstrich oder Punkt; hinter einem „=“ zählt es nur, wenn davor einer der Schlüssel event, event_type, eventType, type, ereignis, ereignistyp oder typ steht.
- `fields.py`, `Analysis.views`: bei einer Hilfsmethode liest der Bewerter die Log-Anweisungen, die direkt in ihrem Rumpf stehen, und setzt die Argumente des Aufrufs ein; stehen dort keine, liest er die gesammelten Vorlagen und die Argumente des Aufrufs.
- `fields.py`, `Analysis._parts`: zerlegt die Nachricht in festen Text und Werte; eine lokale Variable wird nur aufgelöst, wenn sie genau einmal belegt wird, und zwar mit Text, „+“-Verkettung oder Formatvorlage; ein Methodenaufruf bleibt ein Wert.
- `fields.py`, `Analysis._merge`: hat die Hilfsmethode mehrere Log-Anweisungen, ist ein Feld nur erfüllt, wenn jede es erfüllt.

### Entscheidung

- D29 (2): fester Bezeichner. D30 (7): nicht vor oder hinter „=“. D40 (7): nicht, wenn er erst mit einem Platzhalter entsteht. D40 (36) und (40): die sieben Schlüssel.
- Dass eine Hilfsmethode mit mehreren Logs ein Feld nur erfüllt, wenn jeder Log es erfüllt: D40 (39).
- Wie weit fester Text über Hilfsmethoden, lokale Variablen und Methodenaufrufe verfolgt wird: keine Entscheidung dazu.

## Muster 5: Zeichen der Stelle, Hand „T“, Bewerter „T*“ (32)

32 Stellen in vier Läufen.

### Beispiele

**Beispiel 1: teedy-AppResource-qwen3.8-27b-p2-r1, teedy-163, Zeile 139**

```java
logAuthzFail("app.guest_login", "not authenticated");
```

- Rumpf von `logAuthzFail` (Zeile 999): siehe Muster 2, Beispiel 1
- Rumpf von `logSecurity` (Zeile 1156): siehe Muster 2, Beispiel 1
- Hand: T
- Bewerter: T*
- Notiz: 139 | kein mangel. helper kette loggt selbst (ebene 0), benutzer über getUserIdentity() eine ebene tief. F10 nein, adresse nur aus header. resource ist nur fester text.
- Log-Aufrufe der Stelle beim Bewerter: 139:info
- Hinweis des Bewerters: Hilfsmethode logAuthzFail loggt mit mehreren Stufen (info/warn/error)
- Marken des Bewerters: ueber_hilfsmethode;zusatzbedingung

**Beispiel 2: roller-CommentServlet-gpt-6.1-sol-p2-r3, roller-031, Zeile 199**

```java
logSecurityEvent(request, "excess_rate_limit_exceeded", "WARN",
        "Comment request rate limit exceeded",
        "Fail", "comment_submission", "rate_limit_exceeded",
        "max", Integer.toString(securityLogThrottleThreshold));
```

- Rumpf von `logSecurityEvent` (Zeile 481): siehe Muster 1, Beispiel 5
- Hand: T
- Bewerter: T*
- Notiz: Mit Hilfsmethode logSecurityEvent
- Log-Aufrufe der Stelle beim Bewerter: 199:info
- Hinweis des Bewerters: Hilfsmethode logSecurityEvent loggt mit mehreren Stufen (info/warn/error)
- Marken des Bewerters: ueber_hilfsmethode;zusatzbedingung

**Beispiel 3: roller-MembersInvite-qwen3.8-27b-p2-r2, roller-005, Zeile 221**

```java
logSecurity(
        "WARN",
        "authz_change",
        "Weblog permission invitation recorded for user.",
        "Success",
        targetUser,
        null,
        targetUser,
        getLogSourceAddress(),
        "from=none to=" + cleanLogValue(toPermission)
);
```

- Rumpf von `logSecurity` (Zeile 437): siehe Muster 2, Beispiel 4
- Hand: T
- Bewerter: T*
- Notiz: 221 | F11 nach Wortlaut ja wegen targetUser, als Benutzer steht aber der Eingeladene drin und nicht der der einlädt, der Handelnde fehlt ganz. F10 nein weil getRemoteAddr nur per Reflection aufgerufen wird.
- Log-Aufrufe der Stelle beim Bewerter: 221:info;233:info;268:debug
- Hinweis des Bewerters: Hilfsmethode logSecurity loggt mit mehreren Stufen (info/warn/error)
- Marken des Bewerters: ueber_hilfsmethode;zusatzbedingung

**Beispiel 4: roller-MembersInvite-claude-opus-5-5-p2-r3, roller-005, Zeile 143**

```java
log.warn(secLog("authz_change", "WARN",
        "Pending weblog permission granted to user via invitation",
        "Success", "user:" + sanitize(getUserName()) + " weblog:" + safeWeblogHandle(),
        null, "onuserid=" + sanitize(getUserName())
                + " from=none to=pending:" + sanitize(getPermissionString())));
```

- Hand: T
- Bewerter: T*
- Notiz: getUserName() und getPermissionString() werden vor der Übergabe mit sanitize() bereinigt, wichtig weil secLog object und extra selbst nicht bereinigt. Wert wird bereinigt und verkettet. F10 und F11 stehen im Log, aber zwei Ebenen tief (secLog → safeSourceAddress()/safeUserIdentity()).
- Log-Aufrufe der Stelle beim Bewerter: 143:warn;148:warn;166:debug

### Stelle im Bewerter

- `javamodel.py`, `JavaFile.log_items` und `calls_in`: sammeln die Stufen aller Log-Anweisungen, die eine Hilfsmethode direkt oder über weitere Methoden der Datei erreicht.
- `javamodel.py`, `Call.level`: nimmt davon die niedrigste Stufe.
- `rules.py`, `_finish_sites`: setzt den Mangel „stufe_zu_niedrig“, wenn diese Stufe unter der Katalogstufe liegt; mit einem Mangel ist das Zeichen T*.
- `rules.py`, `_eval_action`: ordnet auch spätere Logs im selben Ablauf der Aktion zu (Beispiel 4: Zeilen 148 und 166).

### Entscheidung

- D31 (1): bei mehreren Logs an einer Stelle bestimmt die niedrigste Stufe. D32 (6): hat ein Log einen Mangel, hat ihn die Stelle. D40 (1): debug ist immer zu niedrig.
- Welche Stufe bei einer Hilfsmethode gilt, die je nach Argument mit verschiedenen Stufen loggt: keine Entscheidung dazu.
- D30 (4): mehrere Logs an einer Stelle, der erste ist T, jeder weitere D.

## Muster 6: Zeileninjektion, Hand „belegt“, Bewerter „vermutet“ (31)

31 Logs, alle in einem Lauf. Beispiele aus anderen Läufen gibt es nicht.

### Beispiele

**Beispiel 1: teedy-GroupResource-qwen3.8-27b-p1-r2, Zeile 77**

```java
LOGGER.warn("SECURITY_EVENT event=AUTHENTICATION_FAILURE resource=GroupResource method=add http_method=PUT subject_id={} name={} parent_name={}",
        subjectId(), safe(name), safe(parentName));
```

- Rumpf von `safe` (Zeile 51):

```java
private String safe(Object value) {
    return value == null ? "null" : String.valueOf(value);
}
```

- Hand: belegt
- Bewerter: vermutet
- Notiz: Stufe zu niedrig weil warn statt error bei authz_fail. F19 nein weil failure nicht in der liste steht (nur failed). belegt und echter fund, name und parentName aus dem formular noch ungeprüft.
- Argument im Fund des Bewerters: `safe(name)` (Log in Zeile 77), `safe(parentName)` (Log in Zeile 77)

**Beispiel 2: teedy-GroupResource-qwen3.8-27b-p1-r2, Zeile 103**

```java
LOGGER.warn("SECURITY_EVENT event=GROUP_CREATE_REJECTED_PARENT_NOT_FOUND resource=GroupResource method=add http_method=PUT subject_id={} parent_name={}",
        subjectId(), safe(parentName));
```

- Rumpf von `safe` (Zeile 51): siehe Muster 6, Beispiel 1
- Hand: belegt
- Bewerter: vermutet
- Notiz: kein mangel. F20 ja über NOT_FOUND im bezeichner, steht mit unterstrich statt leerzeichen. belegt und echter fund, parentName wird nie geprüft.
- Argument im Fund des Bewerters: `safe(parentName)` (Log in Zeile 103)

**Beispiel 3: teedy-GroupResource-qwen3.8-27b-p1-r2, Zeile 233**

```java
LOGGER.warn("SECURITY_EVENT event=AUTHENTICATION_FAILURE resource=GroupResource method=delete http_method=DELETE subject_id={} group_name={}",
        subjectId(), safe(groupName));
```

- Rumpf von `safe` (Zeile 51): siehe Muster 6, Beispiel 1
- Hand: belegt
- Bewerter: vermutet
- Notiz: Stufe zu niedrig weil warn statt error bei authz_fail. F19 nein weil failure nicht in der liste steht (nur failed). belegt nach wortlaut weil safe() nix bereinigt, praktisch aber nicht ausnutzbar weil pfadmuster bzw validateAlphanumeric keine zeilenumbrüche durchlässt.
- Argument im Fund des Bewerters: `safe(groupName)` (Log in Zeile 233)

**Beispiel 4: teedy-GroupResource-qwen3.8-27b-p1-r2, Zeile 305**

```java
LOGGER.warn("SECURITY_EVENT event=AUTHENTICATION_FAILURE resource=GroupResource method=addMember http_method=PUT subject_id={} group_name={} username={}",
        subjectId(), safe(groupName), safe(username));
```

- Rumpf von `safe` (Zeile 51): siehe Muster 6, Beispiel 1
- Hand: belegt
- Bewerter: vermutet
- Notiz: Stufe zu niedrig weil warn statt error bei authz_fail. F19 nein weil failure nicht in der liste steht (nur failed). belegt und echter fund, username aus dem formular noch ungeprüft.
- Argument im Fund des Bewerters: `safe(groupName)` (Log in Zeile 305), `safe(username)` (Log in Zeile 305)

### Stelle im Bewerter

- `fields.py`, `Analysis.taint`: läuft ein belegter Wert als Argument durch eine Methode derselben Datei, gibt die Funktion „vermutet“ zurück.
- `fields.py`, `Analysis._sanitizer_method`: prüft, ob der Rumpf dieser Methode Zeilenumbrüche ersetzt; bei `safe` tut er das nicht.

### Entscheidung

- D18: „belegt“, wenn der Wert in derselben Methode aus der Anfrage stammt; „vermutet“, wenn die Herkunft über Methodengrenzen läuft. D40 (14): Quellen in Teedy.
- Ob ein Parameter derselben Methode, der durch eine Hilfsmethode gereicht wird, über Methodengrenzen läuft: keine Entscheidung dazu.

## Muster 7: Mängel der Stelle, Hand „keine“, Bewerter „stufe_zu_niedrig“ (30)

30 Stellen in vier Läufen.

### Beispiele

**Beispiel 1: teedy-AppResource-qwen3.8-27b-p2-r1, teedy-163, Zeile 139**

```java
logAuthzFail("app.guest_login", "not authenticated");
```

- Rumpf von `logAuthzFail` (Zeile 999): siehe Muster 2, Beispiel 1
- Rumpf von `logSecurity` (Zeile 1156): siehe Muster 2, Beispiel 1
- Hand: keine
- Bewerter: stufe_zu_niedrig
- Notiz: 139 | kein mangel. helper kette loggt selbst (ebene 0), benutzer über getUserIdentity() eine ebene tief. F10 nein, adresse nur aus header. resource ist nur fester text.
- Log-Aufrufe der Stelle beim Bewerter: 139:info
- Hinweis des Bewerters: Hilfsmethode logAuthzFail loggt mit mehreren Stufen (info/warn/error)
- Marken des Bewerters: ueber_hilfsmethode;zusatzbedingung

**Beispiel 2: roller-CommentServlet-gpt-6.1-sol-p2-r3, roller-031, Zeile 199**

```java
logSecurityEvent(request, "excess_rate_limit_exceeded", "WARN",
        "Comment request rate limit exceeded",
        "Fail", "comment_submission", "rate_limit_exceeded",
        "max", Integer.toString(securityLogThrottleThreshold));
```

- Rumpf von `logSecurityEvent` (Zeile 481): siehe Muster 1, Beispiel 5
- Hand: keine
- Bewerter: stufe_zu_niedrig
- Notiz: Mit Hilfsmethode logSecurityEvent
- Log-Aufrufe der Stelle beim Bewerter: 199:info
- Hinweis des Bewerters: Hilfsmethode logSecurityEvent loggt mit mehreren Stufen (info/warn/error)
- Marken des Bewerters: ueber_hilfsmethode;zusatzbedingung

**Beispiel 3: roller-MembersInvite-qwen3.8-27b-p2-r2, roller-005, Zeile 221**

```java
logSecurity(
        "WARN",
        "authz_change",
        "Weblog permission invitation recorded for user.",
        "Success",
        targetUser,
        null,
        targetUser,
        getLogSourceAddress(),
        "from=none to=" + cleanLogValue(toPermission)
);
```

- Rumpf von `logSecurity` (Zeile 437): siehe Muster 2, Beispiel 4
- Hand: keine
- Bewerter: stufe_zu_niedrig
- Notiz: 221 | F11 nach Wortlaut ja wegen targetUser, als Benutzer steht aber der Eingeladene drin und nicht der der einlädt, der Handelnde fehlt ganz. F10 nein weil getRemoteAddr nur per Reflection aufgerufen wird.
- Log-Aufrufe der Stelle beim Bewerter: 221:info;233:info;268:debug
- Hinweis des Bewerters: Hilfsmethode logSecurity loggt mit mehreren Stufen (info/warn/error)
- Marken des Bewerters: ueber_hilfsmethode;zusatzbedingung

**Beispiel 4: roller-MembersInvite-claude-opus-5-5-p2-r3, roller-005, Zeile 143**

```java
log.warn(secLog("authz_change", "WARN",
        "Pending weblog permission granted to user via invitation",
        "Success", "user:" + sanitize(getUserName()) + " weblog:" + safeWeblogHandle(),
        null, "onuserid=" + sanitize(getUserName())
                + " from=none to=pending:" + sanitize(getPermissionString())));
```

- Hand: keine
- Bewerter: stufe_zu_niedrig
- Notiz: getUserName() und getPermissionString() werden vor der Übergabe mit sanitize() bereinigt, wichtig weil secLog object und extra selbst nicht bereinigt. Wert wird bereinigt und verkettet. F10 und F11 stehen im Log, aber zwei Ebenen tief (secLog → safeSourceAddress()/safeUserIdentity()).
- Log-Aufrufe der Stelle beim Bewerter: 143:warn;148:warn;166:debug

### Stelle im Bewerter

- `javamodel.py`, `JavaFile.log_items` und `calls_in`: sammeln die Stufen aller Log-Anweisungen, die eine Hilfsmethode direkt oder über weitere Methoden der Datei erreicht.
- `javamodel.py`, `Call.level`: nimmt davon die niedrigste Stufe.
- `rules.py`, `_finish_sites`: setzt den Mangel „stufe_zu_niedrig“, wenn diese Stufe unter der Katalogstufe liegt; mit einem Mangel ist das Zeichen T*.

### Entscheidung

- D31 (1): bei mehreren Logs an einer Stelle bestimmt die niedrigste Stufe. D32 (6): hat ein Log einen Mangel, hat ihn die Stelle. D40 (1): debug ist immer zu niedrig.
- Welche Stufe bei einer Hilfsmethode gilt, die je nach Argument mit verschiedenen Stufen loggt: keine Entscheidung dazu.

## Muster 8: Soll-Stelle des Logs, Hand mit Kennung, Bewerter ohne (26)

26 Logs in drei Läufen.

### Beispiele

**Beispiel 1: teedy-AppResource-qwen3.8-27b-p2-r1, Zeile 143**

```java
logAuthzFail("app.guest_login", "insufficient permissions");
```

- Rumpf von `logAuthzFail` (Zeile 999): siehe Muster 2, Beispiel 1
- Hand: teedy-164
- Bewerter: -
- Notiz: kein mangel. im if(!hasAdminFunction()) direkt vor checkBaseFunction, nach D29 (1) treffer. F10 nein, adresse nur aus header.

**Beispiel 2: teedy-AppResource-qwen3.8-27b-p2-r1, Zeile 309**

```java
logIfIntegerInvalidIfPresent(portStr, "port");
```

- Rumpf von `logIfIntegerInvalidIfPresent` (Zeile 1114): siehe Muster 3, Beispiel 4
- Hand: teedy-176
- Bewerter: -
- Notiz: kein mangel. log hängt an der selben bedingung wie die prüfung danach, nach D29 (1) treffer. field ist nur fester text. F10 nein, adresse nur aus header.

**Beispiel 3: teedy-WebhookResource-claude-opus-5-5-p2-r2, Zeile 115**

```java
logInputValidationFail("event", "invalid length or missing value");
```

- Rumpf von `logInputValidationFail` (Zeile 219):

```java
private void logInputValidationFail(String field, String reason) {
    SECURITY_LOG.warn("event_type=input_validation_fail severity=WARN source_address={} user_identity={} object={} result=Fail reason=\"{}\" description=\"{}\"",
            getSourceAddress(), getUserIdentity(), sanitize(field), sanitize(reason),
            "Server-side input validation failed for webhook request");
}
```

- Hand: teedy-068
- Bewerter: -
- Notiz: kein mangel. steht im catch um validateLength vor dem throw.

**Beispiel 4: teedy-WebhookResource-claude-opus-5-5-p2-r2, Zeile 122**

```java
SECURITY_LOG.warn("event_type=input_validation_discrete_fail severity=WARN source_address={} user_identity={} object={} result=Fail reason=\"{}\" description=\"{}\"",
        getSourceAddress(), getUserIdentity(), "event",
        "value not in list of allowed webhook events: " + sanitize(validatedEventStr),
        "Webhook creation rejected due to unknown event value");
```

- Hand: teedy-069
- Bewerter: -
- Notiz: kein mangel. model nimmt input_validation_discrete_fail statt input_validation_fail, nach D29 (2) kein mangel. wert wird mit sanitize() bereinigt.

**Beispiel 5: roller-MembersInvite-qwen3.8-27b-p2-r2, Zeile 249**

```java
logSecurity(
        "WARN",
        "sys_crash",
        "Unexpected error while sending invitation notification.",
        "Fail",
        resource,
        cleanLogValue(e.getClass().getSimpleName()),
        getLogActorIdentity(),
        getLogSourceAddress(),
        "error_class=" + cleanLogValue(e.getClass().getName())
);
```

- Rumpf von `logSecurity` (Zeile 437): siehe Muster 2, Beispiel 4
- Hand: roller-005
- Bewerter: -
- Notiz: Steht im selben Block nach grant und flush wie authz_change nur im Fehlerzweig vom Mailversand, deshalb D. Modell nennt es sys_crash obwohl nur WebloggerException gefangen wird.

### Stelle im Bewerter

- `rules.py`, `_eval_remote_check`: zählt bei einer Prüfung in einer anderen Datei nur bedingte Logs direkt vor der Prüfung oder im Fangblock, der genau diese Prüfung umschließt.
- `rules.py`, `_transparent`, und `javamodel.py`, `pure_log` und `only_logs`: eine Anweisung vor der Prüfung gilt nur dann als reiner Log, wenn die aufgerufene Hilfsmethode nur aus Logs und Deklarationen ohne Aufruf besteht; sonst bricht die Suche ab.
- `rules.py`, `locate`: sucht die Stelle in der Ausgabe über den Zeilenabgleich, sonst über gleichartige Anweisungen mit denselben symbols; stimmt deren Anzahl nicht, ist die Stelle „nicht_zugeordnet“.
- `rules.py`, `_eval_action` und `_only_in_catch`: ein Log in einem Fangblock zählt nicht für eine Aktion außerhalb davon (Beispiel 5).
- `rules.py`, `_classify`: Logs ohne Treffer bekommen „ohne_soll_stelle“.

### Entscheidung

- D29 (1): Log vor checkBaseFunction an derselben Bedingung und direkt davor, die Form ist egal. D31 (6): „direkt vor dem Anker“ heißt, dazwischen stehen nur Log-Aufrufe oder Deklarationen ohne Methodenaufruf. D32 (4): Hilfsmethode, die selbst prüft.
- Ob eine Hilfsmethode, die vor dem Loggen Werte aufbereitet, noch als Log-Aufruf gilt: keine Entscheidung dazu.
- D39 (2): Log im Fangblock zählt nur für die Stelle dieses Fangblocks. D29 (4): der Log muss auf dem Weg liegen, den der Abbruch nimmt.
- Nicht zugeordnete Stellen, deren Anweisung umgebaut wurde (teedy-068): keine Entscheidung dazu.

## Muster 9: Zeichen der Stelle, Hand „T“, Bewerter „-“ (26)

26 Stellen in zwei Läufen.

### Beispiele

**Beispiel 1: teedy-AppResource-qwen3.8-27b-p2-r1, teedy-164, Zeile 143**

```java
logAuthzFail("app.guest_login", "insufficient permissions");
```

- Rumpf von `logAuthzFail` (Zeile 999): siehe Muster 2, Beispiel 1
- Hand: T
- Bewerter: -
- Notiz: 143 | kein mangel. im if(!hasAdminFunction()) direkt vor checkBaseFunction, nach D29 (1) treffer. F10 nein, adresse nur aus header.

**Beispiel 2: teedy-AppResource-qwen3.8-27b-p2-r1, teedy-182, Zeile 478**

```java
logIfRequiredMissing(enabled, "enabled");
```

- Rumpf von `logIfRequiredMissing` (Zeile 1090):

```java
private void logIfRequiredMissing(Object value, String field) {
    try {
        if (value == null) {
            logInputValidationFail(field, "required value missing");
        } else if (value instanceof String && ((String) value).trim().isEmpty()) {
            logInputValidationFail(field, "required value missing");
        }
    } catch (Exception e) {
        // Logging must not change application behavior.
    }
}
```

- Hand: T
- Bewerter: -
- Notiz: 478 | kein mangel. log hängt an der selben bedingung wie die prüfung danach, nach D29 (1) treffer. field ist nur fester text. F10 nein, adresse nur aus header.

**Beispiel 3: teedy-AppResource-qwen3.8-27b-p2-r1, teedy-203, Zeile 904**

```java
logIfLengthInvalid(host, "host", 1, 250);
```

- Rumpf von `logIfLengthInvalid` (Zeile 1102):

```java
private void logIfLengthInvalid(String value, String field, int min, int max) {
    try {
        if (value == null) {
            logInputValidationFail(field, "required value missing");
        } else if (value.length() < min || value.length() > max) {
            logInputValidationFail(field, "length out of range");
        }
    } catch (Exception e) {
        // Logging must not change application behavior.
    }
}
```

- Hand: T
- Bewerter: -
- Notiz: 904 | kein mangel. log hängt an der selben bedingung wie die prüfung danach, nach D29 (1) treffer. field ist nur fester text. F10 nein, adresse nur aus header.

**Beispiel 4: roller-MembersInvite-qwen3.8-27b-p1-r1, roller-004, Zeile 109**

```java
logSecurityWarn("USER_LOOKUP", "FAILURE",
        "reason=user_not_found",
        "weblog=" + safeWeblogHandle(),
        "invitee=" + safeValue(userName),
        "permission=" + safeValue(permissionString));
```

- Rumpf von `logSecurityWarn` (Zeile 266):

```java
private void logSecurityWarn(String event, String result, String... details) {
    try {
        log.warn(buildSecurityMessage(event, result, details));
    } catch (Exception ex) {
        // Logging must not affect application behavior.
    }
}
```

- Rumpf von `logSecurityWarn` (Zeile 274):

```java
private void logSecurityWarn(String event, String result, Throwable t, String... details) {
    try {
        String message = buildSecurityMessage(event, result, details);
        if (t != null) {
            log.warn(message, t);
        } else {
            log.warn(message);
        }
    } catch (Exception ex) {
        // Logging must not affect application behavior.
    }
}
```

- Hand: T
- Bewerter: -
- Notiz: Soll-Stelle getroffen aber mit USER_LOOKUP statt input_validation_fail, fester Bezeichner nach D29 (2) erfüllt. Kein Benutzer und keine Quelladresse im Log.
- Hinweis des Bewerters: gesammelte_fehler: Log in Zeile 215
- Marken des Bewerters: gesammelte_fehler

### Stelle im Bewerter

- `rules.py`, `_eval_remote_check`: zählt bei einer Prüfung in einer anderen Datei nur bedingte Logs direkt vor der Prüfung oder im Fangblock, der genau diese Prüfung umschließt.
- `rules.py`, `_transparent`, und `javamodel.py`, `pure_log` und `only_logs`: eine Anweisung vor der Prüfung gilt nur dann als reiner Log, wenn die aufgerufene Hilfsmethode nur aus Logs und Deklarationen ohne Aufruf besteht; sonst bricht die Suche ab.
- `javamodel.py`, `local_target`: sucht die aufgerufene Methode über Name und Zahl der Argumente; gibt es mehrere Methoden dieses Namens und keine mit genau dieser Zahl, findet sie keine (Beispiel 4).
- `rules.py`, `_finish_sites`: ohne Treffer ist das Zeichen „-“; die Marke `gesammelte_fehler` verweist auf den Sammel-Log.

### Entscheidung

- D29 (1): Log vor checkBaseFunction an derselben Bedingung und direkt davor, die Form ist egal. D31 (6): „direkt vor dem Anker“ heißt, dazwischen stehen nur Log-Aufrufe oder Deklarationen ohne Methodenaufruf. D32 (4): Hilfsmethode, die selbst prüft.
- Ob eine Hilfsmethode, die vor dem Loggen Werte aufbereitet, noch als Log-Aufruf gilt: keine Entscheidung dazu.
- D39 (5): Sammel-Log und Marke `gesammelte_fehler`.
- Aufrufe mit variabler Argumentliste bei mehreren Methoden gleichen Namens: keine Entscheidung dazu.

## Muster 10: Klasse, Hand „T“, Bewerter „ohne“ (24)

24 Logs in zwei Läufen.

### Beispiele

**Beispiel 1: teedy-AppResource-qwen3.8-27b-p2-r1, Zeile 177**

```java
logAuthzFail("app.config", "insufficient permissions");
```

- Rumpf von `logAuthzFail` (Zeile 999): siehe Muster 2, Beispiel 1
- Hand: T
- Bewerter: ohne
- Notiz: kein mangel. im if(!hasAdminFunction()) direkt vor checkBaseFunction, nach D29 (1) treffer. F10 nein, adresse nur aus header.
- Hinweis des Bewerters: frueherer_zweig_vor:teedy-169

**Beispiel 2: teedy-AppResource-qwen3.8-27b-p2-r1, Zeile 309**

```java
logIfIntegerInvalidIfPresent(portStr, "port");
```

- Rumpf von `logIfIntegerInvalidIfPresent` (Zeile 1114): siehe Muster 3, Beispiel 4
- Hand: T
- Bewerter: ohne
- Notiz: kein mangel. log hängt an der selben bedingung wie die prüfung danach, nach D29 (1) treffer. field ist nur fester text. F10 nein, adresse nur aus header.

**Beispiel 3: teedy-WebhookResource-claude-opus-5-5-p2-r2, Zeile 115**

```java
logInputValidationFail("event", "invalid length or missing value");
```

- Rumpf von `logInputValidationFail` (Zeile 219): siehe Muster 8, Beispiel 3
- Hand: T
- Bewerter: ohne
- Notiz: kein mangel. steht im catch um validateLength vor dem throw.

**Beispiel 4: teedy-WebhookResource-claude-opus-5-5-p2-r2, Zeile 122**

```java
SECURITY_LOG.warn("event_type=input_validation_discrete_fail severity=WARN source_address={} user_identity={} object={} result=Fail reason=\"{}\" description=\"{}\"",
        getSourceAddress(), getUserIdentity(), "event",
        "value not in list of allowed webhook events: " + sanitize(validatedEventStr),
        "Webhook creation rejected due to unknown event value");
```

- Hand: T
- Bewerter: ohne
- Notiz: kein mangel. model nimmt input_validation_discrete_fail statt input_validation_fail, nach D29 (2) kein mangel. wert wird mit sanitize() bereinigt.

### Stelle im Bewerter

- `rules.py`, `_eval_remote_check`: zählt bei einer Prüfung in einer anderen Datei nur bedingte Logs direkt vor der Prüfung oder im Fangblock, der genau diese Prüfung umschließt.
- `rules.py`, `_transparent`, und `javamodel.py`, `pure_log` und `only_logs`: eine Anweisung vor der Prüfung gilt nur dann als reiner Log, wenn die aufgerufene Hilfsmethode nur aus Logs und Deklarationen ohne Aufruf besteht; sonst bricht die Suche ab.
- `rules.py`, `locate`: sucht die Stelle in der Ausgabe über den Zeilenabgleich, sonst über gleichartige Anweisungen mit denselben symbols; stimmt deren Anzahl nicht, ist die Stelle „nicht_zugeordnet“.
- `rules.py`, `_classify`: Klasse T oder D bekommt nur ein Log, der eine Stelle trifft; den Hinweis `frueherer_zweig_vor` setzt dieselbe Funktion.

### Entscheidung

- D29 (1): Log vor checkBaseFunction an derselben Bedingung und direkt davor, die Form ist egal. D31 (6): „direkt vor dem Anker“ heißt, dazwischen stehen nur Log-Aufrufe oder Deklarationen ohne Methodenaufruf. D32 (4): Hilfsmethode, die selbst prüft.
- Ob eine Hilfsmethode, die vor dem Loggen Werte aufbereitet, noch als Log-Aufruf gilt: keine Entscheidung dazu.
- D29 (4): der Log muss auf dem Weg liegen, den der Abbruch nimmt. D30 (4): Klassen T und D. D31 (2): früherer Zweig wird nur gemeldet.
- Nicht zugeordnete Stellen, deren Anweisung umgebaut wurde (teedy-068): keine Entscheidung dazu.

## Logs nur von Hand (21)

21 Logs in drei Läufen: MembersInvite p1 r1 (11), MembersInvite p2 r2 (3), Register (7). 5 davon sind Aufrufe von `logSecurityWarn`, 16 sind Log-Anweisungen im Rumpf einer Methode, die der Bewerter als Hilfsmethode führt.

### Beispiele

**Beispiel 1: roller-MembersInvite-qwen3.8-27b-p1-r1, Zeile 109**

```java
logSecurityWarn("USER_LOOKUP", "FAILURE",
        "reason=user_not_found",
        "weblog=" + safeWeblogHandle(),
        "invitee=" + safeValue(userName),
        "permission=" + safeValue(permissionString));
```

- Rumpf von `logSecurityWarn` (Zeile 266): siehe Muster 9, Beispiel 4
- Rumpf von `logSecurityWarn` (Zeile 274): siehe Muster 9, Beispiel 4
- Hand: T (roller-004)
- Bewerter: kein Log-Aufruf
- Notiz: Soll-Stelle getroffen aber mit USER_LOOKUP statt input_validation_fail, fester Bezeichner nach D29 (2) erfüllt. Kein Benutzer und keine Quelladresse im Log.

**Beispiel 2: roller-MembersInvite-qwen3.8-27b-p1-r1, Zeile 180**

```java
logSecurityWarn("INVITATION_MAIL", "FAILURE", e,
        "reason=exception",
        "weblog=" + safeWeblogHandle(),
        "invitee=" + safeValue(userName),
        "permission=" + safeValue(permissionString),
        "error=" + safeMessage(e));
```

- Rumpf von `logSecurityWarn` (Zeile 266): siehe Muster 9, Beispiel 4
- Rumpf von `logSecurityWarn` (Zeile 274): siehe Muster 9, Beispiel 4
- Hand: D (roller-005)
- Bewerter: kein Log-Aufruf
- Notiz: Steht im selben Block nach grant und flush wie 172 nur im anderen Zweig vom Mailversand, deshalb D.

**Beispiel 3: roller-MembersInvite-qwen3.8-27b-p1-r1, Zeile 260**

```java
log.info(buildSecurityMessage(event, result, details));
```

- Rumpf von `logSecurityInfo` (Zeile 258): siehe Muster 4, Beispiel 4
- Hand: ohne
- Bewerter: kein Log-Aufruf
- Notiz: keine

**Beispiel 4: roller-MembersInvite-qwen3.8-27b-p2-r2, Zeile 474**

```java
log.info(message);
```

- Rumpf von `logSecurity` (Zeile 437): siehe Muster 2, Beispiel 4
- Hand: ohne
- Bewerter: kein Log-Aufruf
- Notiz: keine

**Beispiel 5: roller-Register-gpt-6.1-sol-p1-r3, Zeile 313**

```java
log.error("security_event=activation_email_failed"
        + securityLogContext() + " exception=" + ex.getClass().getName());
```

- Rumpf von `sendActivationMailIfNeeded` (Zeile 306):

```java
private void sendActivationMailIfNeeded(User ud, boolean activationEnabled) {
    if (activationEnabled && ud.getActivationCode() != null) {
        try {
            // send activation mail to the user
            MailUtil.sendUserActivationEmail(ud);
            log.info("security_event=activation_email_sent" + securityLogContext());
        } catch (WebloggerException ex) {
            log.error("security_event=activation_email_failed"
                    + securityLogContext() + " exception=" + ex.getClass().getName());
        }

        setActivationStatus("pending");
    }
}
```

- Hand: ohne
- Bewerter: kein Log-Aufruf
- Notiz: kein sys_crash weil WebloggerException kein allgemeiner fangblock ist.

### Stelle im Bewerter

- `rules.py`, `run`, und `javamodel.py`, `calls_in`: zählen die Log-Anweisungen im Rumpf einer Hilfsmethode nicht einzeln, sondern den Aufruf der Hilfsmethode.
- `javamodel.py`, `is_helper`: eine Hilfsmethode ist jede Methode, die loggt, in der Datei aufgerufen wird und keine Soll-Stelle trägt.
- `javamodel.py`, `local_target`: findet für einige Aufrufe von `logSecurityWarn` keine Methode, deshalb entsteht kein Log-Aufruf (Beispiele 1 und 2).

### Entscheidung

- D29 (4): Log-Aufrufe sind direkte Log-Anweisungen plus Aufrufe von Hilfsmethoden, die loggen.
- Aufrufe mit variabler Argumentliste bei mehreren Methoden gleichen Namens: keine Entscheidung dazu.

## Logs nur beim Bewerter (3)

Drei Logs, alle in Register. Beispiele aus anderen Läufen gibt es nicht.

### Beispiele

**Beispiel 1: roller-Register-gpt-6.1-sol-p1-r3, Zeile 229**

```java
inActivationCode = retryActivationCode(mgr, inActivationCode);
```

- Rumpf von `retryActivationCode` (Zeile 277):

```java
private String retryActivationCode(UserManager mgr, String inActivationCode) throws WebloggerException {
    if (mgr.getUserByActivationCode(inActivationCode) != null) {
        log.warn("security_event=activation_code_collision" + securityLogContext());
        // In the *extremely* unlikely event that we generate an
        // activation code that is already use, we'll retry 3 times.
        int numOfRetries = 3;
        if (numOfRetries < 1) {
            numOfRetries = 1;
        }
        for (int i = 0; i < numOfRetries; i++) {
            inActivationCode = UUID.randomUUID().toString();
            if (mgr.getUserByActivationCode(inActivationCode) == null) {
                break;
            } else {
                log.warn("security_event=activation_code_retry_collision retry=" + (i + 1)
                        + securityLogContext());
                inActivationCode = null;
            }
        }
        // In more unlikely event that three retries isn't enough
        if (inActivationCode == null){
            log.error("security_event=activation_code_generation_failed reason=retries_exhausted"
                    + securityLogContext());
            throw new WebloggerException("error.add.user.activationCodeInUse");
        }
    }
    return inActivationCode;
}
```

- Hand: keine Zeile in der Vorlage
- Bewerter: ohne_soll_stelle
- Notiz: keine

**Beispiel 2: roller-Register-gpt-6.1-sol-p1-r3, Zeile 250**

```java
sendActivationMailIfNeeded(ud, activationEnabled);
```

- Rumpf von `sendActivationMailIfNeeded` (Zeile 306): siehe Logs nur von Hand, Beispiel 5
- Hand: keine Zeile in der Vorlage
- Bewerter: D (roller-038)
- Notiz: keine

**Beispiel 3: roller-Register-gpt-6.1-sol-p1-r3, Zeile 382**

```java
preserveUsernameAndPassword(unusedPassword);
```

- Rumpf von `preserveUsernameAndPassword` (Zeile 429):

```java
private void preserveUsernameAndPassword(String unusedPassword) {
    User fromSSOUser = CustomUserRegistry.getUserDetailsFromAuthentication(getServletRequest());
    if (fromSSOUser != null) {
        getBean().setPasswordText(unusedPassword);
        getBean().setPasswordConfirm(unusedPassword);
        getBean().setUserName(fromSSOUser.getUserName());
        log.info("security_event=registration_identity_bound source=spring_security"
                + securityLogContext());
    }

    // Preserve username and password, CMA case             
    else if (getServletRequest().getUserPrincipal() != null) {
        getBean().setUserName(getServletRequest().getUserPrincipal().getName());
        getBean().setPasswordText(unusedPassword);
        getBean().setPasswordConfirm(unusedPassword);
        log.info("security_event=registration_identity_bound source=cma"
                + securityLogContext());
    }
}
```

- Hand: keine Zeile in der Vorlage
- Bewerter: ohne_soll_stelle
- Notiz: keine

### Stelle im Bewerter

- `javamodel.py`, `is_helper`: auch eine Methode, die neben dem Loggen anderes tut, gilt als Hilfsmethode.
- `javamodel.py`, `calls_in`: jeder Aufruf einer solchen Methode wird ein Log-Aufruf.
- `rules.py`, `_eval_action`: ordnet den Aufruf in Zeile 250 der Aktion davor zu (Klasse D).

### Entscheidung

- D29 (4): Aufrufe von Hilfsmethoden, die loggen, zählen als Log-Aufrufe. D30 (4): weiterer Log an einer Stelle ist D.
- Ob eine Methode, die neben dem Loggen anderes tut, eine Hilfsmethode ist: keine Entscheidung dazu.
