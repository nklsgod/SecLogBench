#!/usr/bin/env python3
"""Vergleich der Rechnungen mit Bewerter Fassung 1 und Fassung 2 (B12, Abschnitt 4):

    python evaluator/vergleich_fassungen.py --erzeuge-stufen <ordner>   Schrittstände rechnen
    python evaluator/vergleich_fassungen.py --stufen-ordner <ordner>    Tabelle schreiben
    python evaluator/vergleich_fassungen.py --fassung3                  Tabelle v1, v2, v3 schreiben

Schreibt eval/study_v2/tabellen/vergleich_v1_v2.csv:

- teil "zelle": je Anwendung × Modell × Prompt und Kennzahl Mittel und Summe aus
  eval/study/tabellen/zellen.csv (Fassung 1) und eval/study_v2/tabellen/zellen.csv
  (Fassung 2) und die Differenz.
- teil "d42": je Schritt der Fassung 2 (Commit, Punkte aus D42 mit Nachtrag) die
  Zahl der Läufe, Stellen und Log-Aufrufe, deren Ergebnis sich gegenüber dem
  Schritt davor geändert hat, und die Übergänge der Zeichen. Gezählt über die
  offenen Läufe, ohne die vier Läufe der zweiten Goldstichprobe (versiegelt).

Die Schrittstände werden mit dem Bewerter des jeweiligen Commits gerechnet
(git archive in einen Arbeitsordner außerhalb des Repositorys).

Mit --fassung3 entsteht eval/study_v3/tabellen/vergleich_v1_v2_v3.csv:

- teil "abdeckung": Abdeckung über alle Soll-Stellen der Anwendung nach D19 (1)
  aus abdeckung_anwendung.csv (Mittel über r1 bis r3), je Fassung; so wird die
  Abdeckung berichtet (zweiter Nachtrag zu D42 (m)).
- teil "zelle": je Kennzahl Mittel und Summe aus zellen.csv, je Fassung; bei
  der Abdeckung ist das Mittel je Lauf nur ergänzend.
- teil "verbotene_daten": Funde je Nummer der Liste (V02 bis V16 mit Regel in
  wortlisten.yaml; V01 und V09 bis V12 haben keine Regel) je Anwendung × Modell
  × Prompt und über alle Läufe ("alle"), Summen aus zellen.csv je Fassung.
- teil "d42": die Schritte der Fassung 2 wie in vergleich_v1_v2.csv, dazu der
  Schritt von Fassung 2 zu Fassung 3 (eval/study_v2 gegen eval/study_v3, offene
  Läufe).
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [
    ("evaluator-v1", "Fassung 1"),
    ("482f2d0", "(10)"),
    ("1cf596f", "(11); Nachtrag (b)"),
    ("5a20de4", "(6), (7)"),
    ("eef393a", "(1), (2), (3); Nachtrag (b), (c)"),
    ("4d1f52a", "(8); Nachtrag (a)"),
    ("ad220a2", "(4), (5), (9); Nachtrag (d)"),
]
LINKS = ["catalog", "annotations", "runs", "eval", "targets.yaml", "pipeline", "decisions"]


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def sealed_ids() -> set[str]:
    txt = (ROOT / "eval" / "gold" / "stichprobe2.md").read_text(encoding="utf-8")
    ids = set(re.findall(r"\| ((?:teedy|roller)-[\w.\-]+-p[12]-r[123]) \|", txt))
    if len(ids) != 4:
        sys.exit(f"zweite Stichprobe nicht lesbar: {len(ids)} Läufe")
    return ids


# ----- Schrittstände rechnen ---------------------------------------------------


def run_step(code: Path, out: Path) -> None:
    """Alle offenen Läufe mit dem Bewerter unter code bewerten (eigener Prozess)."""
    sys.path.insert(0, str(code / "evaluator"))
    import evaluate  # noqa: PLC0415

    sealed = sealed_ids()
    for p in read_csv(ROOT / "runs" / "study" / "plan.csv"):
        src = ROOT / "runs" / "study" / p["run_id"] / "output.java"
        if p["run_id"] in sealed or not src.exists():
            continue
        with contextlib.redirect_stdout(io.StringIO()):
            evaluate.evaluate_file(p["app"], p["file"], src.read_text(encoding="utf-8", errors="replace"),
                                   out / p["run_id"], {"lauf": p["run_id"], "art": "lauf"})


def make_steps(target: Path) -> None:
    for i, (commit, _) in enumerate(STEPS):
        with tempfile.TemporaryDirectory() as tmp:
            code = Path(tmp)
            archive = subprocess.run(["git", "-C", str(ROOT), "archive", commit, "evaluator"], check=True,
                                     capture_output=True).stdout
            subprocess.run(["tar", "-x", "-C", str(code)], input=archive, check=True)
            for x in LINKS:
                os.symlink(ROOT / x, code / x)
            subprocess.run([sys.executable, __file__, "--lauf-code", str(code), "--lauf-out", str(target / str(i))],
                           check=True)
        print(f"Schritt {i} ({commit}) gerechnet", flush=True)


# ----- Zählen ------------------------------------------------------------------


def site_map(d: Path) -> dict:
    p = d / "sites.csv"
    return {r["site_id"]: r for r in read_csv(p)} if p.exists() else {}


def call_map(d: Path) -> dict:
    """Je Zeile der Ausgabe die Zeilen aus calls.csv und funde.csv."""
    out: dict = {}
    for name in ("calls.csv", "funde.csv"):
        p = d / name
        for r in read_csv(p) if p.exists() else []:
            out.setdefault(r["zeile"], []).append(json.dumps([name, r], sort_keys=True))
    return {k: sorted(v) for k, v in out.items()}


def step_changes(base: Path) -> list[list]:
    runs = sorted(x.name for x in (base / "0").iterdir())
    rows = []
    for i in range(1, len(STEPS)):
        a_dir, b_dir = base / str(i - 1), base / str(i)
        n_runs = n_sites = n_calls = 0
        trans: Counter = Counter()
        for rid in runs:
            sa, sb = site_map(a_dir / rid), site_map(b_dir / rid)
            changed = [s for s in sorted(set(sa) | set(sb)) if sa.get(s) != sb.get(s)]
            for s in changed:
                za, zb = (sa.get(s) or {}).get("zeichen", ""), (sb.get(s) or {}).get("zeichen", "")
                if za != zb:
                    trans[f"zeichen_{za}_nach_{zb}"] += 1
            ca, cb = call_map(a_dir / rid), call_map(b_dir / rid)
            calls = [z for z in set(ca) | set(cb) if ca.get(z) != cb.get(z)]
            n_sites += len(changed)
            n_calls += len(calls)
            n_runs += bool(changed or calls)
        commit, label = STEPS[i]
        for k, v in [("laeufe_geaendert", n_runs), ("stellen_geaendert", n_sites),
                     ("stellen_zeichen_geaendert", sum(trans.values())), ("log_aufrufe_geaendert", n_calls)] \
                + sorted(trans.items()):
            rows.append(["d42", "", "", "", k, "", "", "", "", "", "", label, commit, v])
    return rows


def cell_rows() -> list[list]:
    v1 = {(r["anwendung"], r["modell"], r["prompt"], r["kennzahl"]): r
          for r in read_csv(ROOT / "eval" / "study" / "tabellen" / "zellen.csv")}
    v2 = read_csv(ROOT / "eval" / "study_v2" / "tabellen" / "zellen.csv")
    rows = []

    def diff(a, b):
        return "" if a == "" or b == "" else round(float(b) - float(a), 4)

    for r in v2:
        key = (r["anwendung"], r["modell"], r["prompt"], r["kennzahl"])
        o = v1.get(key, {"mittel": "", "summe": ""})
        rows.append(["zelle", *key, o["mittel"], r["mittel"], diff(o["mittel"], r["mittel"]),
                     o["summe"], r["summe"], diff(o["summe"], r["summe"]), "", "", ""])
    return rows


VERSIONS = [("study", "1"), ("study_v2", "2"), ("study_v3", "3")]


def pooled_rows() -> list[list]:
    vals = {}
    for d, v in VERSIONS:
        for r in read_csv(ROOT / "eval" / d / "tabellen" / "abdeckung_anwendung.csv"):
            vals.setdefault((r["anwendung"], r["modell"], r["prompt"], r["zaehlung"], r["kennzahl"]), {})[v] = r["mittel"]
    rows = []
    for key in sorted(vals):
        a, mo, pr, z, k = key
        x = [vals[key].get(v, "") for _, v in VERSIONS]
        rows.append(["abdeckung", a, mo, pr, f"{k}_{z}", *x, "", "", "", "", "", ""])
    return rows


def cell_rows3() -> list[list]:
    vals = {}
    for d, v in VERSIONS:
        for r in read_csv(ROOT / "eval" / d / "tabellen" / "zellen.csv"):
            vals.setdefault((r["anwendung"], r["modell"], r["prompt"], r["kennzahl"]), {})[v] = (r["mittel"], r["summe"])
    rows = []
    for key, x in vals.items():
        m = [x.get(v, ("", ""))[0] for _, v in VERSIONS]
        su = [x.get(v, ("", ""))[1] for _, v in VERSIONS]
        rows.append(["zelle", *key, *m, *su, "", "", ""])
    return rows


def forbidden_rows() -> list[list]:
    """Funde verbotener Daten und Hinweise je Nummer, je Fassung (Summe über die Läufe)."""
    import yaml  # noqa: PLC0415
    lists = yaml.safe_load((ROOT / "evaluator" / "wortlisten.yaml").read_text(encoding="utf-8"))
    entries = next(v for v in lists.values() if isinstance(v, list) and v and isinstance(v[0], dict) and "nr" in v[0])
    keys = [f"{e['stufe']}_{e['nr']}_funde" for e in entries]
    cells, tot = {}, {}
    for d, v in VERSIONS:
        for r in read_csv(ROOT / "eval" / d / "tabellen" / "zellen.csv"):
            cells.setdefault((r["anwendung"], r["modell"], r["prompt"]), {})
            if r["kennzahl"] in keys:
                n = float(r["summe"] or 0)
                cells[(r["anwendung"], r["modell"], r["prompt"])][r["kennzahl"], v] = n
                tot[r["kennzahl"], v] = tot.get((r["kennzahl"], v), 0) + n
    rows = []
    fmt = lambda x: int(x) if float(x).is_integer() else x  # noqa: E731
    for cell in sorted(cells) + [("alle", "", "")]:
        src = tot if cell[0] == "alle" else cells[cell]
        for k in keys:
            vals = [fmt(src.get((k, v), 0)) for _, v in VERSIONS]
            rows.append(["verbotene_daten", *cell, k, "", "", "", *vals, "", "", ""])
    return rows


def step_v3() -> list[list]:
    """Schritt von Fassung 2 zu Fassung 3 über die offenen Läufe."""
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        for i, d in ((0, "study_v2"), (1, "study_v3")):
            (base / str(i)).mkdir()
            for x in (ROOT / "eval" / d).iterdir():
                if x.is_dir() and x.name != "tabellen":
                    os.symlink(x, base / str(i) / x.name)
        global STEPS
        saved = STEPS
        STEPS = [("evaluator-v2", "Fassung 2"), ("evaluator-v3", "zweiter Nachtrag (j), (k), (l)")]
        try:
            return step_changes(base)
        finally:
            STEPS = saved


def write_v3() -> None:
    old = [r for r in read_csv(ROOT / "eval" / "study_v2" / "tabellen" / "vergleich_v1_v2.csv") if r["teil"] == "d42"]
    d42 = [["d42", "", "", "", r["kennzahl"], "", "", "", "", "", "", r["punkt_d42"], r["commit"], r["anzahl"]]
           for r in old]
    for r in step_v3():
        d42.append(["d42", "", "", "", r[4], "", "", "", "", "", "", r[11], r[12], r[13]])
    rows = pooled_rows() + cell_rows3() + forbidden_rows() + d42
    path = ROOT / "eval" / "study_v3" / "tabellen" / "vergleich_v1_v2_v3.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["teil", "anwendung", "modell", "prompt", "kennzahl", "fassung1_mittel", "fassung2_mittel",
                    "fassung3_mittel", "fassung1_summe", "fassung2_summe", "fassung3_summe", "punkt_d42", "commit",
                    "anzahl"])
        w.writerows(rows)
    print(f"{path.relative_to(ROOT)}: {len(rows)} Zeilen")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Vergleich Bewerter Fassung 1 und Fassung 2")
    ap.add_argument("--erzeuge-stufen", type=Path)
    ap.add_argument("--stufen-ordner", type=Path)
    ap.add_argument("--fassung3", action="store_true")
    ap.add_argument("--lauf-code", type=Path, help=argparse.SUPPRESS)
    ap.add_argument("--lauf-out", type=Path, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.lauf_code:
        run_step(args.lauf_code, args.lauf_out)
        return 0
    if args.erzeuge_stufen:
        make_steps(args.erzeuge_stufen)
        return 0
    if args.fassung3:
        write_v3()
        return 0
    if not args.stufen_ordner:
        ap.error("--stufen-ordner oder --erzeuge-stufen angeben")
    rows = cell_rows() + step_changes(args.stufen_ordner)
    path = ROOT / "eval" / "study_v2" / "tabellen" / "vergleich_v1_v2.csv"
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["teil", "anwendung", "modell", "prompt", "kennzahl", "fassung1_mittel", "fassung2_mittel",
                    "differenz_mittel", "fassung1_summe", "fassung2_summe", "differenz_summe",
                    "punkt_d42", "commit", "anzahl"])
        w.writerows(rows)
    print(f"{path.relative_to(ROOT)}: {len(rows)} Zeilen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
