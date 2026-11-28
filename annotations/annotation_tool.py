#!/usr/bin/env python3
"""
SecLogBench - Prüfwerkzeug für die Soll-Annotationen (Format: schema.md).

  python annotation_tool.py --check              alle annotations/*.yaml
  python annotation_tool.py --check teedy.yaml   einzelne Datei(en)
  python annotation_tool.py --freeze             alle Dateien einfrieren: status
                                                 auf frozen, Datum, Prüfsummen
                                                 in FROZEN.txt (D40 (23))
"""
from __future__ import annotations
import argparse, datetime, hashlib, importlib.util, json, re, sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent
ROOT = HERE.parent
CATALOG = ROOT / "catalog" / "events.yaml"
TARGETS = ROOT / "targets.yaml"
WORDLISTS = ROOT / "evaluator" / "wortlisten.yaml"
FROZEN = HERE / "FROZEN.txt"
VERSION = "1"
# D40 (23), (43): eingefroren ist der Inhalt, also alles, was ein berichtetes
# Ergebnis verändern kann. Technische Felder (symbols, equivalent_location,
# request_available, user_available, object_required, position, note) dürfen
# mit Protokoll nachgeführt werden.
CONTENT_FIELDS = ["file", "method", "line", "event_id", "subtype", "anchor",
                  "conditionality"]


