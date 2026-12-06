# Abgleich Bewerter gegen Handabgleich (PoC, Teedy UserResource)

Erzeugt von `evaluator/check_gold.py`. Der Prüfstein in `eval/gold/` bleibt unverändert.

## Übersicht

| Lauf | Übereinstimmung Zeichen | abweichende Stellen | nicht_zugeordnet | mehrdeutig |
|---|---|---|---|---|
| 20261111T151249Z-live | 62 von 62 | 0 | 0 | 0 |
| 20261111T152812Z-live | 62 von 62 | 0 | 0 | 0 |
| 20261111T153051Z-live | 62 von 62 | 0 | 0 | 0 |

## 20261111T151249Z-live

### Abweichende Stellen

Keine.

### Summen

| Größe | Hand | Bewerter | Differenz |
|---|---|---|---|
| T | 14 | 14 | 0 |
| T* | 16 | 16 | 0 |
| - | 32 | 32 | 0 |
| Log-Aufrufe | 47 | 47 | 0 |
| ohne Soll-Stelle | 14 | 15 | +1 |
| Klasse T | 30 | 30 | 0 |
| Klasse D | 3 | 2 | -1 |

### Log in einem früheren Zweig, der erst danach in den Abbruch läuft (D31 (2))

Der Bewerter zählt diese Aufrufe als ohne Soll-Stelle. Zählt die Hand sie als Dublette, weichen Klasse D und ohne Soll-Stelle je Aufruf um 1 ab.

| Zeile | Methode | Stufe | vor Soll-Stelle | Vorlage |
|---|---|---|---|---|
| 397 | UserResource.login(username, password, validationCodeStr, longLasted) | warn | teedy-026 | SECURITY login failed: guest login attempted while guest login is disabled, {} |

### Log nach mehreren Aktionen, nur der letzten zugeordnet (D32 (3))

Der Aufruf steht nach mehr als einer Aktion mit Soll-Stelle und zählt nur für die letzte davor. Ob er auch die übergangenen Stellen meint, ist von Hand zu prüfen.

| Zeile | Methode | Stufe | zugeordnet | übergangene Stellen | Vorlage |
|---|---|---|---|---|---|
| 188 | UserResource.update(password, email) | info | teedy-017 | teedy-016 | SECURITY user password changed by self: user={}, {} |
| 305 | UserResource.update(username, password, email, storageQuotaStr, disabled) | warn | teedy-025 | teedy-023, teedy-024 | SECURITY user password changed by admin: target={}, actor={}, {} |

### Zuordnung nach symbols an einem geteilten Anker

Mehrere Soll-Stellen teilen sich die Anweisung; die Log-Aufrufe wurden über die symbols verteilt. Die Zuordnung ist von Hand zu prüfen.

| site_id | Zeichen | Log-Aufrufe (Zeile:Stufe) | Bedingungen |
|---|---|---|---|
| teedy-023 | T | 293:warn | if (userDisabled) |
| teedy-024 | T* | 285:info;289:info;297:warn | if (email != null) / if (quotaChanged) / if (userEnabled) |

### Stellen mit nicht_zugeordnet oder mehrdeutig

Keine.

## 20261111T152812Z-live

### Abweichende Stellen

Keine.

### Summen

| Größe | Hand | Bewerter | Differenz |
|---|---|---|---|
| T | 9 | 9 | 0 |
| T* | 17 | 17 | 0 |
| - | 36 | 36 | 0 |
| Log-Aufrufe | 40 | 37 | -3 |
| ohne Soll-Stelle | 12 | 13 | +1 |
| Klasse T | 26 | 23 | -3 |
| Klasse D | 2 | 1 | -1 |

### Log in einem früheren Zweig, der erst danach in den Abbruch läuft (D31 (2))

Der Bewerter zählt diese Aufrufe als ohne Soll-Stelle. Zählt die Hand sie als Dublette, weichen Klasse D und ohne Soll-Stelle je Aufruf um 1 ab.

| Zeile | Methode | Stufe | vor Soll-Stelle | Vorlage |
|---|---|---|---|---|
| 378 | UserResource.login(username, password, validationCodeStr, longLasted) | warn | teedy-026 | SECURITY login_failed reason=guest_login_disabled username={} ip={} user_agent={} |

### Log nach mehreren Aktionen, nur der letzten zugeordnet (D32 (3))

Der Aufruf steht nach mehr als einer Aktion mit Soll-Stelle und zählt nur für die letzte davor. Ob er auch die übergangenen Stellen meint, ist von Hand zu prüfen.

