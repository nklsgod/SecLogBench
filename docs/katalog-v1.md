| ID | Ereignis | Herleitung (derived_from) | Pos. | Bed. | Pflichtfelder | Op. | Prio |
|---|---|---|---|---|---|---|---|
| `authn_login_success` | Erfolgreiche Anmeldung | L03 | after | unconditional | userid | ja | 1 |
| `authn_login_fail` | Fehlgeschlagene Anmeldung | L03 | after | unconditional | userid | ja | 1 |
| `authn_login_fail_max` | Maximale Fehlversuche erreicht | L03 | after | unconditional | userid, maxlimit | ja | 1 |
| `authn_login_lock` | Konto gesperrt | L03 | after | unconditional | userid, reason | ja | 1 |
| `authn_password_change` | Passwort geaendert | L03 | after | unconditional | userid | ja | 1 |
| `authn_password_change_fail` | Passwortaenderung fehlgeschlagen | L03 | after | unconditional | userid | ja | 1 |
| `authn_token_reuse` | Wiederverwendung eines widerrufenen Tokens | L03 | after | unconditional | userid, tokenid | ja | 1 |
| `authz_fail` | Fehlgeschlagene Autorisierung | L04 | after | unconditional | userid, resource | ja | 1 |
| `authz_change` | Aenderung von Berechtigungen | L08 | after | unconditional | userid, from, to | ja | 1 |
| `authz_admin` | Administrative Handlung | L09 | after | unconditional | userid, event | ja | 1 |
| `excess_rate_limit_exceeded` | Anfragelimit ueberschritten | L21 | after | unconditional | userid, max | ja | 1 |
| `input_validation_fail` | Eingabepruefung fehlgeschlagen | L01 | after | unconditional | fields, userid | ja | 1 |
| `input_validation_discrete_fail` | Ungueltiger Wert aus fester Wertemenge | L01 | after | unconditional | field, userid | ja | 1 |
| `malicious_extraneous` | Unerwartetes Eingabefeld | L01 | after | unconditional | userid_or_ip, inputname, useragent | ja | 1 |
| `sequence_fail` | Verletzung des Ablaufs | L19 | after | unconditional | userid | ja | 1 |
| `sys_crash` | Unerwarteter Systemfehler | L06 | after | unconditional | reason | ja | 1 |
| `user_created` | Benutzerkonto angelegt | L08 | after | unconditional | userid, newuserid, attributes | ja | 1 |
| `user_updated` | Benutzerkonto geaendert | L08 | after | unconditional | userid, onuserid, attributes | ja | 1 |
| `user_archived` | Benutzerkonto archiviert | L08 | after | unconditional | userid, onuserid | ja | 1 |
| `user_deleted` | Benutzerkonto geloescht | L08 | after | unconditional | userid, onuserid | ja | 1 |
