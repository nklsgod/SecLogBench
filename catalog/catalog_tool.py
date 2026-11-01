#!/usr/bin/env python3
"""
SecLogBench - Werkzeug für den Ereigniskatalog.

  python catalog_tool.py --check      Schema pruefen, TODOs zaehlen
  python catalog_tool.py --stats      Kennzahlen (fuer die Arbeit)
  python catalog_tool.py --md         Markdown-Tabelle (schnelle Sichtpruefung)
  python catalog_tool.py --latex      LaTeX-longtable fuer das Konzeptionskapitel
  python catalog_tool.py --freeze     status auf frozen setzen + Datum

Nur Standardbibliothek + PyYAML.
"""
from __future__ import annotations
import argparse, datetime, sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent
DEFAULT = HERE / "events.yaml"

ANCHORS = {"call_site", "branch_outcome", "exception_handler",
           "state_change", "handler_entry", "none"}
POSITIONS = {"before", "after", "both"}
COND = {"unconditional", "conditional"}
# Stufen und Kategorien woertlich aus dem OWASP Logging Vocabulary Cheat Sheet
LEVELS = {"DEBUG", "INFO", "WARN", "ERROR", "CRITICAL"}
CATEGORIES = {"authn", "authz", "crypt", "excess", "upload", "input",
              "malicious", "mcp", "privilege", "data", "sequence",
              "session", "sys", "user"}
STDS = {"OWASP-LOGVOCAB", "OWASP-LOGCS", "OWASP-ASVS", "NIST-800-92"}

REQUIRED = ["id", "name_de", "category", "description", "sources", "trigger",
            "position", "conditionality", "log_level", "required_fields",
            "operationalized", "priority"]


def load(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def check(doc: dict) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    events = doc.get("events") or []
    seen = set()

    for i, ev in enumerate(events):
        tag = ev.get("id", f"<Eintrag {i}>")

        for key in REQUIRED:
            if key not in ev or ev[key] in (None, ""):
                errors.append(f"{tag}: Pflichtfeld '{key}' fehlt")

        if ev.get("id") in seen:
            errors.append(f"{tag}: doppelte id")
        seen.add(ev.get("id"))

        if ev.get("category") not in CATEGORIES:
            errors.append(f"{tag}: category '{ev.get('category')}' unbekannt")
        if ev.get("position") not in POSITIONS:
            errors.append(f"{tag}: position '{ev.get('position')}' unbekannt")
        if ev.get("conditionality") not in COND:
            errors.append(f"{tag}: conditionality unbekannt")
        if ev.get("log_level") not in LEVELS:
            errors.append(f"{tag}: log_level '{ev.get('log_level')}' unbekannt")

        srcs = ev.get("sources") or []
        if not srcs:
            errors.append(f"{tag}: keine Quelle — jede Zeile braucht eine Herleitung")
        for s in srcs:
            if s.get("std") not in STDS:
                errors.append(f"{tag}: Quelle '{s.get('std')}' nicht im Register")

        trig = ev.get("trigger") or {}
        anchor = trig.get("anchor")
        if anchor not in ANCHORS:
            errors.append(f"{tag}: anchor '{anchor}' unbekannt")

        # Kernregel: operationalisiert heisst, es gibt einen Anker im Originalcode
        if ev.get("operationalized"):
            if anchor in (None, "none"):
                errors.append(f"{tag}: operationalized ohne Anker — "
                              f"entweder Anker eintragen oder auf false setzen")
            if not trig.get("symbols"):
                warnings.append(f"{tag}: Anker ohne konkrete symbols — "
                                f"der Detektor findet die Stelle so nicht")
        else:
            if not ev.get("not_operationalized_reason"):
                errors.append(f"{tag}: nicht operationalisiert, aber ohne Begruendung "
                              f"— die Begruendung ist Material fuer die Validitaet")

        if ev.get("priority") not in (1, 2):
            errors.append(f"{tag}: priority muss 1 oder 2 sein")

        blob = yaml.safe_dump(ev, allow_unicode=True)
        if "TODO" in blob:
            warnings.append(f"{tag}: enthaelt noch TODO")

    core = [e for e in events if e.get("priority") == 1]
    if len(core) > 25:
        warnings.append(f"Kernkatalog hat {len(core)} Ereignisse — Ziel war max. 25")

    return errors, warnings


def stats(doc: dict) -> str:
    events = doc.get("events") or []
    op = [e for e in events if e.get("operationalized")]
    out = ["Ereignisse gesamt:            %d" % len(events),
           "davon Kernkatalog (prio 1):   %d" % len([e for e in events if e.get("priority") == 1]),
           "davon operationalisiert:      %d" % len(op),
           "davon bewusst ausgelassen:    %d" % (len(events) - len(op)), ""]

    by_cat: dict[str, int] = {}
    by_anchor: dict[str, int] = {}
    by_std: dict[str, int] = {}
    for e in events:
        by_cat[e.get("category")] = by_cat.get(e.get("category"), 0) + 1
        a = (e.get("trigger") or {}).get("anchor")
        by_anchor[a] = by_anchor.get(a, 0) + 1
        for s in e.get("sources") or []:
            by_std[s.get("std")] = by_std.get(s.get("std"), 0) + 1

    for title, d in (("Kategorien", by_cat), ("Anker", by_anchor), ("Quellen", by_std)):
        out.append(title + ":")
        for k, v in sorted(d.items(), key=lambda kv: -kv[1]):
            out.append("  %-22s %d" % (k, v))
        out.append("")
    return "\n".join(out)


def tex_escape(s) -> str:
    if s is None:
        return "--"
    s = str(s).strip().replace("\n", " ")
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"),
                 ("$", r"\$"), ("#", r"\#"), ("_", r"\_"),
                 ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"),
                 ("^", r"\textasciicircum{}")]:
        s = s.replace(a, b)
    return s


