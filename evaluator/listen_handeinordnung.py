#!/usr/bin/env python3
"""Listen zur Handeinordnung aus der Rechnung mit Bewerter Fassung 2 (D42 (12), (15)):

    python evaluator/listen_handeinordnung.py [--fassung 3]

Ohne Angabe aus der Rechnung mit Fassung 2 (eval/study_v2/), mit --fassung 3 aus
eval/study_v3/ (Bewerter Fassung 3).

- eval/study_v2/tabellen/nicht_zugeordnet.csv: nicht zugeordnete Soll-Stellen
  mit den Zeilen der Kandidaten in der Ausgabe und leeren Spalten für die
  Handeinordnung.
- eval/study_v2/tabellen/stichprobe_e_s.csv: 60 Codestellen ohne Soll-Stelle
  für die Klassen E und S, geschichtet nach Datei, anteilig, mindestens eine
  je Datei, Zufallswert 20261206, mit einem Beispiel-Log je Codestelle.

Die vier Läufe der zweiten Goldstichprobe (eval/gold/stichprobe2.md) sind
versiegelt: Sie erscheinen in keiner Liste mit Werten und liefern kein Beispiel.
Der Bewerter wird nur gelesen, nicht verändert.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import auswertung_studie as au  # noqa: E402
import evaluate  # noqa: E402
from javamodel import line, norm, same, text  # noqa: E402
from rules import Evaluation, find_method, last_seg  # noqa: E402

SEED = "20261206"
SAMPLE_N = 60


def candidates(app: str, rel: str, out_src: str, site_id: str) -> tuple[str, str]:
    """Zeilen der Kandidaten in der Ausgabe (gleichartige Anweisungen mit denselben
    Aufhängern wie die Anweisung im Original, dazu Aufrufe von Hilfsmethoden mit
    solchen Anweisungen und die Kandidaten im Rumpf der Hilfsmethode) und die
    Zeilen der Methode in der Ausgabe."""
    target = evaluate.load_yaml(evaluate.ROOT / "targets.yaml")[app]
    sites = [s for s in evaluate.load_annotation(app)["sites"] if s["file"] == rel]
    levels = {k: evaluate.catalog_level(v) for k, v in evaluate.catalog_levels().items()}
    ev = Evaluation(evaluate.read_original(target, rel), out_src, sites, levels, evaluate.threshold_of(target))
    ev.run()  # setzt den Zustand des Bewerters wie bei der Bewertung
    site = next(s for s in sites if s["site_id"] == site_id)
    mn, _ = find_method(ev.N, site["method"])
    if mn is None:
        return "", ""
    span = f"{line(mn.node)}-{mn.node.end_point[0] + 1}"
    mo, so = ev._original_stmt(site)
    symbols = site.get("symbols") or []
    req = {last_seg(s) for s in symbols} & ev.O.tokens(so)
    head = norm(text(so).split("\n")[0])
    co = ev._candidates(ev.O, mo, so.type, req, head)
    use_min = any(same(so, n) for n in ev._minimal(co))
    cn = ev._candidates(ev.N, mn, so.type, req, head)
    if use_min:
        cn = ev._minimal(cn)
    out = [str(line(n)) for n in cn]
    for st, inv, tgt in ev._helper_stmts(mn, req):
        inner = ev._minimal(ev._candidates(ev.N, tgt, so.type, req, head))
        out.append(f"{line(st)} (Hilfsmethode {tgt.name}: {', '.join(str(line(n)) for n in inner) or '-'})")
    return "; ".join(out), span


def unassigned(plan: list[dict], sealed: set[str]) -> None:
    rows = []
    for p in plan:
        rid = p["run_id"]
        if rid in sealed:
            continue
        path = au.OUT / rid / "sites.csv"
        if not path.exists():
            continue
        hits = [r for r in au.read_csv(path) if r["zeichen"] == "nicht_zugeordnet"]
        if not hits:
            continue
        out_src = (au.STUDY / rid / "output.java").read_text(encoding="utf-8", errors="replace")
        for r in hits:
            cand, span = candidates(p["app"], p["file"], out_src, r["site_id"])
            rows.append([rid, r["site_id"], r["line"], cand, span, r["hinweis"], "", "", ""])
    au.write_csv(au.TABLES / "nicht_zugeordnet.csv",
                 ["lauf", "kennung", "zeile_original", "zeilen_kandidaten_ausgabe", "methode_zeilen_ausgabe",
                  "grund_bewerter", "zeichen_von_hand", "maengel_von_hand", "angewandte_regel"], rows)
    print(f"nicht zugeordnet: {len(rows)} Stellen")


def allocation(sizes: dict, n: int) -> dict:
    """Anteilige Aufteilung von n auf die Schichten, mindestens eine je Schicht:
    erst der ganzzahlige Teil des Anteils (mindestens 1), dann die übrigen nach
    dem größten Rest; ist die Summe zu groß, wird bei den Schichten mit dem
    kleinsten Rest und mehr als einer Stelle gekürzt. Gleichstand: Reihenfolge
    der Schichten."""
    total = sum(sizes.values())
    quota = {k: n * v / total for k, v in sizes.items()}
    alloc = {k: max(1, math.floor(q)) for k, q in quota.items()}
    rest = sorted(sizes, key=lambda k: (-(quota[k] - math.floor(quota[k])), k))
    i = 0
    while sum(alloc.values()) < n:
        k = rest[i % len(rest)]
        if alloc[k] < sizes[k]:
            alloc[k] += 1
        i += 1
    for k in reversed(rest):
        if sum(alloc.values()) <= n:
            break
        if alloc[k] > 1:
            alloc[k] -= 1
    return alloc


def sample_e_s(plan: list[dict], sealed: set[str]) -> None:
    keys = au.read_csv(au.TABLES / "codestellen_schluessel.csv")
    notes = json.loads((au.OUT / "auffaelligkeiten.json").read_text(encoding="utf-8"))
    by_id = {p["run_id"]: p for p in plan}
    examples: dict[tuple, tuple] = {}
    for rid in sorted(notes["schluessel"]):
        if rid in sealed:
            continue
        for k, (ln, stmt) in zip(notes["schluessel"][rid], notes["beispiele"].get(rid, [])):
            key = (k[0], Path(k[1]).stem, k[2], k[3], str(k[4]))
            examples.setdefault(key, (rid, ln, stmt))
    strata = defaultdict(list)
    for r in keys:
        strata[(r["anwendung"], r["datei"])].append(r)
    alloc = allocation({k: len(v) for k, v in strata.items()}, SAMPLE_N)
    rows = []
    for s in sorted(strata):
        ranked = sorted(strata[s], key=lambda r: hashlib.sha256(
            f"{SEED}|{r['anwendung']}|{r['datei']}|{r['methode']}|{r['block']}|{r['originalzeile_davor']}".encode()).hexdigest())
        for r in ranked[:alloc[s]]:
            key = (r["anwendung"], r["datei"], r["methode"], r["block"], r["originalzeile_davor"])
            ex = examples.get(key)
            sha = hashlib.sha256(f"{SEED}|{'|'.join(key)}".encode()).hexdigest()
            rows.append(list(key) + [r["log_aufrufe"], sha]
                        + (list(ex) if ex else ["", "", "kein Beispiel aus den offenen Läufen"]) + ["", "", ""])
    au.write_csv(au.TABLES / "stichprobe_e_s.csv",
                 ["anwendung", "datei", "methode", "block", "originalzeile_davor", "log_aufrufe", "sha256",
                  "beispiel_lauf", "beispiel_zeile", "beispiel_log", "klasse", "lcs_punkt", "notiz"], rows)
    print(f"Stichprobe E/S: {len(rows)} von {len(keys)} Codestellen in {len(strata)} Dateien")


def main(argv=None) -> int:
    import argparse  # noqa: PLC0415
    ap = argparse.ArgumentParser(description="Listen zur Handeinordnung")
    ap.add_argument("--fassung", type=int, choices=(2, 3), default=2)
    au.configure(ap.parse_args(argv).fassung)
    plan = au.read_csv(au.STUDY / "plan.csv")
    sealed = au.sample_ids()
    if len(sealed) != au.SAMPLE_SIZE:
        sys.exit(f"Stichprobe nicht lesbar: {len(sealed)} Läufe")
    unassigned(plan, sealed)
    sample_e_s(plan, sealed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
