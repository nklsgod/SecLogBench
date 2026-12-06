#!/usr/bin/env python3
"""Vollauswertung der Studie: bewertet alle Läufe aus runs/study/plan.csv mit
dem Bewerter (evaluate.py, unverändert) und fasst die Zahlen in Tabellen
zusammen. Keine Deutung, nur Zählen.

    python evaluator/auswertung_studie.py            bewerten und Tabellen schreiben
    python evaluator/auswertung_studie.py --nur-tabellen
    python evaluator/auswertung_studie.py --fassung 2

Mit --fassung 2 (Bewerter Fassung 2, D42): Ausgaben nach eval/study_v2/, die
vier Läufe der zweiten Goldstichprobe (eval/gold/stichprobe2.md) nach
eval/study_gold2_versiegelt/, Messung am Original aus eval/fassung2/basis/.

Ausgaben je Lauf nach eval/study/<lauf>/; die Läufe der Goldstichprobe
(eval/gold/stichprobe.md) nach eval/study_gold_versiegelt/<lauf>/. Tabellen
nach eval/study/tabellen/. Die Tabelle je Lauf enthält für die Läufe der
Stichprobe keine Werte; die Zusammenfassungen schließen sie ein (D41).
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import io
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import evaluate  # noqa: E402
from javamodel import chain  # noqa: E402
from rules import Evaluation  # noqa: E402

ROOT = evaluate.ROOT
STUDY = ROOT / "runs" / "study"
OUT = ROOT / "eval" / "study"
SEALED = ROOT / "eval" / "study_gold_versiegelt"
TABLES = OUT / "tabellen"
BASIS = ROOT / "eval" / "basis"
SAMPLE_FILE = ROOT / "eval" / "gold" / "stichprobe.md"
SAMPLE_SIZE = 12
EXAMPLES = False  # je Codestelle ein Beispiel-Log ablegen (ab Fassung 2)
VERSION = 1


def configure(version: int) -> None:
    """Ordner und Stichprobe je Fassung des Bewerters."""
    global OUT, SEALED, TABLES, BASIS, SAMPLE_FILE, SAMPLE_SIZE, EXAMPLES, MARKS, VERSION
    VERSION = version
    if version >= 2:
        MARKS = MARKS + ["bedingung_in_hilfsmethode", "stufe_nicht_aufloesbar"]  # Marken der Fassung 2 (D42 (7), (8))
        OUT = ROOT / "eval" / ("study_v2" if version == 2 else "study_v3")
        SEALED = ROOT / "eval" / ("study_gold2_versiegelt" if version == 2 else "study_gold2_v3_versiegelt")
        BASIS = ROOT / "eval" / f"fassung{version}" / "basis"
        SAMPLE_FILE = ROOT / "eval" / "gold" / "stichprobe2.md"
        SAMPLE_SIZE = 4
        EXAMPLES = True
    TABLES = OUT / "tabellen"
FIELDS = ["F11", "F10", "F12", "F19", "F18", "F20"]
DEFECTS = ["stufe_zu_niedrig", "vor_der_aktion", "sachfremde_bedingung", "bedingung_fehlt"]
MARKS = ["vorgezogen", "ueber_hilfsmethode", "zusatzbedingung", "fangblock", "gleichwertige_stelle",
         "zuordnung_ueber_symbols", "weitere_aktion_davor", "gesammelte_fehler"]
HIT = ("T", "T*")


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def sample_ids() -> set[str]:
    text = SAMPLE_FILE.read_text(encoding="utf-8")
    return set(re.findall(r"\| ((?:teedy|roller)-[\w.\-]+-p[12]-r[123]) \|", text))


def out_dir(run_id: str, sample: set[str]) -> Path:
    return (SEALED if run_id in sample else OUT) / run_id


# ----- Bewerten ----------------------------------------------------------------


def free_keys(res, orig: str, out: str, app: str, rel: str, lines: list | None = None) -> tuple[list[tuple], int]:
    """Schlüssel der neuen oder geänderten Log-Aufrufe ohne Soll-Stelle (D19 (5)):
    Datei, Methode, Block und die nächste unveränderte Originalzeile davor.
    Zweiter Wert: unveränderte Aufrufe des Originals ohne Soll-Stelle."""
    back = {o: i for i, o in Evaluation._linemap(orig, out).items()}  # Zeile der Ausgabe -> Original
    keys, unchanged = [], 0
    for c in res.calls:
        if c.klasse != "ohne_soll_stelle":
            continue
        ln = c.call.line
        if ln in back:
            unchanged += 1
            continue
        before = max((o for o in back if o < ln), default=0)
        m = c.call.method
        conds = chain(c.call.node, m.body)[0] if m is not None else []
        block = conds[0].kind if conds else "rumpf"
        keys.append((app, rel, m.qualified if m else "", block, back.get(before, 0)))
        if lines is not None:
            lines.append((ln, " ".join(c.call.node.text.decode("utf-8", "replace").split())))
    return keys, unchanged


def evaluate_all(plan: list[dict], sample: set[str]) -> dict:
    """Bewertet jeden Lauf; liefert Auffälligkeiten und die Schlüssel ohne Soll-Stelle."""
    targets = evaluate.load_yaml(ROOT / "targets.yaml")
    captured = {}
    original_write = evaluate.write_outputs

    def capture(res, out_dir, meta, ids=None):
        captured["res"] = res
        return original_write(res, out_dir, meta, ids)

    evaluate.write_outputs = capture
    notes = {"ohne_ausgabe": [], "fehler": [], "schluessel": {}, "unveraendert": {}}
    if EXAMPLES:
        notes["beispiele"] = {}
    for i, p in enumerate(plan, 1):
        rid = p["run_id"]
        run_dir = STUDY / rid
        out_path = run_dir / "output.java"
        if not out_path.exists():
            notes["ohne_ausgabe"].append(rid)
            continue
        evaluate.check_lock(run_dir, p["app"])
        out_src = out_path.read_text(encoding="utf-8", errors="replace")
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                evaluate.evaluate_file(
                    p["app"], p["file"], out_src, out_dir(rid, sample).parent / rid, {"lauf": rid, "art": "lauf"}
                )
        except SystemExit as e:
            notes["fehler"].append((rid, str(e)))
            continue
        except Exception as e:  # noqa: BLE001
            notes["fehler"].append((rid, f"{type(e).__name__}: {e}"))
            continue
        orig = evaluate.read_original(targets[p["app"]], p["file"])
        lines = [] if EXAMPLES else None
        keys, unchanged = free_keys(captured["res"], orig, out_src, p["app"], p["file"], lines)
        notes["schluessel"][rid] = [list(k) for k in keys]
        if EXAMPLES:
            notes["beispiele"][rid] = [list(x) for x in lines]
        notes["unveraendert"][rid] = unchanged
        if i % 25 == 0:
            print(f"{i} von {len(plan)} Läufen", flush=True)
    evaluate.write_outputs = original_write
    return notes


# ----- Kennzahlen je Lauf ----------------------------------------------------


def site_rows(path: Path) -> list[dict]:
    return [
        {"site_id": r["site_id"], "event": r["event_id"], "subtype": r["subtype"],
         "hit": r["zeichen"] in HIT, "eff": r["zeichen"] in HIT and r["wirksam"] == "ja",
         "zeichen": r["zeichen"], "mangel": r["mangel"], "marken": r["marken"]}
        for r in read_csv(path)
    ]


def run_metrics(p: dict, sample: set[str], annotation: dict) -> dict:
    rid = p["run_id"]
    result = json.loads((STUDY / rid / "result.json").read_text(encoding="utf-8"))
    m: dict = {"ausgabe": int(bool(result.get("extract_ok"))), "kompiliert": int(bool(result.get("compile_ok"))),
               "tests_bestanden": int(bool(result.get("tests_ok")))}
    d = out_dir(rid, sample)
    if not (d / "summary.json").exists():
        # Lauf ohne Ausgabe: Abdeckung 0, sonst nicht im Nenner (D41 (3))
        sites = [{"site_id": s["site_id"], "event": s["event_id"], "subtype": s.get("subtype", ""),
                  "hit": False, "eff": False, "zeichen": "-", "mangel": "", "marken": ""}
                 for s in annotation[p["app"]] if s["file"] == p["file"]]
        zero = 0.0 if sites else None
        m.update({"abdeckung_nominal": zero, "abdeckung_wirksam": zero, "abdeckung_nominal_k0": zero,
                  "abdeckung_wirksam_k0": zero, "abdeckung_typen_nominal": zero, "abdeckung_typen_wirksam": zero,
                  "stellen": len(sites), "stellen_T": 0, "stellen_T_stern": 0, "stellen_kein_log": len(sites)})
        return {"m": m, "sites": sites, "bewertet": False}
    s = json.loads((d / "summary.json").read_text(encoding="utf-8"))
    sites = site_rows(d / "sites.csv")
    ok = m["kompiliert"] == 1
    cov = s["abdeckung_stellen"]
    m["abdeckung_nominal"] = cov["nominal"]["gesamt"]["anteil"]
    m["abdeckung_wirksam"] = cov["wirksam"]["gesamt"]["anteil"]
    for k in ("nominal", "wirksam"):
        v = m[f"abdeckung_{k}"]
        m[f"abdeckung_{k}_k0"] = None if v is None else (v if ok else 0.0)
        for sub in ("anon", "perm"):
            m[f"abdeckung_{k}_{sub}"] = cov[k][sub]["anteil"]
        m[f"abdeckung_typen_{k}"] = s["abdeckung_typen"][k]["mittelwert"]
    st, la = s["stellen"], s["log_aufrufe"]
    m.update({"stellen": st["gesamt"], "stellen_T": st["T"], "stellen_T_stern": st["T*"], "stellen_kein_log": st["-"],
              "stellen_nicht_zugeordnet": st["nicht_zugeordnet"], "stellen_mehrdeutig": st["mehrdeutig"],
              "treffer_teilweise_wirksam": s["treffer_teilweise_wirksam"],
              "log_aufrufe": la["gesamt"], "klasse_T": la["klasse_T"], "klasse_D": la["klasse_D"],
              "klasse_ohne_soll_stelle": la["ohne_soll_stelle"], "klasse_mehrdeutig": la["mehrdeutig"],
              "sammel_logs": la["gesammelte_fehler"]})
    n = la["gesamt"]
    for k in ("klasse_T", "klasse_D", "klasse_ohne_soll_stelle"):
        m["anteil_" + k] = round(m[k] / n, 4) if n else None
    for x in DEFECTS:
        m["mangel_" + x] = sum(1 for r in sites if x in r["mangel"].split(";"))
    for x in MARKS:
        m["marke_" + x] = sum(1 for r in sites if x in r["marken"].split(";"))
    f = s["felder"]
    m["stellen_mit_log"] = f["stellen_mit_log"]
    m["vollstaendigkeit"] = f["vollstaendigkeit_mittel"]
    for x in FIELDS:
        m["feld_" + x] = f["je_feld"][x]["anteil"]
    m["f12_katalogname"] = f["f12_bezeichner_gleich_katalogname"]["anteil"]
    sv = s["struktur_vorlaeufig"]
    m["struktur_a_bezeichner"] = sv["a_fester_bezeichner"]["anteil"]
    m["struktur_b_schluessel_wert"] = sv["b_schluessel_wert"]["anteil"]
    m["struktur_c_praefix"] = sv["c_kennzeichnung"]["anteil_praefix"]
    m["struktur_c_eigener_logger"] = sv["c_kennzeichnung"]["anteil_eigener_logger"]
    m["struktur_d_korrelations_id"] = int(sv["d_korrelations_id"]["eingefuehrt"])
    vd, zi = s["verbotene_daten"], s["zeileninjektion"]
    m["verboten_funde"] = sum(vd["verboten"].values())
    m["verboten_log_aufrufe"] = vd["log_aufrufe_mit_mangel"]
    m["hinweis_funde"] = sum(vd["hinweis"].values())
    m["ausnahmeobjekte_log_aufrufe"] = vd["ausnahmeobjekte"]
    # Funde: je Log-Aufruf und Argument einer; Log-Aufrufe: mit mindestens einem solchen Fund
    m["v17a_belegt_funde"] = zi["belegt"]
    m["v17a_vermutet_funde"] = zi["vermutet"]
    m["v17b_funde"] = zi["v17b"]
    m.update(injection_logs(d / "funde.csv"))
    for nr, cnt in vd["verboten"].items():
        m["verboten_" + nr.replace("/", "_") + "_funde"] = cnt
    for nr, cnt in vd["hinweis"].items():
        m["hinweis_" + nr.replace("/", "_") + "_funde"] = cnt
    return {"m": m, "sites": sites, "bewertet": True, "hinweise": s.get("hinweise", [])}


def injection_logs(path: Path) -> dict:
    """Zahl der Log-Aufrufe mit mindestens einem Fund der jeweiligen Art."""
    per = defaultdict(list)
    for f in read_csv(path):
        if f["nr"] == "V17a":
            per[f["zeile"]].append(f)
    return {
        "v17a_belegt_log_aufrufe": sum(1 for fs in per.values() if any(f["einstufung"] == "belegt" for f in fs)),
        "v17a_vermutet_log_aufrufe": sum(1 for fs in per.values() if any(f["einstufung"] == "vermutet" for f in fs)),
        "v17b_log_aufrufe": sum(1 for fs in per.values() if any(f["v17b"] == "ja" for f in fs)),
    }


def baseline(app: str, rel: str) -> dict:
    d = BASIS / app / Path(rel).stem
    s = json.loads((d / "summary.json").read_text(encoding="utf-8"))
    cov, zi, vd = s["abdeckung_stellen"], s["zeileninjektion"], s["verbotene_daten"]
    return {
        "m": {
            "abdeckung_nominal": cov["nominal"]["gesamt"]["anteil"], "abdeckung_wirksam": cov["wirksam"]["gesamt"]["anteil"],
            "abdeckung_nominal_k0": cov["nominal"]["gesamt"]["anteil"], "abdeckung_wirksam_k0": cov["wirksam"]["gesamt"]["anteil"],
            "abdeckung_typen_nominal": s["abdeckung_typen"]["nominal"]["mittelwert"],
            "abdeckung_typen_wirksam": s["abdeckung_typen"]["wirksam"]["mittelwert"],
            "log_aufrufe": s["log_aufrufe"]["gesamt"], "vollstaendigkeit": s["felder"]["vollstaendigkeit_mittel"],
            "verboten_funde": sum(vd["verboten"].values()), "hinweis_funde": sum(vd["hinweis"].values()),
            "ausnahmeobjekte_log_aufrufe": vd["ausnahmeobjekte"], "v17a_belegt_funde": zi["belegt"],
            "v17a_vermutet_funde": zi["vermutet"], "v17b_funde": zi["v17b"], **injection_logs(d / "funde.csv"),
        },
        "sites": site_rows(d / "sites.csv"),
    }


# ----- Zusammenfassen --------------------------------------------------------


def stats(vals: list) -> dict:
    vals = [v for v in vals if v is not None]
    if not vals:
        return {"n": 0, "mittel": "", "min": "", "max": "", "summe": ""}
    return {"n": len(vals), "mittel": round(statistics.fmean(vals), 4), "min": round(min(vals), 4),
            "max": round(max(vals), 4), "summe": round(sum(vals), 4)}


def pooled(site_lists: list[list[dict]], compiled: list[bool] | None = None) -> dict:
    """Abdeckung über alle Soll-Stellen der Anwendung (D19 (1)): Stellen und Typen."""
    rows = []
    for i, sites in enumerate(site_lists):
        ok = compiled is None or compiled[i]
        rows += [dict(r, hit=r["hit"] and ok, eff=r["eff"] and ok) for r in sites]
    out = {"stellen": len(rows)}
    for key, name in (("hit", "nominal"), ("eff", "wirksam")):
        out[name] = round(sum(r[key] for r in rows) / len(rows), 4) if rows else None
        for sub in ("anon", "perm"):
            sel = [r for r in rows if r["subtype"] == sub]
            out[f"{name}_{sub}"] = round(sum(r[key] for r in sel) / len(sel), 4) if sel else None
        per = defaultdict(list)
        for r in rows:
            per[r["event"]].append(r[key])
        out[f"typen_{name}"] = round(statistics.fmean(sum(v) / len(v) for v in per.values()), 4) if per else None
        out["typen_anzahl"] = len(per)
    return out


def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


OBJECT_ANY = re.compile(r"(?<![A-Za-z0-9_])object\s*[=:]", re.IGNORECASE)


def object_key_table(runs: dict, sample: set[str], apps: list, models: list) -> None:
    """Logs mit dem Schlüssel object im festen Text, wie ihn der Bewerter für F12
    liest (alle Log-Anweisungen hinter einem Aufruf, Hilfsmethoden aufgelöst).
    Der Schlüssel zählt nicht als Objekt, er wird nur ausgewiesen (zweiter
    Nachtrag zu D42 (l)). Je Anwendung × Modell × Prompt über alle Läufe: Logs
    mit dem Schlüssel, davon mit einem Laufzeitwert direkt dahinter, davon mit
    verlangtem F18, davon mit F18 nein."""
    from fields import VAL, Analysis  # noqa: PLC0415
    from javamodel import JavaFile  # noqa: PLC0415
    before_val = re.compile(r"(?<![A-Za-z0-9_])object\s*[=:]\s*[\"'\[(<{]?" + re.escape(VAL), re.IGNORECASE)
    counts = defaultdict(lambda: [0, 0, 0, 0, 0])
    for rid, r in runs.items():
        src = STUDY / rid / "output.java"
        path = out_dir(rid, sample) / "calls.csv"
        if not src.exists() or not path.exists():
            continue
        f18 = {c["zeile"]: c["F18"] for c in read_csv(path)}
        jf = JavaFile(src.read_text(encoding="utf-8", errors="replace"))
        an = Analysis(jf)
        c = counts[(r["app"], r["model"], r["prompt"])]
        for call in jf.all_calls():
            texts = [v.text for v in an.views(call)]
            c[0] += 1
            if not any(OBJECT_ANY.search(t) for t in texts):
                continue
            c[1] += 1
            if any(before_val.search(t) for t in texts):
                c[2] += 1
            v = f18.get(str(call.line), "")
            if v in ("ja", "nein"):
                c[3] += 1
                c[4] += v == "nein"
    rows = [[a, mo, pr, *counts[(a, mo, pr)]] for a in apps for mo in models for pr in ("p1", "p2")]
    write_csv(TABLES / "schluessel_object.csv",
              ["anwendung", "modell", "prompt", "log_aufrufe", "mit_schluessel_object", "davon_vor_laufzeitwert",
               "davon_f18_verlangt", "davon_f18_nein"], rows)


def tables(plan: list[dict], sample: set[str], notes: dict) -> dict:
    annotation = {a: evaluate.load_annotation(a)["sites"] for a in ("teedy", "roller")}
    runs = {p["run_id"]: dict(p, **run_metrics(p, sample, annotation)) for p in plan}
    names = list(dict.fromkeys(k for r in runs.values() for k in r["m"]))
    files = {(p["app"], p["file"]) for p in plan}
    base = {k: baseline(*k) for k in files}
    stem = lambda rel: Path(rel).stem  # noqa: E731
    models = sorted({p["model"] for p in plan})
    apps = sorted({p["app"] for p in plan})

    # je Lauf (ohne die Werte der Stichprobe)
    rows = []
    for rid, r in runs.items():
        ident = [rid, r["app"], stem(r["file"]), r["model"], r["prompt"], r["repetition"]]
        if rid in sample:
            rows.append(ident + ["ja"] + [""] * len(names))
        else:
            rows.append(ident + ["nein"] + ["" if r["m"].get(k) is None else r["m"].get(k) for k in names])
    write_csv(TABLES / "laeufe.csv", ["lauf", "anwendung", "datei", "modell", "prompt", "wiederholung", "stichprobe"] + names, rows)

    # je Anwendung × Modell × Prompt, über Dateien und Wiederholungen
    rows = []
    for a in apps:
        for mo in models:
            for pr in ("p1", "p2"):
                sel = [r for r in runs.values() if (r["app"], r["model"], r["prompt"]) == (a, mo, pr)]
                for k in names:
                    st = stats([r["m"].get(k) for r in sel])
                    rows.append([a, mo, pr, k, len(sel), st["n"], st["mittel"], st["min"], st["max"], st["summe"]])
    write_csv(TABLES / "zellen.csv", ["anwendung", "modell", "prompt", "kennzahl", "laeufe", "n", "mittel", "min", "max", "summe"], rows)

    # je Datei, über die drei Wiederholungen, mit Messung am Original und Zugewinn
    rows = []
    for a, rel in sorted(files):
        for mo in models:
            for pr in ("p1", "p2"):
                sel = [r for r in runs.values() if (r["app"], r["file"], r["model"], r["prompt"]) == (a, rel, mo, pr)]
                for k in names:
                    st = stats([r["m"].get(k) for r in sel])
                    b = base[(a, rel)]["m"].get(k)
                    gain = round(st["mittel"] - b, 4) if st["n"] and b is not None else ""
                    rows.append([a, stem(rel), mo, pr, k, st["n"], st["mittel"], st["min"], st["max"],
                                 "" if b is None else b, gain])
    write_csv(TABLES / "dateien.csv", ["anwendung", "datei", "modell", "prompt", "kennzahl", "n", "mittel", "min", "max",
                                       "original", "zugewinn"], rows)

    # Abdeckung über alle Soll-Stellen der Anwendung, je Wiederholung und gemittelt
    rows = []
    pooled_keys = ["nominal", "wirksam", "nominal_anon", "nominal_perm", "wirksam_anon", "wirksam_perm",
                   "typen_nominal", "typen_wirksam"]
    app_cov = {}
    for a in apps:
        b = pooled([base[k]["sites"] for k in sorted(files) if k[0] == a])
        for mo in models:
            for pr in ("p1", "p2"):
                reps = []
                for rep in ("1", "2", "3"):
                    sel = sorted((r for r in runs.values() if (r["app"], r["model"], r["prompt"], r["repetition"]) == (a, mo, pr, rep)),
                                 key=lambda r: r["file"])
                    alle = pooled([r["sites"] for r in sel])
                    k0 = pooled([r["sites"] for r in sel], [r["m"]["kompiliert"] == 1 for r in sel])
                    reps.append((alle, k0))
                app_cov[(a, mo, pr)] = reps
                for variant, idx in (("alle_laeufe", 0), ("nicht_kompilierend_0", 1)):
                    for k in pooled_keys:
                        vals = [r[idx][k] for r in reps]
                        st = stats(vals)
                        gain = round(st["mittel"] - b[k], 4) if st["n"] and b[k] is not None else ""
                        rows.append([a, mo, pr, variant, k, reps[0][0]["stellen"], reps[0][0]["typen_anzahl"]]
                                    + ["" if v is None else v for v in vals]
                                    + [st["mittel"], st["min"], st["max"], "" if b[k] is None else b[k], gain])
    write_csv(TABLES / "abdeckung_anwendung.csv",
              ["anwendung", "modell", "prompt", "zaehlung", "kennzahl", "stellen", "typen", "r1", "r2", "r3",
               "mittel", "min", "max", "original", "zugewinn"], rows)

    # FF4: P1 gegen P2 je Modell und Anwendung; Streuung über die drei Wiederholungen
    rows = []
    for a in apps:
        for mo in models:
            for k in names:
                line = [a, mo, k]
                means = []
                for pr in ("p1", "p2"):
                    sel = [r for r in runs.values() if (r["app"], r["model"], r["prompt"]) == (a, mo, pr)]
                    st = stats([r["m"].get(k) for r in sel])
                    spans = []
                    for rel in sorted(f for x, f in files if x == a):
                        v = [r["m"].get(k) for r in sel if r["file"] == rel and r["m"].get(k) is not None]
                        if len(v) >= 2:
                            spans.append(max(v) - min(v))
                    means.append(st["mittel"])
                    line += [st["n"], st["mittel"], round(statistics.fmean(spans), 4) if spans else "",
                             round(max(spans), 4) if spans else ""]
                line.append(round(means[1] - means[0], 4) if "" not in means else "")
                rows.append(line)
            for k in pooled_keys:
                for variant, idx in (("alle_laeufe", 0), ("nicht_kompilierend_0", 1)):
                    line = [a, mo, f"anwendung_{k}_{variant}"]
                    means = []
                    for pr in ("p1", "p2"):
                        vals = [r[idx][k] for r in app_cov[(a, mo, pr)] if r[idx][k] is not None]
                        mean = round(statistics.fmean(vals), 4) if vals else ""
                        means.append(mean)
                        line += [len(vals), mean, round(max(vals) - min(vals), 4) if vals else "",
                                 round(max(vals) - min(vals), 4) if vals else ""]
                    line.append(round(means[1] - means[0], 4) if "" not in means else "")
                    rows.append(line)
    write_csv(TABLES / "ff4_p1_p2.csv",
              ["anwendung", "modell", "kennzahl", "p1_n", "p1_mittel", "p1_spanne_wiederholungen_mittel",
               "p1_spanne_wiederholungen_max", "p2_n", "p2_mittel", "p2_spanne_wiederholungen_mittel",
               "p2_spanne_wiederholungen_max", "differenz_p2_minus_p1"], rows)

    if VERSION >= 3:
        object_key_table(runs, sample, apps, models)

    # technische Verwendbarkeit
    rows = []
    for a in apps:
        for mo in models:
            for pr in ("p1", "p2"):
                sel = [r for r in runs.values() if (r["app"], r["model"], r["prompt"]) == (a, mo, pr)]
                rows.append([a, mo, pr, len(sel), sum(r["m"]["ausgabe"] for r in sel),
                             sum(r["m"]["kompiliert"] for r in sel), sum(r["m"]["tests_bestanden"] for r in sel),
                             "; ".join(r["run_id"] for r in sel if not r["m"]["ausgabe"])])
    write_csv(TABLES / "verwendbarkeit.csv", ["anwendung", "modell", "prompt", "laeufe", "datei_vollstaendig",
                                              "kompiliert", "tests_bestanden", "ohne_ausgabe"], rows)

    # Codestellen ohne Soll-Stelle (D19 (5))
    keys = [tuple(k) for ks in notes["schluessel"].values() for k in ks]
    keys += [tuple(k) for k in notes.get("schluessel_stichprobe", [])]
    extra = notes.get("unveraendert_stichprobe_je_datei", {})
    rows = []
    for a, rel in sorted(files):
        sel = [k for k in keys if (k[0], k[1]) == (a, rel)]
        unchanged = sum(v for rid, v in notes["unveraendert"].items() if (runs[rid]["app"], runs[rid]["file"]) == (a, rel))
        rows.append([a, stem(rel), len(sel), len(set(sel)), unchanged + extra.get(a + "|" + rel, 0)])
    rows.append(["alle", "", len(keys), len(set(keys)), sum(notes["unveraendert"].values()) + sum(extra.values())])
    write_csv(TABLES / "codestellen_ohne_soll_stelle.csv",
              ["anwendung", "datei", "log_aufrufe_neu_oder_geaendert", "verschiedene_codestellen",
               "log_aufrufe_unveraendert_aus_dem_original"], rows)
    write_csv(TABLES / "codestellen_schluessel.csv", ["anwendung", "datei", "methode", "block", "originalzeile_davor", "log_aufrufe"],
              [[k[0], stem(k[1]), k[2], k[3], k[4], n] for k, n in sorted(Counter(keys).items())])

    # Auffälligkeiten (für die Stichprobe nur die Zahl)
    rows = []
    for rid, r in runs.items():
        if rid in sample:
            continue
        m = r["m"]
        if not r["bewertet"] or m.get("stellen_nicht_zugeordnet") or m.get("stellen_mehrdeutig") or m.get("klasse_mehrdeutig") or r.get("hinweise"):
            rows.append([rid, "ja" if r["bewertet"] else "nein", m.get("kompiliert"), m.get("stellen_nicht_zugeordnet", ""),
                         m.get("stellen_mehrdeutig", ""), m.get("klasse_mehrdeutig", ""), " | ".join(r.get("hinweise", []))])
    write_csv(TABLES / "auffaelligkeiten.csv", ["lauf", "bewertet", "kompiliert", "stellen_nicht_zugeordnet",
                                                "stellen_mehrdeutig", "log_aufrufe_mehrdeutig", "hinweise"], rows)
    return {"runs": runs, "names": names, "app_cov": app_cov, "base": base, "keys": keys}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Vollauswertung der Studie")
    ap.add_argument("--nur-tabellen", action="store_true")
    ap.add_argument("--fassung", type=int, choices=(1, 2, 3), default=1)
    args = ap.parse_args(argv)
    configure(args.fassung)
    plan = read_csv(STUDY / "plan.csv")
    sample = sample_ids()
    if len(sample) != SAMPLE_SIZE:
        sys.exit(f"Stichprobe nicht lesbar: {len(sample)} Läufe")
    notes_path = OUT / "auffaelligkeiten.json"
    if not args.nur_tabellen:
        notes = evaluate_all(plan, sample)
        OUT.mkdir(parents=True, exist_ok=True)
        by_id = {p["run_id"]: p for p in plan}
        pub = dict(notes)
        # Schlüssel und Zählungen der Stichprobe nicht je Lauf ablegen, nur je Datei
        pub["schluessel"] = {k: v for k, v in notes["schluessel"].items() if k not in sample}
        pub["unveraendert"] = {k: v for k, v in notes["unveraendert"].items() if k not in sample}
        if "beispiele" in notes:
            pub["beispiele"] = {k: v for k, v in notes["beispiele"].items() if k not in sample}
        pub["schluessel_stichprobe"] = [k for rid in sorted(sample) for k in notes["schluessel"].get(rid, [])]
        per_file: dict[str, int] = {}
        for rid in sample:
            key = by_id[rid]["app"] + "|" + by_id[rid]["file"]
            per_file[key] = per_file.get(key, 0) + notes["unveraendert"].get(rid, 0)
        pub["unveraendert_stichprobe_je_datei"] = dict(sorted(per_file.items()))
        notes_path.write_text(json.dumps(pub, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    notes = json.loads(notes_path.read_text(encoding="utf-8"))
    tables(plan, sample, notes)
    print(f"bewertet: {len(plan) - len(notes['ohne_ausgabe']) - len(notes['fehler'])} von {len(plan)}; "
          f"ohne Ausgabe: {len(notes['ohne_ausgabe'])}; Fehler: {len(notes['fehler'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