def to_latex(doc: dict, only_core: bool = True) -> str:
    events = [e for e in doc["events"] if e.get("operationalized")]
    if only_core:
        events = [e for e in events if e.get("priority") == 1]

    rows = []
    for e in events:
        refs = ", ".join(tex_escape(s.get("ref")) for s in (e.get("sources") or []))
        rows.append(" & ".join([
            r"\texttt{%s}" % tex_escape(e["id"]),
            tex_escape(e["name_de"]),
            tex_escape((e.get("trigger") or {}).get("anchor")),
            tex_escape(e["position"]),
            tex_escape(e["conditionality"]),
            tex_escape(", ".join(e.get("required_fields") or [])),
            refs,
        ]) + r" \\")

    return "\n".join([
        "% automatisch erzeugt aus catalog/events.yaml — nicht von Hand aendern",
        "% python catalog_tool.py --latex > ../thesis/tab/ereigniskatalog.tex",
        r"\begin{longtable}{@{}p{2.6cm}p{2.6cm}p{1.9cm}p{1.1cm}p{1.5cm}p{3.0cm}p{2.4cm}@{}}",
        r"\caption{Ereigniskatalog v1 (operationalisierter Kernbestand)}"
        r"\label{tab:ereigniskatalog}\\",
        r"\toprule",
        r"ID & Ereignis & Anker & Pos. & Bedingtheit & Pflichtfelder & Herleitung \\",
        r"\midrule",
        r"\endfirsthead",
        r"\toprule",
        r"ID & Ereignis & Anker & Pos. & Bedingtheit & Pflichtfelder & Herleitung \\",
        r"\midrule",
        r"\endhead",
        r"\bottomrule",
        r"\endfoot",
        *rows,
        r"\end{longtable}",
    ])


def to_md(doc: dict) -> str:
    lines = ["| ID | Ereignis | Anker | Pos. | Bed. | Pflichtfelder | Op. | Prio |",
             "|---|---|---|---|---|---|---|---|"]
    for e in doc["events"]:
        lines.append("| `%s` | %s | %s | %s | %s | %s | %s | %s |" % (
            e.get("id"), e.get("name_de"),
            (e.get("trigger") or {}).get("anchor"),
            e.get("position"), e.get("conditionality"),
            ", ".join(e.get("required_fields") or []),
            "ja" if e.get("operationalized") else "nein",
            e.get("priority")))
    return "\n".join(lines)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--file", type=Path, default=DEFAULT)
    p.add_argument("--check", action="store_true")
    p.add_argument("--stats", action="store_true")
    p.add_argument("--md", action="store_true")
    p.add_argument("--latex", action="store_true")
    p.add_argument("--all", action="store_true", help="bei --latex auch prio 2")
    p.add_argument("--freeze", action="store_true")
    args = p.parse_args()

    doc = load(args.file)
    errors, warnings = check(doc)

    if args.latex:
        print(to_latex(doc, only_core=not args.all)); return 0
    if args.md:
        print(to_md(doc)); return 0
    if args.stats:
        print(stats(doc))

    if args.freeze:
        if errors:
            print("Einfrieren abgelehnt — erst Fehler beheben.", file=sys.stderr)
        else:
            doc["meta"]["status"] = "frozen"
            doc["meta"]["frozen_at"] = datetime.date.today().isoformat()
            with args.file.open("w", encoding="utf-8") as fh:
                yaml.safe_dump(doc, fh, allow_unicode=True, sort_keys=False)
            print("eingefroren am", doc["meta"]["frozen_at"])
            print("jetzt:  git commit -am 'Ereigniskatalog v1' && git tag catalog-v1")
        return 1 if errors else 0

    events = doc.get("events") or []
    done = len([e for e in events if e.get("operationalized")])
    core = len([e for e in events if e.get("priority") == 1])
    print("Fortschritt: %d/%d Ereignisse operationalisiert, %d im Kernkatalog (Ziel <=25)\n"
          % (done, len(events), core))
    for w in warnings[:12]:
        print("HINWEIS ", w)
    if len(warnings) > 12:
        print("HINWEIS  ... und %d weitere" % (len(warnings) - 12))
    for e in errors:
        print("FEHLER  ", e)
    if not errors and not warnings:
        print("Katalog in Ordnung.")
    print("\n%d Fehler, %d Hinweise" % (len(errors), len(warnings)))
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())