#!/usr/bin/env python3
"""
SecLogBench - Prüfwerkzeug für die Soll-Annotationen (Format: schema.md).

  python annotation_tool.py --check              alle annotations/*.yaml
  python annotation_tool.py --check teedy.yaml   einzelne Datei(en)
"""
from __future__ import annotations
import argparse, importlib.util, sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent
ROOT = HERE.parent
CATALOG = ROOT / "catalog" / "events.yaml"
TARGETS = ROOT / "targets.yaml"


def _catalog_tool():
    spec = importlib.util.spec_from_file_location(
        "catalog_tool", ROOT / "catalog" / "catalog_tool.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ct = _catalog_tool()

ANCHORS = {"call_site", "branch_outcome", "exception_handler",
           "state_change", "handler_entry"}
POSITIONS = ct.POSITIONS
COND = ct.COND
STATUS = {"draft", "frozen"}
META_REQUIRED = ["app", "sha", "catalog_version", "status"]
SITE_REQUIRED = ["site_id", "event_id", "file", "method", "line", "anchor",
                 "symbols", "position", "conditionality", "request_available"]


def check(doc: dict, catalog: dict, targets: dict
          ) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    doc = doc or {}
    meta = doc.get("meta") or {}
    events = {e.get("id"): e for e in catalog.get("events") or []}

    for key in META_REQUIRED:
        if meta.get(key) in (None, ""):
            errors.append(f"meta: Pflichtfeld '{key}' fehlt")
    app = meta.get("app")
    if app and app not in targets:
        errors.append(f"meta.app '{app}' nicht in targets.yaml")
    elif app:
        want = str(targets[app].get("sha", ""))
        if str(meta.get("sha", "")) != want:
            errors.append(f"meta.sha {meta.get('sha')} != targets.yaml {app}.sha {want}")
    if meta.get("status") not in STATUS:
        errors.append(f"meta.status '{meta.get('status')}' unbekannt")
    cv = (catalog.get("meta") or {}).get("version")
    if meta.get("catalog_version") is not None and str(meta.get("catalog_version")) != str(cv):
        warnings.append(f"meta.catalog_version {meta.get('catalog_version')} "
                        f"!= Katalog {cv}")

    sites = doc.get("sites")
    if sites is None:
        sites = []
    if not isinstance(sites, list):
        errors.append("sites muss eine Liste sein")
        sites = []
    if not sites:
        warnings.append("noch keine sites annotiert")

    seen = set()
    for i, s in enumerate(sites):
        if not isinstance(s, dict):
            errors.append(f"<site {i}>: kein Eintrag (Mapping) — Einrückung prüfen")
            continue
        tag = s.get("site_id") or f"<site {i}>"
        for key in SITE_REQUIRED:
            if key not in s or s[key] in (None, ""):
                errors.append(f"{tag}: Pflichtfeld '{key}' fehlt")
        sid = s.get("site_id")
        if sid in seen:
            errors.append(f"{tag}: site_id doppelt")
        seen.add(sid)

        ev = events.get(s.get("event_id"))
        if s.get("event_id") and ev is None:
            errors.append(f"{tag}: event_id '{s.get('event_id')}' nicht im Katalog")
        if "anchor" in s and s["anchor"] not in ANCHORS:
            errors.append(f"{tag}: anchor '{s['anchor']}' unbekannt")
        if "position" in s and s["position"] not in POSITIONS:
            errors.append(f"{tag}: position '{s['position']}' unbekannt")
        if "conditionality" in s and s["conditionality"] not in COND:
            errors.append(f"{tag}: conditionality '{s['conditionality']}' unbekannt")
        line = s.get("line")
        if line is not None and (not isinstance(line, int) or isinstance(line, bool)
                                 or line < 1):
            errors.append(f"{tag}: line muss eine ganze Zahl >= 1 sein")
        # D20 (4): Quelladresse (F10) zählt nur, wo die Anfrage erreichbar ist
        if "request_available" in s and s["request_available"] is not None \
                and not isinstance(s["request_available"], bool):
            errors.append(f"{tag}: request_available muss true oder false sein")
        if "symbols" in s and not isinstance(s["symbols"], list):
            errors.append(f"{tag}: symbols muss eine Liste sein")
        if "derived_from" in s and ev is not None:
            if list(s["derived_from"] or []) != list(ev.get("derived_from") or []):
                errors.append(f"{tag}: derived_from {s['derived_from']} weicht vom "
                              f"Katalog ab ({ev.get('derived_from')})")
    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("files", nargs="*", type=Path)
    p.add_argument("--catalog", type=Path, default=CATALOG)
    p.add_argument("--targets", type=Path, default=TARGETS)
    args = p.parse_args(argv)
    if not args.check:
        p.print_help()
        return 0

    catalog = ct.load(args.catalog)
    targets = yaml.safe_load(args.targets.read_text(encoding="utf-8")) or {}
    files = [f if f.is_absolute() or f.exists() else HERE / f for f in args.files] \
        or sorted(HERE.glob("*.yaml"))

    total_err = 0
    for f in files:
        doc = yaml.safe_load(f.read_text(encoding="utf-8"))
        errors, warnings = check(doc, catalog, targets)
        print(f"== {f.name}: {len(errors)} Fehler, {len(warnings)} Hinweise")
        for w in warnings:
            print("HINWEIS ", w)
        for e in errors:
            print("FEHLER  ", e)
        total_err += len(errors)
    return 1 if total_err else 0


if __name__ == "__main__":
    raise SystemExit(main())
