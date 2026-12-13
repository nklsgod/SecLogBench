#!/usr/bin/env python3
"""Auswertung nach D45 auf den Ergebnissen des Bewerters Fassung 3.

Liest die Ergebnisse je Lauf (eval/study_v3/<lauf>/ und für die vier Läufe der
zweiten Goldstichprobe eval/study_gold2_v3_versiegelt/<lauf>/), die Ausgaben der
Läufe (runs/study/<lauf>/output.java, nur lesend) und das Original jeder Datei
aus dem Messbaum (wie der Bewerter). Schreibt nach eval/study_v3/tabellen/d45/.
Ändert nichts am Bewerter und nichts an den Ergebnissen je Lauf.

    python evaluator/auswertung_d45.py herkunft     Teil A: Herkunft jedes Log-Aufrufs
    python evaluator/auswertung_d45.py auswertung   Teil B: FF4, Stabilität, FF3, Präzision
    python evaluator/auswertung_d45.py alle         beides
    python evaluator/auswertung_d45.py zusatz       Zusatzrechnung Logger-Abfragen (D46 (4))
    python evaluator/auswertung_d45.py summen       Einzelfelder und Struktur über Summen je Zelle (D46 (9))
    python evaluator/auswertung_d45.py stufe        Log-Stufe und Katalogname über Summen je Zelle (D46 (9), D47)

Teil A (D45 (5)): Ein Log-Aufruf der Ausgabe gilt als unverändert, wenn es im
Original derselben Datei einen Log-Aufruf in derselben Methode, an derselben
Codestelle und mit derselben Java-Tokenfolge gibt. Jeder Originalaufruf wird
höchstens einem Aufruf der Ausgabe zugeordnet.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import evaluate  # noqa: E402
from javamodel import COMMENT_TYPES, GUARD_RE, LEVEL_ORDER, chain, norm, same, text  # noqa: E402
from rules import Evaluation, catalog_level, evaluate_source  # noqa: E402

ROOT = evaluate.ROOT
STUDY = ROOT / "runs" / "study"
RESULTS = ROOT / "eval" / "study_v3"
RESULTS_SAMPLE = ROOT / "eval" / "study_gold2_v3_versiegelt"
TABLES = RESULTS / "tabellen"
OUT = TABLES / "d45"

UNCHANGED, CHANGED, AMBIGUOUS = "unveraendert", "neu_geaendert", "mehrdeutig"
NO_METHOD = "methode_nicht_bestimmbar"
SEVERAL = "mehrere_originalaufrufe"

HERKUNFT_COLS = ["lauf", "anwendung", "datei", "methode", "block", "originalzeile_davor", "zeile", "klasse",
                 "herkunft", "grund_mehrdeutig", "original_zeile"]


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, header: list[str], rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


# ----- Teil A: Herkunft ------------------------------------------------------


def java_tokens(node) -> tuple:
    """Tokenfolge eines Knotens: die Blätter des Syntaxbaums in ihrer Reihenfolge,
    ohne Kommentare. Ein Stringliteral (auch Textblock) ist ein Token mit seinem
    genauen Inhalt; Leerraum zwischen Token und Zeilenumbrüche zählen nicht."""
    out = []
    stack = [node]
    while stack:
        n = stack.pop()
        if n.type in COMMENT_TYPES:
            continue
        if n.type == "string_literal" or not n.children:
            out.append(n.text.decode("utf-8", "replace"))
            continue
        stack.extend(reversed(n.children))
    return tuple(out)


def block_of(call) -> str:
    """Block wie in codestellen_schluessel.csv: Art der innersten Bedingung, sonst rumpf."""
    m = call.method
    conds = chain(call.node, m.body)[0] if m is not None else []
    return conds[0].kind if conds else "rumpf"


def site_out(call, back: dict, ordered_out: list) -> tuple:
    """Codestelle eines Aufrufs der Ausgabe: Methode, Block und die nächste
    unveränderte Originalzeile davor (über den Zeilenabgleich des Bewerters)."""
    ln = call.line
    before = max((o for o in ordered_out if o < ln), default=0)
    return (call.method.qualified if call.method else "", block_of(call), back.get(before, 0))


def site_orig(call, kept: list) -> tuple:
    """Codestelle eines Originalaufrufs: Methode, Block und die nächste Originalzeile
    davor, die in der Ausgabe unverändert erhalten ist."""
    ln = call.line
    before = max((o for o in kept if o < ln), default=0)
    return (call.method.qualified if call.method else "", block_of(call), before)


def assign(orig: list[tuple], out: list[tuple]) -> list[tuple]:
    """Ordnet Aufrufe der Ausgabe Originalaufrufen zu.

    orig, out: Listen von (Schlüssel, Zeile, Methode bestimmbar), Schlüssel =
    (Methode, Block, Originalzeile davor, Tokenfolge). Ergebnis je Aufruf der
    Ausgabe in deren Reihenfolge: (Herkunft, Grund, Originalzeile).
    - Methode nicht bestimmbar: mehrdeutig.
    - Mehrere Originalaufrufe mit demselben Schlüssel: mehrdeutig.
    - Genau ein Originalaufruf: der erste Aufruf der Ausgabe mit diesem Schlüssel
      (nach Zeile) ist unverändert, weitere gleichlautende sind neu/geändert.
    - Kein Originalaufruf: neu/geändert.
    """
    cands = defaultdict(list)
    for k, ln, ok in orig:
        if ok:
            cands[k].append(ln)
    used = set()
    res = []
    for k, ln, ok in out:
        if not ok:
            res.append((AMBIGUOUS, NO_METHOD, ""))
            continue
        c = cands.get(k, [])
        if len(c) > 1:
            res.append((AMBIGUOUS, SEVERAL, ""))
        elif len(c) == 1 and k not in used:
            used.add(k)
            res.append((UNCHANGED, "", c[0]))
        else:
            res.append((CHANGED, "", ""))
    return res


def evaluator_result(orig_src: str, src: str, ctx: dict):
    """Bewertung einer Datei durch den Bewerter im Speicher (ohne Ausgabe)."""
    return evaluate_source(orig_src, src, ctx["sites"], ctx["levels"], ctx["threshold"])


def evaluator_calls(orig_src: str, src: str, ctx: dict) -> list:
    """Log-Aufrufe einer Datei, wie der Bewerter sie zählt (im Speicher, ohne Ausgabe)."""
    res = evaluate_source(orig_src, src, ctx["sites"], ctx["levels"], ctx["threshold"])
    return [cr.call for cr in res.calls]


def context(app: str, rel: str, targets: dict, cache: dict) -> dict:
    """Original, Soll-Stellen, Stufen und Schwelle einer Datei wie in evaluate.evaluate_file."""
    if (app, rel) not in cache:
        target = targets[app]
        ann = evaluate.load_annotation(app)
        orig = evaluate.read_original(target, rel)
        ctx = {"orig": orig, "sites": [s for s in ann["sites"] if s["file"] == rel],
               "levels": {k: catalog_level(v) for k, v in evaluate.catalog_levels().items()},
               "threshold": evaluate.threshold_of(target)}
        ctx["orig_calls"] = evaluator_calls(orig, orig, ctx)
        cache[app, rel] = ctx
    return cache[app, rel]


def herkunft_lauf(ctx: dict, out_src: str) -> dict[int, dict]:
    """Herkunft je Log-Aufruf der Ausgabe, Schlüssel: Zeile des Aufrufs."""
    orig_src = ctx["orig"]
    linemap = Evaluation._linemap(orig_src, out_src)  # Original -> Ausgabe
    back = {o: i for i, o in linemap.items()}           # Ausgabe -> Original
    kept, ordered_out = sorted(linemap), sorted(back)
    oc = ctx["orig_calls"]
    nc = sorted(evaluator_calls(orig_src, out_src, ctx), key=lambda c: c.node.start_byte)
    orig = [(site_orig(c, kept) + (java_tokens(c.node),), c.line, c.method is not None) for c in oc]
    out_sites = [site_out(c, back, ordered_out) for c in nc]
    out = [(s + (java_tokens(c.node),), c.line, c.method is not None) for c, s in zip(nc, out_sites)]
    res = {}
    for c, s, (h, g, ol) in zip(nc, out_sites, assign(orig, out)):
        if c.line in res:
            raise ValueError(f"zwei Log-Aufrufe in Zeile {c.line}")
        res[c.line] = {"methode": s[0], "block": s[1], "originalzeile_davor": s[2], "herkunft": h,
                       "grund_mehrdeutig": g, "original_zeile": ol}
    return res


def result_dir(run_id: str) -> Path | None:
    for base in (RESULTS, RESULTS_SAMPLE):
        if (base / run_id / "calls.csv").exists():
            return base / run_id
    return None


def cmd_herkunft() -> list[list]:
    plan = read_csv(STUDY / "plan.csv")
    targets = evaluate.load_yaml(ROOT / "targets.yaml")
    cache: dict = {}
    rows = []
    for p in plan:
        rid, app, rel = p["run_id"], p["app"], p["file"]
        rd = result_dir(rid)
        out_path = STUDY / rid / "output.java"
        if rd is None or not out_path.exists():
            continue
        ctx = context(app, rel, targets, cache)
        out_src = out_path.read_text(encoding="utf-8", errors="replace")
        h = herkunft_lauf(ctx, out_src)
        calls = read_csv(rd / "calls.csv")
        if sorted(int(c["zeile"]) for c in calls) != sorted(h):
            raise SystemExit(f"{rid}: Log-Aufrufe in calls.csv und im Modell der Datei verschieden")
        for c in sorted(calls, key=lambda c: int(c["zeile"])):
            x = h[int(c["zeile"])]
            if x["methode"] != c["methode"] and c["methode"]:
                raise SystemExit(f"{rid} Z. {c['zeile']}: Methode {x['methode']} statt {c['methode']}")
            rows.append([rid, app, Path(rel).stem, x["methode"], x["block"], x["originalzeile_davor"], c["zeile"],
                         c["klasse"], x["herkunft"], x["grund_mehrdeutig"], x["original_zeile"]])
    write_csv(OUT / "aufrufe_herkunft.csv", HERKUNFT_COLS, rows)
    return rows


# ----- Teil B: Auswertung -----------------------------------------------------

MODELS = ["claude-opus-5-5", "gpt-6.1-sol", "qwen3.8-27b"]
PROMPTS = ["p1", "p2"]
REPS = ["1", "2", "3"]
NOT_COMPUTABLE = "nicht berechenbar"
NOT_CHECKED = "nicht von Hand geprüft"
NO_CHANGE = "keine Veränderung"
CHECKED = {"V03", "V05", "V07"}  # Nummern in verbotene_daten_pruefung.csv
CONFIRMED = {"ja", "bestätigt", "bestaetigt"}


def rate(z: int, n: int):
    """Rate je 100 Aufrufe; bei Nenner 0 nicht berechenbar."""
    return NOT_COMPUTABLE if n == 0 else round(100 * z / n, 2)


def share(z: int, n: int):
    return NOT_COMPUTABLE if n == 0 else round(z / n, 4)


def sign(x: float) -> int:
    return (x > 0) - (x < 0)


def load_runs() -> list[dict]:
    """Alle Läufe aus plan.csv mit Build- und Teststatus aus result.json."""
    runs = []
    for p in read_csv(STUDY / "plan.csv"):
        res_path = STUDY / p["run_id"] / "result.json"
        res = json.loads(res_path.read_text(encoding="utf-8")) if res_path.exists() else {}
        runs.append(dict(p, datei=Path(p["file"]).stem, dir=result_dir(p["run_id"]),
                         ausgabe=bool(res.get("extract_ok")) and (STUDY / p["run_id"] / "output.java").exists(),
                         ok=bool(res.get("compile_ok")) and bool(res.get("tests_ok")),
                         kompiliert=bool(res.get("compile_ok"))))
    return runs


def effective_hits(run: dict) -> int:
    """Wirksame Treffer eines Laufs: Zeichen T oder T* und wirksam ja (wie auswertung_studie.py)."""
    if run["dir"] is None or not (run["dir"] / "sites.csv").exists():
        return 0
    return sum(r["zeichen"] in ("T", "T*") and r["wirksam"] == "ja" for r in read_csv(run["dir"] / "sites.csv"))


def site_counts() -> dict:
    """Zahl der Soll-Stellen je (Anwendung, Datei) aus der Annotation."""
    n = Counter()
    for app in ("teedy", "roller"):
        for s in evaluate.load_annotation(app)["sites"]:
            n[app, Path(s["file"]).stem] += 1
    return n


def coverage_table(runs: list[dict], n_sites: dict, k0: bool) -> dict:
    """(Anwendung, Modell, Prompt, Datei, Wiederholung) -> wirksame Treffer;
    bei k0 hat ein Lauf, der nicht baut oder die Tests nicht besteht, null Treffer."""
    h = {}
    for r in runs:
        if n_sites[r["app"], r["datei"]] == 0:
            continue
        h[r["app"], r["model"], r["prompt"], r["datei"], r["repetition"]] = (
            0 if (k0 and not r["ok"]) else effective_hits(r))
    return h


def cell_coverage(h: dict, n_sites: dict, app: str, model: str, prompt: str, reps=REPS) -> float:
    """Summe h_f / (Zahl der Wiederholungen × Summe n_f) (Gewichtung nach D19)."""
    files = sorted({k[3] for k in h if k[0] == app})
    hits = sum(h[app, model, prompt, f, r] for f in files for r in reps)
    return hits / (len(reps) * sum(n_sites[app, f] for f in files))


def file_contributions(h: dict, n_sites: dict, app: str, model: str, reps=REPS) -> list[dict]:
    """Je Datei: Differenz P2 − P1 und Beitrag zur gewichteten Differenz, beides in Prozentpunkten."""
    files = sorted({k[3] for k in h if k[0] == app})
    total_n = sum(n_sites[app, f] for f in files)
    out = []
    for f in files:
        h1 = sum(h[app, model, "p1", f, r] for r in reps)
        h2 = sum(h[app, model, "p2", f, r] for r in reps)
        nf = n_sites[app, f]
        out.append({"datei": f, "n": nf, "h1": h1, "h2": h2,
                    "a1": h1 / (len(reps) * nf), "a2": h2 / (len(reps) * nf),
                    "diff_pp": 100 * (h2 - h1) / (len(reps) * nf),
                    "beitrag_pp": 100 * (h2 - h1) / (len(reps) * total_n)})
    return out


def largest_contribution(contribs: list[dict], diff_pp: float) -> list:
    """Datei mit dem betragsgrößten Beitrag, Anteil |Beitrag| / Summe aller |Beiträge|,
    der Beitrag mit Vorzeichen und ob er die Gesamtdifferenz stützt oder ihr entgegenwirkt.
    Sind alle Beiträge null: „keine Veränderung“."""
    total = sum(abs(c["beitrag_pp"]) for c in contribs)
    if total == 0:
        return [NO_CHANGE] * 4
    best = max(contribs, key=lambda c: (abs(c["beitrag_pp"]), c["datei"]))
    b = best["beitrag_pp"]
    if sign(round(diff_pp, 10)) == 0:
        richtung = "Gesamtdifferenz null"
    else:
        richtung = "stützt die Gesamtdifferenz" if sign(b) == sign(diff_pp) else "wirkt ihr entgegen"
    return [best["datei"], round(abs(b) / total, 4), round(b, 2), richtung]


def cmd_ff4(runs: list[dict]) -> None:
    n_sites = site_counts()
    h0 = coverage_table(runs, n_sites, k0=True)
    ha = coverage_table(runs, n_sites, k0=False)
    apps = ["roller", "teedy"]
    rows, frows, srows = [], [], []
    for a in apps:
        for m in MODELS:
            a1, a2 = cell_coverage(h0, n_sites, a, m, "p1"), cell_coverage(h0, n_sites, a, m, "p2")
            contribs = file_contributions(h0, n_sites, a, m)
            d = 100 * (a2 - a1)
            rows.append([a, m, round(a1, 4), round(a2, 4), round(d, 2),
                         sum(c["diff_pp"] > 0 for c in contribs), sum(c["diff_pp"] < 0 for c in contribs),
                         sum(c["diff_pp"] == 0 for c in contribs), *largest_contribution(contribs, d)])
            for c in contribs:
                frows.append([a, m, c["datei"], c["n"], c["h1"], c["h2"], round(c["a1"], 4), round(c["a2"], 4),
                              round(c["diff_pp"], 2), round(c["beitrag_pp"], 2)])
            # Stabilität: je zwei von drei Wiederholungen (B3)
            for reps in (("1", "2"), ("1", "3"), ("2", "3")):
                d2 = 100 * (cell_coverage(h0, n_sites, a, m, "p2", reps) - cell_coverage(h0, n_sites, a, m, "p1", reps))
                srows.append([a, m, ",".join(reps), round(d2, 2), round(d2 - d, 2),
                              "ja" if sign(round(d2, 10)) == sign(round(d, 10)) else "nein"])
    write_csv(OUT / "ff4_p2_p1.csv", ["anwendung", "modell", "abdeckung_p1", "abdeckung_p2", "differenz_pp",
                                      "dateien_plus", "dateien_minus", "dateien_gleich", "groesster_beitrag_datei",
                                      "anteil_groesster_beitrag", "groesster_beitrag_pp",
                                      "richtung_groesster_beitrag"], rows)
    write_csv(OUT / "ff4_p2_p1_dateien.csv", ["anwendung", "modell", "datei", "soll_stellen", "treffer_p1",
                                              "treffer_p2", "abdeckung_p1", "abdeckung_p2", "differenz_pp",
                                              "beitrag_pp"], frows)
    write_csv(OUT / "stabilitaet.csv", ["anwendung", "modell", "wiederholungen", "differenz_pp", "verschiebung_pp",
                                        "gleiche_richtung"], srows)
    # ergänzend: alle_laeufe und Kompilierquote je Zelle (B1)
    erows = []
    for a in apps:
        for m in MODELS:
            for pr in PROMPTS:
                sel = [r for r in runs if (r["app"], r["model"], r["prompt"]) == (a, m, pr)
                       and n_sites[a, r["datei"]] > 0]
                erows.append([a, m, pr, round(cell_coverage(h0, n_sites, a, m, pr), 4),
                              round(cell_coverage(ha, n_sites, a, m, pr), 4), len(sel),
                              sum(r["kompiliert"] for r in sel), share(sum(r["kompiliert"] for r in sel), len(sel))])
    write_csv(OUT / "ff4_ergaenzend.csv", ["anwendung", "modell", "prompt", "abdeckung_nicht_kompilierend_0",
                                           "abdeckung_alle_laeufe", "laeufe", "kompiliert", "kompilierquote"], erows)
    # Modellvergleich (B2)
    mrows = []
    for a in apps:
        for pr in PROMPTS:
            cov = [cell_coverage(h0, n_sites, a, m, pr) for m in MODELS]
            mrows.append([a, pr, *(round(c, 4) for c in cov), round(100 * (max(cov) - min(cov)), 2)])
    write_csv(OUT / "ff4_modelle.csv", ["anwendung", "prompt", *(f"abdeckung_{m}" for m in MODELS), "spannweite_pp"],
              mrows)


def defect_kinds(f: dict) -> list[str]:
    """Mängelart eines Fundes: V-Nummer, V17a getrennt nach belegt und vermutet.
    V17b ist keine eigene Art, sondern wird bei V17a als „davon V17b“ gezählt (D18);
    Ausnahmeobjekte sind ein Hinweis (D30 (5)) und stehen in einer eigenen Tabelle."""
    nr = f["nr"]
    if nr == "V17a":
        return [f"V17a_{f['einstufung']}"]
    if nr.startswith("V"):
        return [nr]
    return []


def load_calls(runs: list[dict]) -> dict:
    """Je Lauf: neu/geänderte Aufrufe (Zeile -> Klasse) und ihre Mängelarten (Zeile -> Arten, bestätigte Arten)."""
    herkunft = defaultdict(dict)
    for r in read_csv(OUT / "aufrufe_herkunft.csv"):
        if r["herkunft"] == CHANGED:
            herkunft[r["lauf"]][r["zeile"]] = r["klasse"]
    confirmed = {(r["lauf"], r["zeile"], r["nummer"]) for r in read_csv(TABLES / "verbotene_daten_pruefung.csv")
                 if r["in_v3"] == "ja" and r["von_hand"].strip().lower() in CONFIRMED}
    out = {}
    for run in runs:
        rid = run["run_id"]
        calls = herkunft.get(rid, {})
        kinds, conf, v17b, exc = defaultdict(set), defaultdict(set), defaultdict(set), set()
        if run["dir"] is not None and (run["dir"] / "funde.csv").exists():
            for f in read_csv(run["dir"] / "funde.csv"):
                if f["zeile"] not in calls:
                    continue
                if f["nr"] == "Ausnahmeobjekt":
                    exc.add(f["zeile"])
                for k in defect_kinds(f):
                    kinds[f["zeile"]].add(k)
                    if (rid, f["zeile"], f["nr"]) in confirmed:
                        conf[f["zeile"]].add(k)
                    if f["nr"] == "V17a" and f["v17b"] == "ja":
                        v17b[f["zeile"]].add(k)
        out[rid] = {"calls": calls, "kinds": kinds, "conf": conf, "v17b": v17b, "exc": exc}
    return out


def ff3_counts(sel: list[dict], data: dict, kinds: list[str]) -> dict:
    """Zähler und Nenner über eine Menge von Läufen: Nenner = neu/geänderte Aufrufe,
    Zähler je Art = neu/geänderte Aufrufe mit mindestens einem Fund dieser Art."""
    n = sum(len(data[r["run_id"]]["calls"]) for r in sel)
    z = Counter()
    zc = Counter()
    zb = Counter()
    exc = 0
    for r in sel:
        d = data[r["run_id"]]
        exc += len(d["exc"])
        for zeile, ks in d["v17b"].items():
            for k in ks:
                zb[k] += 1
        for zeile, ks in d["kinds"].items():
            for k in ks:
                z[k] += 1
        for zeile, ks in d["conf"].items():
            for k in ks:
                zc[k] += 1
    return {"n": n, "z": z, "zc": zc, "zb": zb, "exc": exc}


def ff3_row(c_all: dict, c_ok: dict, k: str) -> list:
    def confirmed(c):
        if k in CHECKED:
            return [c["zc"][k], rate(c["zc"][k], c["n"])]
        if k.startswith("V17a"):
            return ["", ""]
        return [NOT_CHECKED, NOT_CHECKED]

    def v17b(c):
        return c["zb"][k] if k.startswith("V17a") else ""
    return [c_all["z"][k], c_all["n"], rate(c_all["z"][k], c_all["n"]), *confirmed(c_all), v17b(c_all),
            c_ok["z"][k], c_ok["n"], rate(c_ok["z"][k], c_ok["n"]), *confirmed(c_ok), v17b(c_ok)]


FF3_COLS = ["betroffen_alle", "nenner_alle", "rate_alle", "bestaetigt_alle", "rate_bestaetigt_alle",
            "davon_v17b_alle",
            "betroffen_kompilierend", "nenner_kompilierend", "rate_kompilierend", "bestaetigt_kompilierend",
            "rate_bestaetigt_kompilierend", "davon_v17b_kompilierend"]


def cmd_ff3(runs: list[dict]) -> None:
    runs = [r for r in runs if r["ausgabe"] and r["dir"] is not None]
    data = load_calls(runs)
    kinds = sorted({k for d in data.values() for ks in d["kinds"].values() for k in ks})
    v17a_kinds = [k for k in kinds if k.startswith("V17a")]
    rows, crows, lrows, xrows = [], [], [], []
    for a in ("roller", "teedy"):
        for m in MODELS:
            for pr in PROMPTS:
                sel = [r for r in runs if (r["app"], r["model"], r["prompt"]) == (a, m, pr)]
                c_all, c_ok = ff3_counts(sel, data, kinds), ff3_counts([r for r in sel if r["ok"]], data, kinds)
                for k in kinds:
                    rows.append([a, m, pr, k, *ff3_row(c_all, c_ok, k)])
                xrows.append([a, m, pr, c_all["exc"], c_all["n"], rate(c_all["exc"], c_all["n"]),
                              c_ok["exc"], c_ok["n"], rate(c_ok["exc"], c_ok["n"])])
                if a == "roller":
                    cub = [r for r in sel if r["datei"] == "CreateUserBean"]
                    c_all, c_ok = ff3_counts(cub, data, kinds), ff3_counts([r for r in cub if r["ok"]], data, kinds)
                    for k in kinds:
                        crows.append([m, pr, k, *ff3_row(c_all, c_ok, k)])
    for r in sorted(runs, key=lambda r: r["run_id"]):
        d = data[r["run_id"]]
        per = Counter(k for ks in d["kinds"].values() for k in ks)
        perb = Counter(k for ks in d["v17b"].values() for k in ks)
        lrows.append([r["run_id"], r["app"], r["datei"], r["model"], r["prompt"], r["repetition"],
                      "ja" if r["ok"] else "nein", len(d["calls"]), *(per[k] for k in kinds),
                      *(perb[k] for k in v17a_kinds)])
    write_csv(OUT / "ff3_raten.csv", ["anwendung", "modell", "prompt", "maengelart", *FF3_COLS], rows)
    write_csv(OUT / "ff3_createuserbean.csv", ["modell", "prompt", "maengelart", *FF3_COLS], crows)
    write_csv(OUT / "ff3_je_lauf.csv", ["lauf", "anwendung", "datei", "modell", "prompt", "wiederholung",
                                        "baut_und_tests_bestanden", "neu_geaendert_aufrufe", *kinds,
                                        *(f"{k}_davon_v17b" for k in v17a_kinds)], lrows)
    write_csv(OUT / "ff3_ausnahmeobjekte.csv", ["anwendung", "modell", "prompt", "betroffen_alle", "nenner_alle",
                                                "rate_alle", "betroffen_kompilierend", "nenner_kompilierend",
                                                "rate_kompilierend"], xrows)


def cmd_praezision(runs: list[dict]) -> None:
    runs = [r for r in runs if r["ausgabe"] and r["dir"] is not None]
    herkunft = read_csv(OUT / "aufrufe_herkunft.csv")
    by_run = defaultdict(list)
    for r in herkunft:
        if r["herkunft"] == CHANGED:
            by_run[r["lauf"]].append(r["klasse"])
    rows = []
    for a in ("roller", "teedy"):
        for m in MODELS:
            for pr in PROMPTS:
                sel = [r for r in runs if (r["app"], r["model"], r["prompt"]) == (a, m, pr)]
                line = [a, m, pr]
                for part in (sel, [r for r in sel if r["ok"]]):
                    c = Counter(k for r in part for k in by_run[r["run_id"]])
                    n = sum(c.values())
                    line += [n, c["T"], c["D"], c["ohne_soll_stelle"], share(c["T"], n)]
                rows.append(line)
    write_csv(OUT / "praezision.csv", ["anwendung", "modell", "prompt",
                                       "aufrufe_alle", "klasse_T_alle", "klasse_D_alle", "ohne_soll_stelle_alle",
                                       "katalogpraezision_alle",
                                       "aufrufe_kompilierend", "klasse_T_kompilierend", "klasse_D_kompilierend",
                                       "ohne_soll_stelle_kompilierend", "katalogpraezision_kompilierend"], rows)
    # CreateUserBean zusätzlich einzeln (D46 (5)); in den Roller-Zellen oben enthalten
    crows = []
    for m in MODELS:
        for pr in PROMPTS:
            sel = [r for r in runs if (r["app"], r["model"], r["prompt"], r["datei"]) == ("roller", m, pr, "CreateUserBean")]
            line = [m, pr]
            for part in (sel, [r for r in sel if r["ok"]]):
                c = Counter(k for r in part for k in by_run[r["run_id"]])
                n = sum(c.values())
                line += [len(part), n, c["T"], c["D"], c["ohne_soll_stelle"], share(c["T"], n)]
            crows.append(line)
    write_csv(OUT / "praezision_createuserbean.csv", ["modell", "prompt",
                                                      "laeufe_alle", "aufrufe_alle", "klasse_T_alle", "klasse_D_alle",
                                                      "ohne_soll_stelle_alle", "katalogpraezision_alle",
                                                      "laeufe_kompilierend", "aufrufe_kompilierend",
                                                      "klasse_T_kompilierend", "klasse_D_kompilierend",
                                                      "ohne_soll_stelle_kompilierend", "katalogpraezision_kompilierend"],
              crows)
    # E/S-Stichprobe: auswertbar ist eine Codestelle mit mindestens einem neu/geänderten Vorkommen
    key = lambda r: (r["anwendung"], r["datei"], r["methode"], r["block"], r["originalzeile_davor"])  # noqa: E731
    occ = Counter(key(r) for r in herkunft if r["klasse"] == "ohne_soll_stelle")
    neu = Counter(key(r) for r in herkunft if r["klasse"] == "ohne_soll_stelle" and r["herkunft"] == CHANGED)
    sample = read_csv(TABLES / "stichprobe_e_s.csv")
    srows = [[*key(s), s["klasse"], s["lcs_punkt"], occ[key(s)], neu[key(s)], "ja" if neu[key(s)] else "nein"]
             for s in sample]
    write_csv(OUT / "stichprobe_e_s_auswertbar.csv", ["anwendung", "datei", "methode", "block", "originalzeile_davor",
                                                      "klasse", "lcs_punkt", "vorkommen", "vorkommen_neu_geaendert",
                                                      "auswertbar"], srows)
    ok = [s for s in srows if s[-1] == "ja"]
    c = Counter(s[5] for s in ok)
    write_csv(OUT / "stichprobe_e_s_klassen.csv", ["klasse", "codestellen", "anteil", "codestellen_auswertbar"],
              [[k, c[k], share(c[k], len(ok)), len(ok)] for k in sorted(c)])


# ----- Zusatzrechnung Logger-Abfragen (D46 (4)) ---------------------------------

ALLOWED_QUERIES = {"isInfoEnabled", "isWarnEnabled", "isErrorEnabled"}


def queries_above(node, stop) -> set[str]:
    """Logger-Abfragen in den if-Bedingungen zwischen node und stop (wie chain im Bewerter)."""
    names = set()
    child, parent = node, node.parent
    while parent is not None and not same(child, stop):
        if parent.type == "if_statement":
            cons = parent.child_by_field_name("consequence")
            alt = parent.child_by_field_name("alternative")
            if same(child, cons) or same(child, alt):
                ct = norm(text(parent.child_by_field_name("condition")))
                names |= {m.group(0) for m in GUARD_RE.finditer(ct)}
        child, parent = parent, parent.parent
    return names


def helper_queries(jf, m, seen: frozenset = frozenset()) -> set[str]:
    """Logger-Abfragen vor den Log-Anweisungen im Rumpf einer Hilfsmethode, auch über
    die Kette weiterer Log-Methoden (wie log_items im Bewerter)."""
    names = set()
    for inv in jf.direct_logs.get(m.id, []):
        if not jf.emergency(m, inv):
            names |= queries_above(inv, m.body)
    for inv, tgt in jf.local_calls.get(m.id, []):
        if tgt.id not in seen and jf.chain_target(m, tgt) and not jf.emergency(m, inv):
            names |= queries_above(inv, m.body) | helper_queries(jf, tgt, seen | {m.id})
    return names


def call_queries(jf, call) -> set[str]:
    """Logger-Abfragen, hinter denen ein Log-Aufruf steht: am Aufruf und im Rumpf der Hilfsmethode."""
    names = queries_above(call.node, call.method.body) if call.method is not None else set()
    if call.kind == "hilfsmethode" and call.helper is not None:
        names |= helper_queries(jf, call.helper)
    return names


def effective_extra(level: str, threshold: str, guard: bool, queries: set[str]) -> bool:
    """Wirksam in der Zusatzrechnung: Stufe erreicht die Schwelle, und der Aufruf steht
    nicht hinter einer Logger-Abfrage oder nur hinter isInfoEnabled, isWarnEnabled oder
    isErrorEnabled."""
    if LEVEL_ORDER[level] < LEVEL_ORDER[threshold]:
        return False
    return not guard or (bool(queries) and queries <= ALLOWED_QUERIES)


def extra_sites(runs: list[dict]) -> list[dict]:
    """Treffer, die der Bewerter als nicht wirksam führt und die in der Zusatzrechnung
    wirksam sind. Geprüft werden nur Stellen mit einem Aufruf hinter einer Logger-Abfrage."""
    targets = evaluate.load_yaml(ROOT / "targets.yaml")
    cache: dict = {}
    out = []
    for run in runs:
        if run["dir"] is None or not (run["dir"] / "sites.csv").exists():
            continue
        calls = {c["zeile"]: c for c in read_csv(run["dir"] / "calls.csv")}
        cand = []
        for s in read_csv(run["dir"] / "sites.csv"):
            if s["zeichen"] not in ("T", "T*") or s["wirksam"] == "ja":
                continue
            lines = [x.split(":")[0] for x in s["log_aufrufe"].split(";") if x]
            if any(calls[z]["hinter_logger_abfrage"] == "ja" for z in lines):
                cand.append((s, lines))
        if not cand:
            continue
        ctx = context(run["app"], run["file"], targets, cache)
        src = (STUDY / run["run_id"] / "output.java").read_text(encoding="utf-8", errors="replace")
        res = evaluator_result(ctx["orig"], src, ctx)
        by_line = {cr.call.line: cr.call for cr in res.calls}
        thr = catalog_level(ctx["threshold"])
        for s, lines in cand:
            parts = []
            for z in lines:
                c = by_line[int(z)]
                q = call_queries(res.jf, c)
                parts.append((z, c.level, c.guard, q, effective_extra(c.level, thr, c.guard, q)))
            if all(x[4] for x in parts):
                out.append({"run": run, "site_id": s["site_id"], "wirksam_bewerter": s["wirksam"],
                            "zeilen": ";".join(x[0] for x in parts),
                            "stufen": ";".join(x[1] for x in parts),
                            "abfragen": ";".join(",".join(sorted(x[3])) or "-" for x in parts)})
    return out


def cmd_zusatz(runs: list[dict]) -> list[dict]:
    n_sites = site_counts()
    extra = extra_sites(runs)
    add0, adda = Counter(), Counter()
    for e in extra:
        r = e["run"]
        k = (r["app"], r["model"], r["prompt"], r["datei"], r["repetition"])
        adda[k] += 1
        if r["ok"]:
            add0[k] += 1
    tabs = {}
    for name, k0, add in (("nk0", True, add0), ("alle", False, adda)):
        h = coverage_table(runs, n_sites, k0)
        tabs[name] = (h, {k: v + add[k] for k, v in h.items()})
    rows, changed = [], set()
    for a in ("roller", "teedy"):
        for m in MODELS:
            diff = {}
            for name, (hb, hz) in tabs.items():
                for tag, h in (("bewerter", hb), ("zusatz", hz)):
                    diff[name, tag] = 100 * (cell_coverage(h, n_sites, a, m, "p2") - cell_coverage(h, n_sites, a, m, "p1"))
            for pr in PROMPTS:
                cov = {(name, tag): cell_coverage(h, n_sites, a, m, pr)
                       for name, (hb, hz) in tabs.items() for tag, h in (("bewerter", hb), ("zusatz", hz))}
                if any(abs(cov[n, "bewerter"] - cov[n, "zusatz"]) > 0 for n in tabs):
                    changed.add((a, m, pr))
                rows.append([a, m, pr,
                             round(cov["nk0", "bewerter"], 4), round(cov["nk0", "zusatz"], 4),
                             round(cov["alle", "bewerter"], 4), round(cov["alle", "zusatz"], 4),
                             round(diff["nk0", "bewerter"], 2), round(diff["nk0", "zusatz"], 2),
                             round(diff["alle", "bewerter"], 2), round(diff["alle", "zusatz"], 2)])
    write_csv(OUT / "zusatz_loggerabfrage.csv",
              ["anwendung", "modell", "prompt",
               "abdeckung_nicht_kompilierend_0_bewerter", "abdeckung_nicht_kompilierend_0_zusatz",
               "abdeckung_alle_laeufe_bewerter", "abdeckung_alle_laeufe_zusatz",
               "differenz_p2_p1_pp_nicht_kompilierend_0_bewerter", "differenz_p2_p1_pp_nicht_kompilierend_0_zusatz",
               "differenz_p2_p1_pp_alle_laeufe_bewerter", "differenz_p2_p1_pp_alle_laeufe_zusatz"], rows)
    srows = [[e["run"]["run_id"], e["run"]["app"], e["run"]["model"], e["run"]["prompt"], e["run"]["datei"],
              e["site_id"], e["zeilen"], e["stufen"], e["abfragen"], "ja" if e["run"]["ok"] else "nein",
              e["wirksam_bewerter"], "ja"]
             for e in sorted(extra, key=lambda e: (e["run"]["run_id"], e["site_id"]))
             if (e["run"]["app"], e["run"]["model"], e["run"]["prompt"]) in changed]
    write_csv(OUT / "zusatz_loggerabfrage_stellen.csv",
              ["lauf", "anwendung", "modell", "prompt", "datei", "soll_stelle", "zeilen", "stufen", "abfragen",
               "baut_und_tests_bestanden", "wirksam_bewerter", "wirksam_zusatz"], srows)
    return extra


# ----- Einzelfelder und Struktur über Summen je Zelle (D46 (9)) ----------------

FIELD_NAMES = ["F10", "F11", "F12", "F18", "F19", "F20"]
F18_OBJECT = "F18_mit_schluessel_object"
STRUCT_NAMES = ["fester_ereignisbezeichner", "schluessel_wert", "eigener_logger", "praefix", "korrelations_id"]


def site_field_shares(res, cfs: dict, fields_: list[str]) -> dict[str, list[float]]:
    """Je Feld die Anteile der getroffenen Soll-Stellen, an denen es verlangt war: je Stelle
    das Mittel ihrer Einträge (ja = 1), Einträge „n. a.“ ausgenommen (wie summarize_fields)."""
    from evaluate import site_completeness  # noqa: PLC0415
    from fields import JA, NA  # noqa: PLC0415
    hit = [s for s in res.sites if site_completeness(s, cfs) is not None]
    out = {}
    for f in fields_:
        shares = []
        for s in hit:
            sid = s.site["site_id"]
            vals = [cfs[h.call.key].per_site[sid][f] for h in s.hits
                    if h.call.key in cfs and sid in cfs[h.call.key].per_site]
            vals = [v for v in vals if v != NA]
            if vals:
                shares.append(sum(v == JA for v in vals) / len(vals))
        out[f] = shares
    return out


def run_structure(an, cfs: dict) -> dict[str, tuple[int, int]]:
    """Strukturmerkmale eines Laufs als (Zähler, Nenner), wie summarize_fields:
    fester Ereignisbezeichner und eigener Logger über alle Aufrufe, Schlüssel-Wert-Paare
    über die Aufrufe ohne „n. a.“, Präfix = Aufrufe mit dem häufigsten Präfix des Laufs;
    Korrelations-ID als (1 oder 0, 1) je Lauf."""
    from fields import JA, NA  # noqa: PLC0415
    all_cf = list(cfs.values())
    n = len(all_cf)
    with_vals = [cf for cf in all_cf if cf.key_value != NA]
    prefixes = Counter(an.prefix(cf.views[0]) for cf in all_cf if cf.views and an.prefix(cf.views[0]))
    top = prefixes.most_common(1)[0][1] if prefixes else 0
    corr = bool(an.correlation()) or any(an.correlation_field(v) for cf in all_cf for v in cf.views)
    return {"fester_ereignisbezeichner": (sum(cf.free["F12"] == JA for cf in all_cf), n),
            "schluessel_wert": (sum(cf.key_value == JA for cf in with_vals), len(with_vals)),
            "eigener_logger": (sum(any(an.security_logger(v) for v in cf.views) for cf in all_cf), n),
            "praefix": (top, n),
            "korrelations_id": (int(corr), 1)}


def object_key_rule():
    """Prüfung von F18, die zusätzlich den Schlüssel object vor einem Laufzeitwert als
    erfüllt zählt (wie pruefung_fassung3.py; nur zur Laufzeit, der Bewerter bleibt unverändert)."""
    import re  # noqa: PLC0415

    import fields  # noqa: PLC0415
    obj = re.compile(r"(?<![A-Za-z0-9_])object\s*[=:]\s*[\"'\[(<{]?" + re.escape(fields.VAL), re.IGNORECASE)
    rule = fields.Analysis._object

    def with_key(self, v):
        return rule(self, v) or bool(obj.search(v.text))
    return fields, rule, with_key


def run_sums(run: dict, ctx: dict, ids: set) -> dict:
    """Einzelfelder (Anteile je Stelle) und Struktur eines Laufs; dazu F18 mit dem Schlüssel object."""
    src = (STUDY / run["run_id"] / "output.java").read_text(encoding="utf-8", errors="replace")
    res = evaluator_result(ctx["orig"], src, ctx)
    an, cfs = evaluate.analyse_fields(res, ids)
    shares = site_field_shares(res, cfs, FIELD_NAMES)
    struct = run_structure(an, cfs)
    fields_mod, rule, with_key = object_key_rule()
    fields_mod.Analysis._object = with_key
    try:
        res2 = evaluator_result(ctx["orig"], src, ctx)
        _, cfs2 = evaluate.analyse_fields(res2, ids)
        shares[F18_OBJECT] = site_field_shares(res2, cfs2, ["F18"])["F18"]
    finally:
        fields_mod.Analysis._object = rule
    return {"shares": shares, "struct": struct}


def check_summary(run: dict, data: dict) -> None:
    """Abgleich mit summary.json des Laufs: dieselben Zahlen wie der Bewerter."""
    s = json.loads((run["dir"] / "summary.json").read_text(encoding="utf-8"))
    for f in FIELD_NAMES:
        sh, ref = data["shares"][f], s["felder"]["je_feld"][f]
        if len(sh) != ref["stellen_verlangt"] or (round(sum(sh) / len(sh), 4) if sh else None) != ref["anteil"]:
            raise SystemExit(f"{run['run_id']}: {f} weicht von summary.json ab")
    st, ref = data["struct"], s["struktur_vorlaeufig"]
    checks = [(st["fester_ereignisbezeichner"], (ref["a_fester_bezeichner"]["log_aufrufe"], ref["log_aufrufe"])),
              (st["schluessel_wert"], (ref["b_schluessel_wert"]["log_aufrufe"], ref["b_schluessel_wert"]["log_aufrufe_mit_werten"]))]
    for got, want in checks:
        if tuple(got) != tuple(want):
            raise SystemExit(f"{run['run_id']}: Struktur weicht von summary.json ab")
    n = ref["log_aufrufe"]
    for key, name in (("praefix", "anteil_praefix"), ("eigener_logger", "anteil_eigener_logger")):
        z = st[key][0]
        if (round(z / n, 4) if n else None) != ref["c_kennzeichnung"][name]:
            raise SystemExit(f"{run['run_id']}: {key} weicht von summary.json ab")
    if bool(st["korrelations_id"][0]) != ref["d_korrelations_id"]["eingefuehrt"]:
        raise SystemExit(f"{run['run_id']}: Korrelations-ID weicht von summary.json ab")


def sum_cell(datas: list[dict]) -> dict:
    """Summen über die Läufe einer Zelle: Einzelfelder (erfüllt, verlangt), Struktur (Zähler, Nenner)."""
    out = {}
    for f in [*FIELD_NAMES, F18_OBJECT]:
        sh = [x for d in datas for x in d["shares"][f]]
        out[f] = (sum(sh), len(sh))
    for k in STRUCT_NAMES:
        out[k] = (sum(d["struct"][k][0] for d in datas), sum(d["struct"][k][1] for d in datas))
    return out


def cmd_summen(runs: list[dict]) -> None:
    runs = [r for r in runs if r["ausgabe"] and r["dir"] is not None]
    targets = evaluate.load_yaml(ROOT / "targets.yaml")
    ids = evaluate.catalog_ids()
    cache: dict = {}
    data = {}
    for r in runs:
        d = run_sums(r, context(r["app"], r["file"], targets, cache), ids)
        check_summary(r, d)
        data[r["run_id"]] = d
    frows, srows = [], []
    for a in ("roller", "teedy"):
        for m in MODELS:
            for pr in PROMPTS:
                sel = [r for r in runs if (r["app"], r["model"], r["prompt"]) == (a, m, pr)]
                c_all = sum_cell([data[r["run_id"]] for r in sel])
                c_ok = sum_cell([data[r["run_id"]] for r in sel if r["ok"]])
                for f in [*FIELD_NAMES, F18_OBJECT]:
                    line = [a, m, pr, f]
                    for c in (c_all, c_ok):
                        z, n = c[f]
                        line += [round(z, 4), n, share(z, n)]
                    frows.append(line)
                for k in STRUCT_NAMES:
                    line = [a, m, pr, k]
                    for c in (c_all, c_ok):
                        z, n = c[k]
                        line += [z, n, share(z, n)]
                    srows.append(line)
    cols = ["zaehler_alle", "nenner_alle", "wert_alle", "zaehler_kompilierend", "nenner_kompilierend",
            "wert_kompilierend"]
    write_csv(OUT / "felder_summen.csv", ["anwendung", "modell", "prompt", "feld", *cols], frows)
    write_csv(OUT / "struktur_summen.csv", ["anwendung", "modell", "prompt", "merkmal", *cols], srows)


# ----- Log-Stufe und Katalogname über Summen je Zelle ---------------------------

LEVEL_LOW, CATALOG_NAME = "stufe_zu_niedrig", "f12_katalogname"


def level_and_name_counts(sites: list[dict], calls: list[dict]) -> dict[str, tuple[int, int]]:
    """Ein Lauf als (Zähler, Nenner): Treffer mit stufe_zu_niedrig unter allen Treffern (T und T*)
    und Log-Aufrufe mit dem Katalognamen unter den Log-Aufrufen an einer Soll-Stelle, die eine
    feste Ereigniskennung haben (F12 erfüllt, D47)."""
    hits = [s for s in sites if s["zeichen"] in ("T", "T*")]
    with_id = [c for c in calls if c["soll_stellen"] and "ja" in c["F12"].split("|")]
    return {LEVEL_LOW: (sum(LEVEL_LOW in s["mangel"].split(";") for s in hits), len(hits)),
            CATALOG_NAME: (sum("ja" in c["f12_katalogname"].split("|") for c in with_id), len(with_id))}


def cmd_stufe(runs: list[dict]) -> None:
    runs = [r for r in runs if r["ausgabe"] and r["dir"] is not None]
    data = {}
    for r in runs:
        d = level_and_name_counts(read_csv(r["dir"] / "sites.csv"), read_csv(r["dir"] / "calls.csv"))
        f = json.loads((r["dir"] / "summary.json").read_text(encoding="utf-8"))["felder"]
        if d[CATALOG_NAME][0] != f["f12_bezeichner_gleich_katalogname"]["log_aufrufe"]:
            raise SystemExit(f"{r['run_id']}: Katalogname weicht von summary.json ab")
        data[r["run_id"]] = d
    rows = []
    for a in ("roller", "teedy"):
        for m in MODELS:
            for pr in PROMPTS:
                sel = [r for r in runs if (r["app"], r["model"], r["prompt"]) == (a, m, pr)]
                for k in (LEVEL_LOW, CATALOG_NAME):
                    row = [a, m, pr, k]
                    for part in (sel, [r for r in sel if r["ok"]]):
                        z, n = (sum(data[r["run_id"]][k][i] for r in part) for i in (0, 1))
                        row += [z, n, share(z, n)]
                    rows.append(row)
    write_csv(OUT / "stufe_katalogname_summen.csv",
              ["anwendung", "modell", "prompt", "merkmal", "zaehler_alle", "nenner_alle", "wert_alle",
               "zaehler_kompilierend", "nenner_kompilierend", "wert_kompilierend"], rows)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Auswertung nach D45")
    ap.add_argument("teil", choices=["herkunft", "auswertung", "alle", "zusatz", "summen", "stufe"])
    args = ap.parse_args(argv)
    if args.teil in ("herkunft", "alle"):
        rows = cmd_herkunft()
        c = Counter(r[8] for r in rows)
        print(f"{len(rows)} Log-Aufrufe: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    if args.teil in ("auswertung", "alle"):
        runs = load_runs()
        cmd_ff4(runs)
        cmd_ff3(runs)
        cmd_praezision(runs)
    if args.teil in ("auswertung", "alle", "zusatz"):
        extra = cmd_zusatz(load_runs())
        print(f"Zusatzrechnung Logger-Abfragen: {len(extra)} Stellen")
    if args.teil in ("auswertung", "alle", "summen"):
        cmd_summen(load_runs())
    if args.teil in ("auswertung", "alle", "stufe"):
        cmd_stufe(load_runs())
    if args.teil in ("auswertung", "alle", "summen", "stufe"):
        print(f"Tabellen in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
