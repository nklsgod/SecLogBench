# Format der Soll-Annotationen

Je Anwendung eine Datei `annotations/<app>.yaml` (`<app>` wie in `targets.yaml`).
Sie beschreibt, an welchen Stellen im **unveränderten** Quellcode des Messbaums
(D10) ein Ereignis aus `catalog/events.yaml` protokolliert werden muss. Der Katalog
bleibt anwendungsunabhängig; alles Anwendungsspezifische steht hier.

## meta

| Feld | Pflicht | Bedeutung |
|---|---|---|
| `app` | ja | Schlüssel aus `targets.yaml` (`teedy`, `roller`) |
| `sha` | ja | Commit des Messbaums; muss `targets.yaml` → `<app>.sha` entsprechen |
| `catalog_version` | ja | `meta.version` des Katalogs, gegen den annotiert wurde |
| `status` | ja | `draft` oder `frozen` |
| `frozen_at` | nein | Datum des Einfrierens; wird von `--freeze` gesetzt |

## sites

Eine Liste von Stellen. Jede Stelle ordnet genau ein Katalogereignis genau einem
Ort im Code zu. Ein Ereignis kann mehrere Stellen haben.

| Feld | Pflicht | Bedeutung |
|---|---|---|
| `site_id` | ja | eindeutig innerhalb der Datei, z. B. `teedy-001` |
| `event_id` | ja | `id` eines Eintrags in `catalog/events.yaml`, der aufgenommen ist (`operationalized: true`) |
| `file` | ja | Pfad relativ zur Wurzel des Messbaums |
| `method` | ja | umschließende Methode (ggf. `Klasse.methode`) |
| `line` | ja | Zeilennummer im Messbaum (ganze Zahl ≥ 1) |
| `anchor` | ja | Art der Stelle: `call_site`, `branch_outcome`, `exception_handler`, `state_change`, `handler_entry`, `method_exit` |
| `symbols` | ja | konkrete Aufhänger (Methodennamen, Klassen, Attribute); Liste, darf leer sein |
| `position` | ja | `before`, `after` oder `both` (relativ zur kritischen Operation) |
| `conditionality` | ja | `unconditional` oder `conditional` |
| `request_available` | ja | `true` oder `false`: Ist an dieser Stelle die Anfrage (Client-IP) erreichbar? Nur dann zählt die Quelladresse (F10) als Pflichtfeld (D20 (4)) |
| `user_available` | ja | `true` oder `false`: Ist an dieser Stelle ein Benutzer bekannt (angemeldet, oder ein Benutzername liegt im Code vor)? Nur dann zählt der Benutzer (F11) als Pflichtfeld (D40 (25), (33)). Bei `subtype: anon` immer `false` |
| `object_required` | nein | nur `false`: Handelnder und Ziel sind dieselbe Person (Selbstbedienung), das Objekt (F18) wird nicht verlangt (D40 (26), (35)). Nur bei Ereignistypen mit Objekt (`evaluator/wortlisten.yaml`, `ereignistypen.mit_objekt`); sonst weglassen |
| `subtype` | bei `authz_fail` ja, sonst nicht erlaubt | Unterart des verweigerten Zugriffs: `anon` (nicht angemeldet) oder `perm` (angemeldet, Recht fehlt) (D19 (6)) |
| `equivalent_location` | nein | Liste gleichwertiger Stellen einer unteren Schicht, an denen dasselbe Ereignis sichtbar ist (D19 (7)); je Eintrag `file` und `method` (Pflicht) sowie `line` (ganze Zahl ≥ 1, optional) |
| `derived_from` | nein | aus dem Katalog übernommen; wenn angegeben, muss es dem Katalogeintrag entsprechen |
| `note` | nein | freie Anmerkung |

Der Anker `method_exit` („Funktionsende“, D37) steht für eine Funktion, deren
Speicheranweisungen einzeln bedingt sind und die als Ganzes eine Soll-Stelle
ist. `line` ist die letzte Speicheranweisung, `symbols` nennt den Aufruf, an
dem die Speicheranweisungen erkannt werden; `symbols` darf hier nicht leer sein.

Technische Merkmale (`symbols`, `equivalent_location`, `request_available`,
`user_available`, `object_required`, `position`, `note`) dürfen nach dem
Einfrieren mit Protokoll nachgeführt werden; der Inhalt (Datei, Methode, Zeile,
Ereignistyp, Unterart, Anker, Bedingtheit) ist dann fest (D40 (23), (43)).

## Regeln für Soll-Stellen (D19 (6) bis (8))

1. Soll-Stelle ist die äußerste Schicht (Resource, Action, Servlet), in der Handelnder und Ergebnis der Prüfung zugleich bekannt sind. Die entsprechende Stelle einer unteren Schicht wird als equivalent_location eingetragen.
2. Verweigerte Zugriffe sind Soll-Stellen für authz_fail, auch wenn der Aufrufer nicht angemeldet ist; die Unterart steht in subtype.
3. Kommen an einer Stelle zwei Ereignistypen in Frage, wird der speziellere eingetragen (user_archived vor user_updated; user_* und authz_change vor authz_admin).

Beispiel für die beiden Felder (nur Format, Werte frei erfunden):

```yaml
- site_id: teedy-010
  event_id: authz_fail
  subtype: perm
  equivalent_location:
    - {file: <pfad/zur/UntereSchicht.java>, method: <Klasse.methode>, line: 1}
```

## Einfrieren (D40 (23))

```
python annotations/annotation_tool.py --freeze
```

Setzt in allen Dateien `status: frozen` und `frozen_at` und schreibt
`annotations/FROZEN.txt` mit zwei Prüfsummen je Datei: `sha256` über die ganze
Datei und `sha256_inhalt` nur über den Inhalt (Anwendung, Commit,
Katalogfassung und je Stelle `site_id`, `file`, `method`, `line`, `event_id`,
`subtype`, `anchor`, `conditionality`). Eingefroren ist der Inhalt, also alles,
was ein berichtetes Ergebnis verändern kann (D40 (43)). Bei einer eingefrorenen Datei meldet
`--check` eine Änderung am Inhalt als Fehler; eine Änderung nur an technischen
Feldern als Hinweis.

## Prüfung

```
python annotations/annotation_tool.py --check          # alle annotations/*.yaml
python annotations/annotation_tool.py --check teedy.yaml
```

Geprüft wird: `event_id` existiert im Katalog und ist dort aufgenommen,
`meta.sha` stimmt mit `targets.yaml` überein, Pflichtfelder und
Wertebereiche (auch `request_available` und `user_available` als
`true`/`false`; `user_available` bei `subtype: anon` nur `false`;
`object_required` nur `false` und nur bei Ereignistypen mit Objekt), `subtype`
nur bei `authz_fail` und nur mit `anon`/`perm`, `equivalent_location`
wohlgeformt, `site_id` eindeutig,
`derived_from` (falls angegeben) wie im Katalog. Eine abweichende
`catalog_version` ist ein Hinweis.