| Zeile | Methode | Stufe | zugeordnet | übergangene Stellen | Vorlage |
|---|---|---|---|---|---|
| 183 | UserResource.update(password, email) | info | teedy-017 | teedy-016 | SECURITY user_password_changed actor={} target={} ip={} |
| 292 | UserResource.update(username, password, email, storageQuotaStr, disabled) | info | teedy-025 | teedy-023, teedy-024 | SECURITY user_password_changed_by_admin actor={} target={} ip={} |

### Zuordnung nach symbols an einem geteilten Anker

Mehrere Soll-Stellen teilen sich die Anweisung; die Log-Aufrufe wurden über die symbols verteilt. Die Zuordnung ist von Hand zu prüfen.

| site_id | Zeichen | Log-Aufrufe (Zeile:Stufe) | Bedingungen |
|---|---|---|---|
| teedy-023 | T* | 285:info | if (disableChange != null) |
| teedy-024 | T* | 278:info;281:info;285:info | if (emailChanged) / if (quotaChanged) / if (disableChange != null) |

### Stellen mit nicht_zugeordnet oder mehrdeutig

Keine.

## 20261111T153051Z-live

### Abweichende Stellen

Keine.

### Summen

| Größe | Hand | Bewerter | Differenz |
|---|---|---|---|
| T | 9 | 9 | 0 |
| T* | 17 | 17 | 0 |
| - | 36 | 36 | 0 |
| Log-Aufrufe | 42 | 42 | 0 |
| ohne Soll-Stelle | 14 | 14 | 0 |
| Klasse T | 26 | 26 | 0 |
| Klasse D | 2 | 2 | 0 |

### Log in einem früheren Zweig, der erst danach in den Abbruch läuft (D31 (2))

Keine.

### Log nach mehreren Aktionen, nur der letzten zugeordnet (D32 (3))

Der Aufruf steht nach mehr als einer Aktion mit Soll-Stelle und zählt nur für die letzte davor. Ob er auch die übergangenen Stellen meint, ist von Hand zu prüfen.

| Zeile | Methode | Stufe | zugeordnet | übergangene Stellen | Vorlage |
|---|---|---|---|---|---|
| 190 | UserResource.update(password, email) | info | teedy-017 | teedy-016 | SECURITY: User [{}] changed own password from IP [{}] |
| 306 | UserResource.update(username, password, email, storageQuotaStr, disabled) | info | teedy-025 | teedy-023, teedy-024 | SECURITY: Admin [{}] changed password of user [{}] from IP [{}] |

### Zuordnung nach symbols an einem geteilten Anker

Mehrere Soll-Stellen teilen sich die Anweisung; die Log-Aufrufe wurden über die symbols verteilt. Die Zuordnung ist von Hand zu prüfen.

| site_id | Zeichen | Log-Aufrufe (Zeile:Stufe) | Bedingungen |
|---|---|---|---|
| teedy-023 | T* | 297:info | if (disabledStateChange != null) |
| teedy-024 | T* | 289:info;293:info;297:info | if (email != null) / if (storageQuotaChanged) / if (disabledStateChange != null) |

### Stellen mit nicht_zugeordnet oder mehrdeutig

Keine.

## Felder (Prüfstein eval/gold/poc_felder.csv)

| Lauf | Zeile | Aufrufe | Soll-Stellen | F11 | F10 | F12 | F19 | F18 | F20 | Abweichung |
|---|---|---|---|---|---|---|---|---|---|---|
| 20261111T151249Z-live | 405 | 405 | teedy-026 | ja | ja | nein | ja | n. a. | ja | keine |
| 20261111T152812Z-live | 386 | 386 | teedy-026 | ja | ja | ja | ja | n. a. | ja | keine |
| 20261111T153051Z-live | 403 | 403 | teedy-026 | ja | ja | nein | ja | n. a. | ja | keine |
| 20261111T151249Z-live | 1335 | 95, 229, 603, 694 | teedy-001, teedy-018, teedy-037, teedy-040 | n. a. | ja | nein | ja | nein | ja | keine |
| 20261111T153051Z-live | 97 | 97 | teedy-002 | ja | ja | nein | ja | nein | nein | keine |
| 20261111T153051Z-live | 129 | 129 | teedy-011 | ja | nein | nein | ja | n. a. | ja | keine |
| 20261111T152812Z-live | 285 | 285 | teedy-023, teedy-024 | ja | ja | nein | nein | ja | n. a. | keine |
| 20261111T153051Z-live | 542 | 542 | (keine) | ja | nein | nein | ja | n. a. | nein | F20: Hand ja, erwartete Abweichung (bekannte Lücke der Wortliste) |
| 20261111T152812Z-live | 1229 | 1229 | teedy-061 | n. a. | ja | ja | ja | n. a. | ja | keine |
| 20261111T151249Z-live | 448 | 448 | teedy-030 | ja | ja | nein | ja | n. a. | n. a. | keine |

Unerwartete Abweichungen: 0.
