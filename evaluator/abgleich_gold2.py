"""Abgleich der Handprüfung der zweiten Goldstichprobe mit dem Bewerter Fassung 3.

Liest eval/gold/hand2/ und eval/study_gold2_v3_versiegelt/ und schreibt die
Listen und einen Bericht nach eval/gold/abgleich2_v3/. Verglichen wird mit den
Funktionen aus evaluator/abgleich_gold.py, also genauso wie bei den zwölf Läufen
der ersten Stichprobe. Der Bericht stellt die Übereinstimmung der vier Läufe
neben die der zwölf Läufe mit Fassung 3 (eval/study_v3/). Ändert nichts am
Bewerter und deutet keine Abweichung.

    python evaluator/abgleich_gold2.py
"""
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import abgleich_gold as ag  # noqa: E402

ROOT = ag.ROOT
HAND2 = ROOT / "eval" / "gold" / "hand2"
SEALED2 = ROOT / "eval" / "study_gold2_v3_versiegelt"
OUT2 = ROOT / "eval" / "gold" / "abgleich2_v3"


def runs_in(hand: Path) -> list[str]:
    return sorted(p.name[: -len("_stellen.csv")] for p in hand.glob("*_stellen.csv"))


def analyse_with(hand: Path, tool: Path, runs: list[str]) -> dict:
    old = ag.HAND
    ag.HAND = hand
    try:
        return ag.analyse(tool, runs)
    finally:
        ag.HAND = old


def pct(n, k):
    return f"{100 * k / n:.1f} %".replace(".", ",") if n else "–"