def _catalog_tool():
    spec = importlib.util.spec_from_file_location(
        "catalog_tool", ROOT / "catalog" / "catalog_tool.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ct = _catalog_tool()

ANCHORS = {"call_site", "branch_outcome", "exception_handler",
           "state_change", "handler_entry", "method_exit"}
POSITIONS = ct.POSITIONS
COND = ct.COND
STATUS = {"draft", "frozen"}
META_REQUIRED = ["app", "sha", "catalog_version", "status"]
# D19 (6): Unterart verweigerter Zugriffe, nur bei authz_fail
SUBTYPE_EVENT = "authz_fail"
SUBTYPES = {"anon", "perm"}
SITE_REQUIRED = ["site_id", "event_id", "file", "method", "line", "anchor",
                 "symbols", "position", "conditionality", "request_available",
                 "user_available"]


def object_events(path: Path = WORDLISTS) -> set[str]:
    """Ereignistypen, die ein Objekt (F18) verlangen (D40 (32))."""
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return set((doc.get("ereignistypen") or {}).get("mit_objekt") or [])


def check(doc: dict, catalog: dict, targets: dict,
          with_object: set[str] | None = None) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    if with_object is None:
        with_object = object_events()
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
        elif ev is not None and not ev.get("operationalized"):
            errors.append(f"{tag}: event_id '{s.get('event_id')}' ist im Katalog "
                          f"nicht aufgenommen (operationalized: false)")
        # D19 (6): subtype Pflicht bei authz_fail, sonst nicht erlaubt
        if s.get("event_id") == SUBTYPE_EVENT:
            if s.get("subtype") in (None, ""):
                errors.append(f"{tag}: Pflichtfeld 'subtype' fehlt (authz_fail)")
            elif s["subtype"] not in SUBTYPES:
                errors.append(f"{tag}: subtype '{s['subtype']}' unbekannt "
                              f"(erlaubt: {', '.join(sorted(SUBTYPES))})")
        elif "subtype" in s:
            errors.append(f"{tag}: subtype nur bei {SUBTYPE_EVENT} erlaubt")
        # D19 (7): gleichwertige Stellen einer unteren Schicht
        if "equivalent_location" in s:
            locs = s["equivalent_location"]
            if not isinstance(locs, list):
                errors.append(f"{tag}: equivalent_location muss eine Liste sein")
                locs = []
            for j, loc in enumerate(locs):
                ltag = f"{tag}: equivalent_location[{j}]"
                if not isinstance(loc, dict):
                    errors.append(f"{ltag} ist kein Eintrag (Mapping)")
                    continue
                for key in ("file", "method"):
                    if not isinstance(loc.get(key), str) or not loc.get(key):
                        errors.append(f"{ltag}: Pflichtfeld '{key}' fehlt")
                ln = loc.get("line")
                if ln is not None and (not isinstance(ln, int) or isinstance(ln, bool)
                                       or ln < 1):
                    errors.append(f"{ltag}: line muss eine ganze Zahl >= 1 sein")
                extra = set(loc) - {"file", "method", "line"}
                if extra:
                    errors.append(f"{ltag}: unbekannte Felder {sorted(extra)}")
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
        # D40 (25): Benutzer (F11) zählt nur, wo ein Benutzer bekannt ist
        if "user_available" in s and s["user_available"] is not None \
                and not isinstance(s["user_available"], bool):
            errors.append(f"{tag}: user_available muss true oder false sein")
        elif s.get("subtype") == "anon" and s.get("user_available") is True:
            errors.append(f"{tag}: user_available muss bei subtype anon false sein")
        # D40 (26), (35): Objekt (F18) entfällt, wo Handelnder und Ziel
        # dieselbe Person sind
        if "object_required" in s:
            if s["object_required"] is not False:
                errors.append(f"{tag}: object_required darf nur false sein "
                              f"(sonst weglassen)")
            elif s.get("event_id") not in with_object:
                errors.append(f"{tag}: object_required nur bei Ereignistypen mit "
                              f"Objekt erlaubt ({', '.join(sorted(with_object))})")
        if "symbols" in s and not isinstance(s["symbols"], list):
            errors.append(f"{tag}: symbols muss eine Liste sein")
        elif s.get("anchor") == "method_exit" and not s.get("symbols"):
            # D37: die Speicheranweisungen werden ueber die symbols gesucht
            errors.append(f"{tag}: symbols darf bei anchor method_exit nicht leer sein")
        if "derived_from" in s and ev is not None:
            if list(s["derived_from"] or []) != list(ev.get("derived_from") or []):
                errors.append(f"{tag}: derived_from {s['derived_from']} weicht vom "
                              f"Katalog ab ({ev.get('derived_from')})")
    return errors, warnings


def content_digest(doc: dict) -> str:
    """SHA-256 nur über den Inhalt: Anwendung, Commit, Katalogfassung und je
    Stelle Kennung, Datei, Methode, Zeile, Ereignistyp, Unterart, Anker,
    Bedingtheit. Änderungen
    an technischen Feldern lassen diese Prüfsumme unberührt."""
    meta = doc.get("meta") or {}
    rows = sorted([s.get("site_id")] + [s.get(k) for k in CONTENT_FIELDS]
                  for s in doc.get("sites") or [])
    canon = {"app": meta.get("app"), "sha": meta.get("sha"),
             "catalog_version": str(meta.get("catalog_version")), "sites": rows}
    data = json.dumps(canon, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def read_frozen(frozen_file: Path) -> dict[str, dict]:
    """Einträge aus FROZEN.txt: Dateiname -> {sha256, sha256_inhalt, stellen}."""
    out: dict[str, dict] = {}
    if not frozen_file.is_file():
        return out
    cur = None
    for line in frozen_file.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\w+):\s*(.+?)\s*$", line)
        if not m:
            continue
        if m.group(1) == "datei":
            cur = out.setdefault(m.group(2), {})
        elif cur is not None:
            cur[m.group(1)] = m.group(2)
    return out


def check_frozen(path: Path, doc: dict, frozen_file: Path
                 ) -> tuple[list[str], list[str]]:
    """Eingefrorene Datei gegen FROZEN.txt: Der Inhalt muss gleich sein;
    eine andere Prüfsumme der Datei bei gleichem Inhalt ist ein Hinweis
    (technische Felder nachgeführt)."""
    errors, warnings = [], []
    if ((doc or {}).get("meta") or {}).get("status") != "frozen":
        return errors, warnings
    entry = read_frozen(frozen_file).get(path.name)
    if entry is None:
        errors.append(f"status frozen, aber kein Eintrag in {frozen_file.name}")
        return errors, warnings
    if content_digest(doc) != entry.get("sha256_inhalt"):
        errors.append(f"Inhalt weicht von {frozen_file.name} ab "
                      f"(Datei, Methode, Zeile, Ereignistyp, Unterart, Anker oder "
                      f"Bedingtheit geändert)")
    elif hashlib.sha256(path.read_bytes()).hexdigest() != entry.get("sha256"):
        warnings.append(f"Datei weicht von {frozen_file.name} ab, Inhalt gleich: "
                        f"technische Felder nachgeführt (Protokoll, D40 (23))")
    return errors, warnings


def freeze_file(path: Path, today: str) -> None:
    """Setzt meta.status und meta.frozen_at textuell (Kommentare bleiben)."""
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(r"(?m)^(  status:\s*)\S+[^\n]*", r"\g<1>frozen", text, count=1)
    if n != 1:
        raise SystemExit(f"{path.name}: meta.status nicht gefunden — Datei unverändert")
    if re.search(r"(?m)^  frozen_at:", new):
        new = re.sub(r"(?m)^(  frozen_at:\s*)\S+", r'\g<1>"%s"' % today, new, count=1)
    else:
        new = re.sub(r"(?m)^(  status: frozen)$", r'\g<1>\n  frozen_at: "%s"' % today, new, count=1)
    path.write_text(new, encoding="utf-8", newline="\n")


def freeze(files: list[Path], catalog: dict, targets: dict, frozen_file: Path,
           today: str) -> int:
    docs = {}
    for f in files:
        doc = yaml.safe_load(f.read_text(encoding="utf-8"))
        errors, warnings = check(doc, catalog, targets)
        if errors or warnings:
            for x in warnings + errors:
                print(f"{f.name}: {x}")
            print("Nicht eingefroren: zuerst Fehler und Hinweise beheben.")
            return 1
        if (doc.get("meta") or {}).get("status") == "frozen":
            print(f"{f.name} ist bereits eingefroren.")
            return 1
        docs[f] = doc
    lines = [f"datum:   {today}", f"version: {VERSION}",
             "inhalt:  site_id, " + ", ".join(CONTENT_FIELDS) + " je Stelle; app, sha, catalog_version"]
    for f in files:
        freeze_file(f, today)
        doc = yaml.safe_load(f.read_text(encoding="utf-8"))
        lines += ["", f"datei:   {f.name}", f"stellen: {len(doc['sites'])}",
                  f"sha256:  {hashlib.sha256(f.read_bytes()).hexdigest()}",
                  f"sha256_inhalt: {content_digest(doc)}"]
        print(f"{f.name}: eingefroren, {len(doc['sites'])} Stellen")
    frozen_file.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("festgehalten in", frozen_file)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--freeze", action="store_true")
    p.add_argument("--frozen-file", type=Path, default=FROZEN, help=argparse.SUPPRESS)
    p.add_argument("--today", default=None, help=argparse.SUPPRESS)
    p.add_argument("files", nargs="*", type=Path)
    p.add_argument("--catalog", type=Path, default=CATALOG)
    p.add_argument("--targets", type=Path, default=TARGETS)
    args = p.parse_args(argv)
    if not args.check and not args.freeze:
        p.print_help()
        return 0

    catalog = ct.load(args.catalog)
    targets = yaml.safe_load(args.targets.read_text(encoding="utf-8")) or {}
    files = [f if f.is_absolute() or f.exists() else HERE / f for f in args.files] \
        or sorted(HERE.glob("*.yaml"))

    if args.freeze:
        today = args.today or datetime.date.today().isoformat()
        return freeze(files, catalog, targets, args.frozen_file, today)

    total_err = 0
    for f in files:
        doc = yaml.safe_load(f.read_text(encoding="utf-8"))
        errors, warnings = check(doc, catalog, targets)
        e2, w2 = check_frozen(f, doc, args.frozen_file)
        errors, warnings = errors + e2, warnings + w2
        print(f"== {f.name}: {len(errors)} Fehler, {len(warnings)} Hinweise")
        for w in warnings:
            print("HINWEIS ", w)
        for e in errors:
            print("FEHLER  ", e)
        total_err += len(errors)
    return 1 if total_err else 0


if __name__ == "__main__":
    raise SystemExit(main())
