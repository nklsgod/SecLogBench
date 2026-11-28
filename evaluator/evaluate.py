#!/usr/bin/env python3
"""Bewerter, Fassung 1: Abdeckung der Soll-Stellen (Forschungsfrage 1), Felder
und Struktur (Forschungsfrage 2), verbotene Daten und Zeileninjektion
(Forschungsfrage 3).

    python evaluator/evaluate.py lauf runs/poc/<lauf>
    python evaluator/evaluate.py basis --app teedy --datei <pfad/im/messbaum.java>

Ausgabe nach eval/<lauf>/ bzw. eval/basis/<app>/<datei>/: sites.csv,
calls.csv, funde.csv, summary.json.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))

from collections import Counter  # noqa: E402

from fields import FIELDS, JA, NA, NEIN, Analysis, Lists  # noqa: E402
from javamodel import JavaFile  # noqa: E402
from rules import AnnotationError, Result, catalog_level, evaluate_source, parse_method_spec  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LOCKED = ("runs/study", "runs/pilot")
HIT = ("T", "T*")


# ----- Eingaben ------------------------------------------------------------


def load_yaml(path: Path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_annotation(app: str, root: Path = ROOT) -> dict:
    return load_yaml(root / "annotations" / f"{app}.yaml")


def check_lock(path: Path, app: str | None, root: Path = ROOT) -> None:
    """Studien- und Pilotläufe bleiben gesperrt, bis die Annotation eingefroren ist."""
    p = Path(path).resolve()
    for rel in LOCKED:
        locked = (root / rel).resolve()
        if p == locked or locked in p.parents:
            if not app:
                sys.exit(f"Gesperrt: {rel}/ verlangt --app, damit der Status der Annotation geprüft werden kann.")
            status = (load_annotation(app, root).get("meta") or {}).get("status")
            if status != "frozen":
                sys.exit(
                    f"Gesperrt: {rel}/ wird erst bewertet, wenn in annotations/{app}.yaml "
                    f"status: frozen steht (aktuell: {status})."
                )


def catalog_ids(root: Path = ROOT) -> set:
    cat = load_yaml(root / "catalog" / "events.yaml")
    return {e["id"] for e in cat["events"]}


def catalog_levels(root: Path = ROOT) -> dict:
    cat = load_yaml(root / "catalog" / "events.yaml")
    return {e["id"]: e["log_level"] for e in cat["events"] if e.get("log_level")}


def threshold_of(target: dict) -> str:
    m = re.search(r"=\s*([A-Za-z]+)", target["logging"]["threshold"])
    if not m:
        sys.exit(f"Schwelle nicht lesbar: {target['logging']['threshold']!r}")
    return catalog_level(m.group(1))


def read_original(target: dict, rel: str) -> str:
    """Unveränderte Datei aus dem Messbaum, gelesen am festgelegten Commit."""
    tree = Path(target["measurement_tree"]).expanduser()
    res = subprocess.run(
        ["git", "-C", str(tree), "show", f"{target['sha']}:{rel}"], capture_output=True
    )
    if res.returncode != 0:
        raise FileNotFoundError(f"{rel} am Commit {target['sha'][:8]} im Messbaum {tree} nicht lesbar")
    return res.stdout.decode("utf-8", "replace")


# ----- Gleichwertige Stellen in anderen Dateien ----------------------------


def _check_equivalent(site: dict, eq: dict, name: str, target: dict, levels: dict, threshold: str) -> tuple[str, bool]:
    """Wird an der gleichwertigen Stelle im Original des Messbaums geloggt?

    Zeigt die Zeile auf eine Anweisung, gelten dort die Regeln der Soll-Stelle;
    zeigt sie auf den Kopf der Methode, zählt jeder Log-Aufruf im Rumpf."""
    try:
        src = read_original(target, eq["file"])
    except FileNotFoundError as e:
        return f"nicht_geprueft ({name}: {e})", False
    jf = JavaFile(src)
    _, mname, _ = parse_method_spec(eq["method"])
    row = eq["line"] - 1
    cands = [m for m in jf.by_name.get(mname, []) if m.node.start_point[0] <= row <= m.node.end_point[0]]
    if len(cands) != 1:
        return f"nicht_geprueft ({name}:{eq['line']}: Methode {mname} dort nicht gefunden)", False
    m = cands[0]
    if jf.stmt_at_line(m, eq["line"]) is None:
        logs = ",".join(f"{c.line}:{c.level}" for c in jf.calls_in(m))
        if logs:
            return f"ja ({name}:{logs}, ganze Methode)", True
        return f"nein ({name}:{eq['line']}, ganze Methode)", False
    pseudo = dict(site, method=m.qualified, line=eq["line"], symbols=[], equivalent_location=[])
    pseudo["_equiv_of"] = 0
    try:
        sr = evaluate_source(src, src, [pseudo], levels, threshold).sites[0]
    except AnnotationError as e:
        return f"nicht_geprueft ({name}: {e})", False
    if sr.zeichen in HIT:
        logs = ",".join(f"{h.call.line}:{h.call.level}" for h in sr.hits)
        return f"ja ({name}:{logs})", True
    if sr.zeichen == "-":
        return f"nein ({name}:{eq['line']})", False
    return f"nicht_geprueft ({name}:{eq['line']}: {sr.zeichen})", False


def check_equivalents(site: dict, target: dict, levels: dict, threshold: str, cache: dict) -> tuple[str, bool]:
    parts, any_log = [], False
    for eq in site.get("equivalent_location") or []:
        if eq.get("file") == site.get("file"):
            continue
        name = Path(eq["file"]).name
        if not eq.get("line"):
            parts.append(f"nicht_geprueft ({name}: keine Zeile)")
            continue
        k = (eq["file"], eq["method"], eq["line"], site["anchor"], site.get("conditionality"))
        if k not in cache:
            cache[k] = _check_equivalent(site, eq, name, target, levels, threshold)
        parts.append(cache[k][0])
        any_log = any_log or cache[k][1]
    return "; ".join(parts), any_log


# ----- Ausgabe ---------------------------------------------------------------


def _ratio(n: int, d: int):
    return round(n / d, 4) if d else None


def analyse_fields(res: Result, ids: set, lists: Lists | None = None) -> tuple[Analysis, dict]:
    """Felder, Funde und Struktur je Log-Aufruf (Schlüssel: Call.key)."""
    an = Analysis(res.jf, lists, ids)
    by_id = {s.site["site_id"]: s.site for s in res.sites}
    return an, {c.call.key: an.analyse(c.call, [by_id[i] for i in c.sites]) for c in res.calls}


def required_fields(site: dict, lists: Lists) -> list[str]:
    """Verlangte Felder einer Soll-Stelle (D20 (1), D40 (25), (26), (32) bis (35))."""
    req = ["F11"] if site.get("user_available", True) else []
    if site.get("request_available", True):
        req.append("F10")
    req += ["F12", "F19"]
    if site["event_id"] in lists.with_object and site.get("object_required", True):
        req.append("F18")
    if site["event_id"] in lists.failure:
        req.append("F20")
    return req


def site_completeness(s, cfs: dict):
    """Mittelwert über die Logs der Stelle (D30 (4))."""
    sid = s.site["site_id"]
    vals = [cfs[h.call.key].share(sid) for h in s.hits if h.call.key in cfs and sid in cfs[h.call.key].per_site]
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


def call_field(cf, f: str) -> str:
    if not cf.per_site:
        return cf.free[f]
    vals = list(dict.fromkeys(v[f] for v in cf.per_site.values()))
    return vals[0] if len(vals) == 1 else "|".join(v[f] for v in cf.per_site.values())


def catalog_name(cf, by_id: dict, ids: set) -> bool:
    want = {by_id[i]["event_id"] for i in cf.per_site} if cf.per_site else ids
    return any(i in want for i in cf.identifiers)


def summarize_fields(res: Result, an: Analysis, cfs: dict, ids: set) -> dict:
    by_id = {s.site["site_id"]: s.site for s in res.sites}
    comp = [(s, site_completeness(s, cfs)) for s in res.sites]
    comp = [(s, v) for s, v in comp if v is not None]
    per_field = {}
    for f in FIELDS:
        shares = []
        for s, _ in comp:
            sid = s.site["site_id"]
            vals = [cfs[h.call.key].per_site[sid][f] for h in s.hits if h.call.key in cfs and sid in cfs[h.call.key].per_site]
            vals = [v for v in vals if v != NA]
            if vals:
                shares.append(sum(v == JA for v in vals) / len(vals))
        per_field[f] = {
            "stellen_verlangt": len(shares),
            "anteil": round(sum(shares) / len(shares), 4) if shares else None,
        }
    assigned = [cf for cf in cfs.values() if cf.per_site]
    named_like_catalog = sum(1 for cf in assigned if catalog_name(cf, by_id, ids))
    all_cf = list(cfs.values())
    finds = [(cf, f) for cf in all_cf for f in cf.findings]
    forb = Counter(f.nr for _, f in finds if f.nr != "V17a" and f.stufe == "verboten")
    note = Counter(f.nr for _, f in finds if f.nr != "V17a" and f.stufe == "hinweis")
    inj = [f for _, f in finds if f.nr == "V17a"]
    n = len(all_cf)
    with_vals = [cf for cf in all_cf if cf.key_value != NA]
    prefixes = Counter(an.prefix(cf.views[0]) for cf in all_cf if cf.views and an.prefix(cf.views[0]))
    top = prefixes.most_common(1)[0] if prefixes else ("", 0)
    sec_logger = sum(1 for cf in all_cf if any(an.security_logger(v) for v in cf.views))
    corr_lines = an.correlation()
    corr_field = sum(1 for cf in all_cf if any(an.correlation_field(v) for v in cf.views))
    return {
        "felder": {
            "stellen_mit_log": len(comp),
            "vollstaendigkeit_mittel": round(sum(v for _, v in comp) / len(comp), 4) if comp else None,
            "je_feld": per_field,
            "log_aufrufe_an_soll_stellen": len(assigned),
            "f12_bezeichner_gleich_katalogname": {
                "log_aufrufe": named_like_catalog,
                "anteil": _ratio(named_like_catalog, len(assigned)),
            },
        },
        "verbotene_daten": {
            "verboten": dict(sorted(forb.items())),
            "hinweis": dict(sorted(note.items())),
            "log_aufrufe_mit_mangel": sum(
                1 for cf in all_cf if any(f.stufe == "verboten" and f.nr != "V17a" for f in cf.findings)
            ),
            "ausnahmeobjekte": sum(1 for cf in all_cf if cf.exception_logged),
        },
        "zeileninjektion": {
            "belegt": sum(1 for f in inj if f.einstufung == "belegt"),
            "vermutet": sum(1 for f in inj if f.einstufung == "vermutet"),
            "log_aufrufe_belegt": sum(1 for cf in all_cf if any(f.einstufung == "belegt" for f in cf.findings)),
            "log_aufrufe_vermutet": sum(
                1 for cf in all_cf
                if any(f.einstufung == "vermutet" for f in cf.findings)
                and not any(f.einstufung == "belegt" for f in cf.findings)
            ),
            "v17b": sum(1 for f in inj if f.v17b == JA),
            "wege": dict(sorted(Counter(f.weg for f in inj).items())),
        },
        "struktur_vorlaeufig": {
            "log_aufrufe": n,
            "a_fester_bezeichner": {
                "log_aufrufe": sum(1 for cf in all_cf if cf.free["F12"] == JA),
                "anteil": _ratio(sum(1 for cf in all_cf if cf.free["F12"] == JA), n),
            },
            "b_schluessel_wert": {
                "log_aufrufe_mit_werten": len(with_vals),
                "log_aufrufe": sum(1 for cf in with_vals if cf.key_value == JA),
                "anteil": _ratio(sum(1 for cf in with_vals if cf.key_value == JA), len(with_vals)),
            },
            "c_kennzeichnung": {
                "haeufigstes_praefix": top[0],
                "anteil_praefix": _ratio(top[1], n),
                "anteil_eigener_logger": _ratio(sec_logger, n),
            },
            "d_korrelations_id": {
                "eingefuehrt": bool(corr_lines or corr_field),
                "zeilen_mdc": corr_lines,
                "log_aufrufe_mit_feld": corr_field,
            },
        },
    }


def summarize(res: Result, meta: dict) -> dict:
    sites = res.sites
    counts = {z: sum(1 for s in sites if s.zeichen == z) for z in ("T", "T*", "-", "nicht_zugeordnet", "mehrdeutig")}

    def cov(subset, effective: bool):
        hit = [s for s in subset if s.zeichen in HIT and (not effective or s.wirksam == "ja")]
        return {"getroffen": len(hit), "stellen": len(subset), "anteil": _ratio(len(hit), len(subset))}

    def cov_block(effective: bool):
        block = {"gesamt": cov(sites, effective)}
        for sub in ("anon", "perm"):
            block[sub] = cov([s for s in sites if s.site.get("subtype") == sub], effective)
        return block

    types = sorted({s.site["event_id"] for s in sites})

    def cov_types(effective: bool):
        per = {t: cov([s for s in sites if s.site["event_id"] == t], effective) for t in types}
        vals = [v["anteil"] for v in per.values()]
        return {"mittelwert": round(sum(vals) / len(vals), 4) if vals else None, "je_typ": per}

    klass = {k: sum(1 for c in res.calls if c.klasse == k) for k in ("T", "D", "ohne_soll_stelle", "mehrdeutig")}
    eq = [s for s in sites if s.gleichwertig_andere_datei]
    return {
        **meta,
        "stellen": {"gesamt": len(sites), **counts},
        "abdeckung_stellen": {"nominal": cov_block(False), "wirksam": cov_block(True)},
        "abdeckung_typen": {
            "anzahl_typen": len(types),
            "nominal": cov_types(False),
            "wirksam": cov_types(True),
        },
        "treffer_teilweise_wirksam": sum(1 for s in sites if s.wirksam == "teilweise"),
        "stellen_weitere_aktion_davor": sum(1 for s in sites if "weitere_aktion_davor" in s.marken),
        "stellen_gesammelte_fehler": sum(1 for s in sites if "gesammelte_fehler" in s.marken),
        "log_aufrufe": {
            "gesamt": len(res.calls),
            "klasse_T": klass["T"],
            "klasse_D": klass["D"],
            "ohne_soll_stelle": klass["ohne_soll_stelle"],
            "mehrdeutig": klass["mehrdeutig"],
            "gesammelte_fehler": sum(1 for c in res.calls if any(h.startswith("gesammelte_fehler:") for h in c.hinweis)),
        },
        "gleichwertige_stelle_andere_datei": {
            "stellen_mit_angabe": len(eq),
            "stellen_mit_log": sum(1 for s in eq if s.gleichwertig_log),
            "stellen_nicht_geprueft": sum(1 for s in eq if "nicht_geprueft" in s.gleichwertig_andere_datei),
        },
        "hinweise": res.hints,
    }


def write_outputs(res: Result, out_dir: Path, meta: dict, ids: set | None = None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    ids = ids if ids is not None else catalog_ids()
    an, cfs = analyse_fields(res, ids)
    by_id = {s.site["site_id"]: s.site for s in res.sites}
    with open(out_dir / "sites.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "site_id", "event_id", "subtype", "method", "line", "anchor", "conditionality",
                "zeichen", "mangel", "wirksam", "marken", "bedingung", "stufe_katalog",
                "zeile_stelle", "log_aufrufe", "mehrdeutige_aufrufe", "gleichwertig_andere_datei", "hinweis",
                "felder_verlangt", "vollstaendigkeit",
            ]
        )
        for s in res.sites:
            w.writerow(
                [
                    s.site["site_id"], s.site["event_id"], s.site.get("subtype", ""), s.site["method"],
                    s.site["line"], s.site["anchor"], s.site.get("conditionality", ""),
                    s.zeichen, ";".join(s.maengel), s.wirksam, ";".join(s.marken), s.bedingung,
                    meta["stufen_katalog"][s.site["event_id"]],
                    s.zeile_stelle or "",
                    ";".join(f"{h.call.line}:{h.call.level}" for h in s.hits),
                    ";".join(f"{c.line}:{c.level}" for c in s.ambiguous),
                    s.gleichwertig_andere_datei,
                    "; ".join(dict.fromkeys(s.hinweis)),
                    ";".join(required_fields(s.site, an.L)),
                    "" if site_completeness(s, cfs) is None else round(site_completeness(s, cfs), 4),
                ]
            )
    with open(out_dir / "calls.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "zeile", "methode", "stufe", "klasse", "soll_stellen", "art", "hinter_logger_abfrage", "hinweis",
                "vorlage", "log_zeilen", *FIELDS, "f12_bezeichner", "f12_katalogname", "schluessel_wert", "funde",
            ]
        )
        for c in res.calls:
            call = c.call
            w.writerow(
                [
                    call.line,
                    call.method.qualified if call.method else "(außerhalb einer Methode)",
                    "/".join(call.levels),
                    c.klasse,
                    ";".join(c.sites),
                    call.kind if call.helper is None else f"hilfsmethode:{call.helper.name}",
                    "ja" if call.guard else "nein",
                    ";".join(c.hinweis),
                    " || ".join(call.templates),
                    ";".join(str(x) for x in cfs[call.key].log_lines),
                    *[call_field(cfs[call.key], f) for f in FIELDS],
                    ";".join(dict.fromkeys(cfs[call.key].identifiers)),
                    JA if catalog_name(cfs[call.key], by_id, ids) else NEIN,
                    cfs[call.key].key_value,
                    ";".join(dict.fromkeys(f.nr for f in cfs[call.key].findings)),
                ]
            )
    with open(out_dir / "funde.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["zeile", "log_zeile", "nr", "stufe", "einstufung", "weg", "v17b", "argument", "klasse", "soll_stellen"])
        for c in res.calls:
            cf = cfs[c.call.key]
            for x in cf.findings:
                w.writerow(
                    [c.call.line, x.zeile, x.nr, x.stufe, x.einstufung, x.weg, x.v17b, x.argument, c.klasse, ";".join(c.sites)]
                )
            if cf.exception_logged:
                w.writerow(
                    [c.call.line, cf.log_lines[0], "Ausnahmeobjekt", "hinweis", "", "", "", "", c.klasse, ";".join(c.sites)]
                )
    meta = {k: v for k, v in meta.items() if k != "stufen_katalog"}
    summary = summarize(res, meta)
    summary.update(summarize_fields(res, an, cfs, ids))
    summary["hinweise"] = summary.pop("hinweise")
    with open(out_dir / "summary.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return summary


def evaluate_file(app: str, rel: str, out_src: str | None, out_dir: Path, label: dict) -> dict:
    targets = load_yaml(ROOT / "targets.yaml")
    target = targets[app]
    ann = load_annotation(app)
    if ann["meta"]["sha"] != target["sha"]:
        sys.exit(f"annotations/{app}.yaml: sha passt nicht zu targets.yaml")
    sites = [s for s in ann["sites"] if s["file"] == rel]
    levels = {k: catalog_level(v) for k, v in catalog_levels().items()}
    threshold = threshold_of(target)
    orig = read_original(target, rel)
    if out_src is None:
        out_src = orig
    try:
        res = evaluate_source(orig, out_src, sites, levels, threshold)
    except AnnotationError as e:
        sys.exit(f"Annotationsfehler: {e}")
    cache: dict = {}
    for s in res.sites:
        s.gleichwertig_andere_datei, s.gleichwertig_log = check_equivalents(s.site, target, levels, threshold, cache)
    meta = {
        **label,
        "app": app,
        "datei": rel,
        "commit": target["sha"],
        "annotation_status": ann["meta"]["status"],
        "schwelle": threshold,
        "sha256_original": hashlib.sha256(orig.encode("utf-8")).hexdigest(),
        "stufen_katalog": levels,
    }
    summary = write_outputs(res, out_dir, meta)
    s = summary["stellen"]
    la = summary["log_aufrufe"]
    print(
        f"{out_dir.relative_to(ROOT) if out_dir.is_relative_to(ROOT) else out_dir}: "
        f"T {s['T']}, T* {s['T*']}, - {s['-']}, nicht_zugeordnet {s['nicht_zugeordnet']}, "
        f"mehrdeutig {s['mehrdeutig']}; Log-Aufrufe {la['gesamt']} "
        f"(T {la['klasse_T']}, D {la['klasse_D']}, ohne {la['ohne_soll_stelle']}, mehrdeutig {la['mehrdeutig']})"
    )
    return summary


def app_for_commit(commit: str) -> str:
    targets = load_yaml(ROOT / "targets.yaml")
    apps = [a for a, t in targets.items() if commit in (t.get("sha"), t.get("measured_head"))]
    if len(apps) != 1:
        sys.exit("Anwendung nicht aus result.json bestimmbar; bitte --app angeben.")
    return apps[0]


def cmd_lauf(args) -> None:
    run_dir = Path(args.lauf)
    check_lock(run_dir, args.app, Path(args.wurzel))
    result = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    app = args.app or app_for_commit(result["target_commit"])
    rel = result["target_file"]
    out_path = run_dir / "output.java"
    if not out_path.exists():
        sys.exit(f"{out_path} fehlt (liegt nur lokal vor, siehe runs/README.md).")
    out_src = out_path.read_text(encoding="utf-8", errors="replace")
    targets = load_yaml(ROOT / "targets.yaml")
    orig = read_original(targets[app], rel)
    before = result.get("file_sha256_before")
    if before and hashlib.sha256(orig.encode("utf-8")).hexdigest() != before:
        sys.exit("Original im Messbaum entspricht nicht file_sha256_before des Laufs.")
    out_dir = Path(args.out) / run_dir.resolve().name
    evaluate_file(app, rel, out_src, out_dir, {"lauf": run_dir.resolve().name, "art": "lauf"})


def cmd_basis(args) -> None:
    out_dir = Path(args.out) / "basis" / args.app / Path(args.datei).stem
    evaluate_file(args.app, args.datei, None, out_dir, {"lauf": "basis", "art": "basismessung"})


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Bewerter Fassung 1: Abdeckung, Felder, verbotene Daten, Zeileninjektion, Struktur")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("lauf", help="einen Lauf bewerten (Ordner mit result.json und output.java)")
    p1.add_argument("lauf")
    p1.add_argument("--app")
    p1.add_argument("--out", default=str(ROOT / "eval"))
    p1.add_argument("--wurzel", default=str(ROOT), help="Wurzel für die Prüfung der Sperre (nur für Tests)")
    p1.set_defaults(func=cmd_lauf)
    p2 = sub.add_parser("basis", help="Basismessung auf der unveränderten Datei des Messbaums")
    p2.add_argument("--app", required=True)
    p2.add_argument("--datei", required=True, help="Pfad relativ zur Wurzel des Messbaums")
    p2.add_argument("--out", default=str(ROOT / "eval"))
    p2.set_defaults(func=cmd_basis)
    args = ap.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