def write_report(runs4, d4, d12) -> None:
    L = ["# Abgleich der zweiten Goldstichprobe mit dem Bewerter Fassung 3", "",
         "Erzeugt von `evaluator/abgleich_gold2.py` aus `eval/gold/hand2/` und `eval/study_gold2_v3_versiegelt/` "
         "(Fassung 3, Tag `evaluator-v3`). Nur Zählung und Beschreibung, keine Einordnung.", "",
         "Zum Vergleich stehen daneben die zwölf Läufe der ersten Stichprobe mit Fassung 3 (`eval/gold/hand/` und "
         "`eval/study_v3/`, wie in `eval/gold/abgleich_v3/`). Die zwölf Läufe haben zur Berichtigung gedient, die vier "
         "Läufe nicht (D42 (13)).", "",
         "## So wurde verglichen", "",
         "Mit denselben Funktionen wie in `evaluator/abgleich_gold.py` und deshalb wie in `eval/gold/abgleich/bericht.md`:", "",
         "- „T*“ in der Spalte „Klasse“ gilt als „T“. Groß- und Kleinschreibung gilt als gleich.",
         "- Logs werden über die Zeile in `output.java` zugeordnet.",
         "- Mängel werden nur verglichen, wo beide Seiten T oder T* haben.",
         "- Felder werden nur verglichen, wo von Hand ja oder nein steht. „alle“ zählt das „n. a.“ des Bewerters "
         "als ungleich, „verlangt“ lässt diese Einträge weg (übriger Teil in `abweichungen_logs_nicht_verlangt.csv`).",
         "- Verbotene Daten: verglichen wird die Stufe (ja, Hinweis, nein). Mitgeloggte Ausnahmeobjekte führt der "
         "Bewerter hier nicht.",
         "- Zeileninjektion: je Log die höchste Einstufung (belegt vor vermutet vor nein). V17b ist ein eigenes Merkmal.",
         "- Zeilen mit einer Notiz zum Rumpf einer Hilfsmethode (hier „Rumpf der Hilfsmethode“) und Zeilen mit dem "
         "Vermerk „kein Log, D42 (11)“ zählen nicht mit; sie stehen in `rumpf_hilfsmethode.csv` und `kein_log.csv`.", "",
         "## Übereinstimmung je Merkmal: vier Läufe neben zwölf Läufen", "",
         "| Merkmal | verglichen (4) | gleich (4) | Anteil (4) | Abweichungen (4) | verglichen (12) | gleich (12) | Anteil (12) |",
         "|---|---|---|---|---|---|---|---|"]
    for f in d4["order"]:
        n4, k4 = d4["agree"]["alle", f]
        n12, k12 = d12["agree"]["alle", f]
        L.append(f"| {f} | {n4} | {k4} | {pct(n4, k4)} | {n4 - k4} | {n12} | {k12} | {pct(n12, k12)} |")
    L += ["", "## Anteil gleich je Lauf", "",
          "| Lauf | Zeichen | Mängel | Klasse | Felder (verlangt) | verbotene Daten | Zeileninjektion |",
          "|---|---|---|---|---|---|---|"]
    for r in runs4:
        cells = [f"{d4['agree'][r, f][1]} von {d4['agree'][r, f][0]}"
                 for f in ("Zeichen der Stelle", "Mängel der Stelle", "Klasse", "Felder gesamt (verlangt)",
                           "verbotene Daten", "Zeileninjektion")]
        L.append(f"| {r} | " + " | ".join(cells) + " |")
    L += ["", "## Werte von Hand gegen Werte des Bewerters", "", "| Merkmal | Hand | Bewerter | Anzahl |", "|---|---|---|---|"]
    for (f, a, b), n in sorted(d4["cross"].items(), key=lambda x: (x[0][0], -x[1], x[0])):
        if f != "Soll-Stelle":
            L.append(f"| {f} | {a} | {b} | {n} |")
    for f in ag.FIELDS:
        for (a, b), n in sorted(d4["crossfield"][f].items()):
            L.append(f"| {f} (verlangt) | {a} | {b} | {n} |")
    L += ["", "## Die zehn häufigsten Muster", "",
          "Ein Muster ist: gleiches Merkmal, gleicher Wert von Hand, gleicher Wert des Bewerters "
          "(bei „Soll-Stelle“: nur ob eine Kennung steht). Gezählt werden die Zeilen aus "
          "`abweichungen_stellen.csv` und `abweichungen_logs.csv`.", ""]
    pat = defaultdict(list)
    for r in d4["dev_s"]:
        pat[ag.pattern_key("Stelle", r)].append(r)
    for r in d4["dev_l"]:
        pat[ag.pattern_key("Log", r)].append(r)
    top = sorted(pat.items(), key=lambda x: (-len(x[1]), x[0]))[:10]
    for i, ((kind, f, a, b), rs) in enumerate(top, 1):
        where = Counter(r[0] for r in rs).most_common()
        what = "bei der Stelle" if kind == "Stelle" else "beim Log"
        if kind == "Log":
            extra = f"; {sum(r[9].startswith('hilfsmethode') for r in rs)} davon sind Aufrufe einer Hilfsmethode"
        else:
            extra = f"; bei {sum('ueber_hilfsmethode' in r[8] for r in rs)} davon setzt der Bewerter die Marke ueber_hilfsmethode"
        L.append(f"{i}. {f} {what}: von Hand „{a}“, Bewerter „{b}“, {len(rs)}-mal "
                 f"({', '.join(f'{x}: {n}' for x, n in where)}){extra}.")
    if not top:
        L.append("Keine Abweichungen.")
    c4, c12 = ag.muster_counts(d4), ag.muster_counts(d12)
    L += ["", "## Muster aus `eval/gold/abgleich/muster.md`", "",
          "Gezählt wie dort, für die vier Läufe und zum Vergleich für die zwölf Läufe mit Fassung 3.", "",
          "| Muster | Merkmal | Hand | Bewerter | vier Läufe | zwölf Läufe |", "|---|---|---|---|---|---|"]
    for nr, kind, f, a, b in ag.MUSTER:
        k = (kind, f, a, b)
        L.append(f"| {nr} | {f} ({kind}) | {a} | {b} | {c4[k]} | {c12[k]} |")
    L.append(f"| – | Logs nur von Hand | | | {c4['nur Hand']} | {c12['nur Hand']} |")
    L.append(f"| – | Logs nur beim Bewerter | | | {c4['nur Bewerter']} | {c12['nur Bewerter']} |")
    known = {(kind, f, a, b) for _, kind, f, a, b in ag.MUSTER}
    rest4 = sum(v for k, v in c4.items() if isinstance(k, tuple) and k not in known)
    rest12 = sum(v for k, v in c12.items() if isinstance(k, tuple) and k not in known)
    L.append(f"| – | übrige Abweichungen (kein Muster 1–10) | | | {rest4} | {rest12} |")
    one = d4["one_side"]
    c = Counter((r[0], r[2]) for r in one)
    L += ["", "## Logs, die nur auf einer Seite stehen", "",
          f"{len(one)} Logs, einzeln in `logs_nur_auf_einer_seite.csv`."]
    rows = [f"| {r} | {c[r, 'Hand']} | {c[r, 'Bewerter']} |" for r in runs4 if c[r, "Hand"] or c[r, "Bewerter"]]
    if rows:
        L += ["", "| Lauf | nur von Hand | nur beim Bewerter |", "|---|---|---|", *rows]
    body = d4["body"]
    L += ["", "## Zeilen im Rumpf einer Hilfsmethode", "",
          f"{len(body)} Zeilen, nicht als Abweichung gezählt, einzeln in `rumpf_hilfsmethode.csv`. "
          f"{sum(r[2] == 'ja' for r in body)} davon führt auch der Bewerter als eigenen Log-Aufruf.", "",
          "## Läufe, in deren Vorlage Aufrufzeilen von Hilfsmethoden fehlen", "",
          "Aufrufe, die der Bewerter als Log-Aufruf über eine Hilfsmethode zählt und die nicht in der Vorlage stehen:", ""]
    L += [f"- {r}: {len(v)} ({', '.join(f'Z. {z} {m}' for z, m in v)})" for r, v in sorted(d4["helper"].items())] or ["Keine."]
    if d4["no_log"]:
        L += ["", "## Zeilen mit dem Vermerk „kein Log, D42 (11)“", "",
              f"{len(d4['no_log'])} {'Zeile' if len(d4['no_log']) == 1 else 'Zeilen'}, nicht als Abweichung gezählt, "
              "einzeln in `kein_log.csv`. "
              f"{sum(r[2] == 'ja' for r in d4['no_log'])} davon führt der Bewerter als eigenen Log-Aufruf."]
    L.append("")
    (OUT2 / "bericht.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


def main() -> None:
    runs4 = runs_in(HAND2)
    if sorted(p.name for p in SEALED2.iterdir() if p.is_dir()) != runs4:
        sys.exit("Läufe von Hand und Bewerter sind nicht dieselben.")
    runs12 = runs_in(ag.HAND)
    d4 = analyse_with(HAND2, SEALED2, runs4)
    d12 = analyse_with(ag.HAND, ag.TOOL_V3, runs12)
    ag.write_lists(OUT2, runs4, d4)
    write_report(runs4, d4, d12)


if __name__ == "__main__":
    main()
