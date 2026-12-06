# Prüfsteine und Originale mit Bewerter Fassung 3

Ausgaben des Bewerters `evaluator-v3` (D42 mit Nachtrag und zweitem Nachtrag vom 06.12.2026, Ergänzung vom 07.12.2026) für die drei PoC-Läufe (`2026…-live/`), die Originaldateien (`basis/`) und den Abgleich mit der Handkodierung der PoC-Läufe (`gold/abgleich.md`, erzeugt von `evaluator/check_gold.py`). Die Ausgaben der Fassungen 1 und 2 bleiben unverändert in `eval/2026…-live/`, `eval/basis/`, `eval/gold/abgleich.md` und `eval/fassung2/`.

Gegenüber Fassung 2 ändert sich nichts: Alle Dateien sind inhaltlich gleich wie in `eval/fassung2/`, der Abgleich ergibt 0 abweichende Stellen und 0 unerwartete Abweichungen bei den Feldern.

Neu erzeugen: `evaluator/evaluate.py lauf runs/poc/<lauf> --app teedy --out eval/fassung3`, `evaluator/evaluate.py basis --app <app> --datei <datei> --out eval/fassung3`.
