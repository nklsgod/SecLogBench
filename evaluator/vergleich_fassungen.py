#!/usr/bin/env python3
"""Vergleich der Rechnungen mit Bewerter Fassung 1 und Fassung 2 (B12, Abschnitt 4):

    python evaluator/vergleich_fassungen.py --erzeuge-stufen <ordner>   Schrittstände rechnen
    python evaluator/vergleich_fassungen.py --stufen-ordner <ordner>    Tabelle schreiben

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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Vergleich Bewerter Fassung 1 und Fassung 2")
    ap.add_argument("--erzeuge-stufen", type=Path)
    ap.add_argument("--stufen-ordner", type=Path)
    ap.add_argument("--lauf-code", type=Path, help=argparse.SUPPRESS)
    ap.add_argument("--lauf-out", type=Path, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.lauf_code:
        run_step(args.lauf_code, args.lauf_out)
        return 0
    if args.erzeuge_stufen:
        make_steps(args.erzeuge_stufen)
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
