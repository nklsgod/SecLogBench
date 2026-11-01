# Reproduktionsmaterial

Messprotokolle, Inventare und Notizen aus der Vorbereitung (September 2026), unverändert
aus den Arbeitsverzeichnissen übernommen. Herkunft und sha256 je Datei stehen in
[`PROVENANCE.md`](PROVENANCE.md); Prüfung mit `sha256sum -c SHA256SUMS` in diesem Ordner.
Die Dateien selbst werden nicht nachbearbeitet. Die Einordnung erfolgt ausschließlich
hier und in der Spalte „Status“ von `PROVENANCE.md`.

Führendes Entscheidungsprotokoll ist [`decisions/decisions.md`](../../decisions/decisions.md).

## Ordner und Status

| Pfad | Inhalt | Herkunft | Status |
|---|---|---|---|
| `teedy/ext4/` | Bauzeitmessung Teedy auf ext4 (`teedy-bauzeit-ext4.md`, `logs/`) | `~/repos/Teedy_LogSecBench` @ 2bd07d9e | gültige Messgrundlage (D8, D10) |
| `roller/` | Logging-Inventar Roller, Bauzeitmessung auf ext4 inkl. Dateisystemvergleich (`roller-bauzeit-ext4.md`, `logs/`) | `~/repos/roller_SecLogBench` @ 395cfa30 | gültige Messgrundlage (D8, D10) |
| `teedy/fork-notes/DECISIONS.md` | Entscheidungsprotokoll D6–D8 aus dem Teedy-Fork | Teedy-Fork @ 2bd07d9e | historisch, überholt – führend ist decisions/decisions.md (D8 hier veraltet: 19:42/17:05 nicht vergleichbar) |
| `teedy/fork-notes/AUDIT_LOG_INVENTORY.md` | Audit-Log-Inventar | Teedy-Fork @ 2bd07d9e | gültig (D7) |
| `teedy/fork-notes/TEST_DISCOVERY_REPORT.md` | Testnachweis und Anwendungsstart | Teedy-Fork @ 2bd07d9e | gültig (D6) mit Einschränkung: Testanzahl 55 überholt – maßgeblich sind 57 Tests (16+1+40) laut teedy/teedy-baseline-v1.11/00-original-test-57-of-57.log und teedy/ext4/logs/01-cold.log |
| `teedy/teedy-baseline-v1.11/` | Test- und Startprotokolle gegen v1.11 (59597e96) | Teedy-Fork @ 2bd07d9e (dort durch `.gitignore` ausgeschlossen) | gültig (D6, korrigierte Fassung) |
| `teedy/teedy-baseline/` | Baseline-Ermittlung auf Fork-Stand ee172985 inkl. `baseline.patch` (→ cc501083) | Teedy-Fork @ 2bd07d9e (dort durch `.gitignore` ausgeschlossen) | überholt (D6): Fork-Zwischenstand, nicht zitierfähig – nur zur Nachvollziehbarkeit |
| `teedy/raw-logs-windows/` | frühe Bau- und Testläufe unter `/mnt/c` | kein Repository | nicht vergleichbar (D8): Windows/NTFS, Umgebung nicht protokolliert – nur zur Nachvollziehbarkeit aufbewahrt |

Teedy steht unter GPL-2.0. `teedy/teedy-baseline/baseline.patch` ist ein Diff, keine
vollständige Quelldatei.
