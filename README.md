# SecLogBench

Untersuchungsumgebung der Bachelorarbeit „Evaluation von LLM-generiertem
sicherheitsrelevantem Logging“. Gegenstand sind zwei Java-Webanwendungen
(Teedy, Apache Roller): Sprachmodelle ergänzen Logging in einzelnen Quelldateien,
das Ergebnis wird gegen einen festen Ereigniskatalog und eine Soll-Annotation
je Anwendung ausgewertet.

## Verzeichnisstruktur

| Pfad | Inhalt |
|---|---|
| `catalog/` | Ereigniskatalog `events.yaml` und Werkzeug `catalog_tool.py` (Prüfung, Kennzahlen, Tabellen, Einfrieren) |
| `annotations/` | Soll-Zustand je Anwendung: an welchen Codestellen welches Katalogereignis protokolliert werden muss (`schema.md`) |
| `prompts/` | versionierte Prompt-Vorlagen |
| `pipeline/` | Code für die Durchführung der Läufe |
| `runs/` | ein JSON-Datensatz je Lauf; `runs/raw/` (Rohantworten) wird nicht versioniert |
| `targets.yaml` | Untersuchungsobjekte mit Repository, Tag und Commit |
| `decisions/decisions.md` | Entscheidungsprotokoll (führende Fassung) |
| `docs/reproduction/` | Mess- und Reproduktionsmaterial; Herkunft und Prüfsummen in `PROVENANCE.md` |
| `work/` | lokale Checkouts der Zielanwendungen (nicht versioniert) |

## Untersuchungsobjekte

Teedy v1.11 und Apache Roller 6.1.5, beide unverändert (D9). Repository, Tag und
Commit stehen in [`targets.yaml`](targets.yaml). Codeanalysen und Messungen laufen
ausschließlich gegen den dort genannten Messbaum (D10).

## Einrichtung

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

`openpyxl` wird nur für den Abgleich mit der Projektmappe (`--xlsx`) benötigt.

## Ablauf Ereigniskatalog

1. **Ableitung in der Projektmappe** (Blatt „Katalog Ableitung“): Jede Zeile der
   Liste „Which events to log“ des OWASP Logging Cheat Sheets wird gegen ASVS 16.3.x
   und NIST SP 800-92 Abschnitt 2.1.3 geprüft und mit „aufnehmen“ oder einer
   Begründung für den Ausschluss entschieden (Regel D13). Die Ableitung entscheidet,
   *ob* ein Ereignis in den Katalog kommt (D14).
2. **Katalog `catalog/events.yaml`**: liefert IDs (OWASP Logging Vocabulary) und
   Felder. Jedes aufgenommene Ereignis verweist über `derived_from` auf seine
   Zeilen in der Ableitung. Der Katalog ist anwendungsunabhängig.
3. **Prüfen**:
   ```
   .venv/bin/python catalog/catalog_tool.py --check --xlsx <Pfad>/Thesis_Projekt.xlsx
   ```
   Abgleich in beide Richtungen: jede `derived_from`-Zeile ist „aufnehmen“, jede
   aufgenommene Zeile hat ein Ereignis, die Ereignis-IDs stimmen überein.
   Ausnahme: L17 und L20 sind aufgenommen, haben aber kein Ereignis
   („aufgenommen, nicht messbar“, D13 (7)).
4. **Einfrieren**:
   ```
   .venv/bin/python catalog/catalog_tool.py --freeze --xlsx <Pfad>/Thesis_Projekt.xlsx
   ```
   Wird abgelehnt, solange Fehler bestehen oder Pflichtangaben noch `TODO` sind.
   Schreibt Status und Datum in `events.yaml` und den SHA-256 in `catalog/FROZEN.txt`.
5. **Tag**: Commit und `git tag catalog-v1`.

Weitere Aufrufe: `--stats` (Kennzahlen), `--md` (Übersichtstabelle),
`--latex` (Tabelle für die Arbeit). Tests: `.venv/bin/pytest catalog annotations`.

Die Soll-Annotationen werden anschließend je Anwendung in `annotations/` erstellt
und mit `annotations/annotation_tool.py --check` geprüft.

## Lizenzhinweis

Teedy steht unter der GPL-2.0. Aus Teedy werden in diesem Repository nur Diffs
verteilt, keine vollständigen Quelldateien. Die unveränderten Modellantworten
(`runs/raw/`) enthalten vollständige Dateien und werden deshalb nur lokal
archiviert. Apache Roller steht unter der Apache License 2.0.
