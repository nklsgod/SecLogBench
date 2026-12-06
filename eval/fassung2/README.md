# Prüfsteine und Originale mit Bewerter Fassung 2

Ausgaben des Bewerters `evaluator-v2` (D42 mit Nachtrag vom 06.12.2026) für die drei PoC-Läufe (`2026…-live/`), die Originaldateien (`basis/`) und den Abgleich mit der Handkodierung der PoC-Läufe (`gold/abgleich.md`, erzeugt von `evaluator/check_gold.py`). Die Ausgaben der Fassung 1 bleiben unverändert in `eval/2026…-live/`, `eval/basis/` und `eval/gold/abgleich.md`.

Gegenüber Fassung 1 geändert (D42 (11) und (7)):

- `20261111T152812Z-live`: `checkAdmin` ist keine Hilfsmethode; die Stellen teedy-002, -019, -038 und -041 werden vom Log in Zeile 1274 getroffen und bleiben T*. Log-Aufrufe 40 → 37, Klasse T 26 → 23, ein V17a „vermutet“ in Zeile 1274. Die Zeichen der Stellen bleiben gleich.
- `20261111T151249Z-live`: vier Stellen über `logIfNotAdmin` mit der Marke `bedingung_in_hilfsmethode`.
- `basis/roller/Register`: Der Log in `sendActivationMailIfNeeded` zählt in Zeile 287 statt über den Aufruf in Zeile 235, weiter ohne Soll-Stelle.

Neu erzeugen: `evaluator/evaluate.py lauf runs/poc/<lauf> --app teedy --out eval/fassung2`, `evaluator/evaluate.py basis --app <app> --datei <datei> --out eval/fassung2`.
