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

## sites

Eine Liste von Stellen. Jede Stelle ordnet genau ein Katalogereignis genau einem
Ort im Code zu. Ein Ereignis kann mehrere Stellen haben.

| Feld | Pflicht | Bedeutung |
|---|---|---|
| `site_id` | ja | eindeutig innerhalb der Datei, z. B. `teedy-001` |
| `event_id` | ja | `id` eines Eintrags in `catalog/events.yaml` |
| `file` | ja | Pfad relativ zur Wurzel des Messbaums |
| `method` | ja | umschließende Methode (ggf. `Klasse.methode`) |
| `line` | ja | Zeilennummer im Messbaum (ganze Zahl ≥ 1) |
| `anchor` | ja | Art der Stelle: `call_site`, `branch_outcome`, `exception_handler`, `state_change`, `handler_entry` |
| `symbols` | ja | konkrete Aufhänger (Methodennamen, Klassen, Attribute); Liste, darf leer sein |
| `position` | ja | `before`, `after` oder `both` (relativ zur kritischen Operation) |
| `conditionality` | ja | `unconditional` oder `conditional` |
| `request_available` | ja | `true` oder `false`: Ist an dieser Stelle die Anfrage (Client-IP) erreichbar? Nur dann zählt die Quelladresse (F10) als Pflichtfeld (D20 (4)) |
| `derived_from` | nein | aus dem Katalog übernommen; wenn angegeben, muss es dem Katalogeintrag entsprechen |
| `note` | nein | freie Anmerkung |

## Prüfung

```
python annotations/annotation_tool.py --check          # alle annotations/*.yaml
python annotations/annotation_tool.py --check teedy.yaml
```

Geprüft wird: `event_id` existiert im Katalog, `meta.sha` stimmt mit
`targets.yaml` überein, Pflichtfelder und Wertebereiche (auch
`request_available` als `true`/`false`), `site_id` eindeutig,
`derived_from` (falls angegeben) wie im Katalog. Eine abweichende
`catalog_version` ist ein Hinweis.
