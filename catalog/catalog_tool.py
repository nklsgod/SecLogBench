#!/usr/bin/env python3
"""
SecLogBench - Werkzeug für den Ereigniskatalog.

  python catalog_tool.py --check              Schema prüfen; offene TODO nur bei aufgenommenen Ereignissen
  python catalog_tool.py --check --xlsx MAPPE Zusaetzlich gegen das Blatt
                                              "Katalog Ableitung" abgleichen
  python catalog_tool.py --stats              Kennzahlen (fuer die Arbeit)
  python catalog_tool.py --md                 Markdown-Tabelle (Sichtpruefung)
  python catalog_tool.py --latex              LaTeX-longtable fuer das Konzeptionskapitel
  python catalog_tool.py --freeze [--xlsx M]  status auf frozen setzen, Datum und
                                              SHA-256 in FROZEN.txt festhalten
  python catalog_tool.py --prompt-export      Textblock für den Prompt nach
                                              prompts/catalog_block.md; Abschnitte
                                              mit --prompt-sections wählbar
                                              (events, fields, forbidden, rules)

Grundsatz (D14): Die Ableitung in der Projektmappe entscheidet, OB ein
Ereignis aufgenommen wird; events.yaml liefert IDs und Felder. Codeanker
stehen nicht im Katalog, sondern je Anwendung in annotations/.

Standardbibliothek + PyYAML; openpyxl nur fuer --xlsx.
"""
from __future__ import annotations
import argparse, datetime, hashlib, re, sys
from pathlib import Path

import yaml

HERE = Path(__file__).parent
DEFAULT = HERE / "events.yaml"
FROZEN = HERE / "FROZEN.txt"

POSITIONS = {"before", "after", "both"}
COND = {"unconditional", "conditional"}
# Stufen und Kategorien woertlich aus dem OWASP Logging Vocabulary Cheat Sheet
LEVELS = {"DEBUG", "INFO", "WARN", "ERROR", "CRITICAL"}
CATEGORIES = {"authn", "authz", "crypt", "excess", "upload", "input",
              "malicious", "mcp", "privilege", "data", "sequence",
              "session", "sys", "user"}
STDS = {"OWASP-LOGVOCAB", "OWASP-LOGCS", "OWASP-ASVS", "NIST-800-92"}

REQUIRED = ["id", "name_de", "category", "description", "sources",
            "log_level", "required_fields", "operationalized", "priority"]
# Nur fuer operationalized: true. Nicht aufgenommene Ereignisse werden nicht
# beschrieben (trigger.description "–") und nicht auf TODO geprueft.
REQUIRED_OPERATIONALIZED = ["position", "conditionality", "trigger.description"]

# D20: Feldmodell (Blatt "Katalog Felder") und Behandlungsstufen
# (Blatt "Katalog Verbotene Daten")
FIELD_GROUPS = ["call", "config", "conditional", "reported_separately"]
FIELD_GROUPS_REQUIRED = {"call", "config"}
FIELD_RE = re.compile(r"^F\d{2}$")
# supplement: Zusatzangabe ohne eigene Zählung (V17b, D18); die drei
# zählenden Stufen nach D20 sind forbidden, notice, not_assessed
TREATMENTS = {"forbidden", "notice", "not_assessed", "supplement"}

DERIVED_RE = re.compile(r"^[LO]\d{2}$")
XLSX_SHEET = "Katalog Ableitung"
DECISION_INCLUDE = "aufnehmen"
# D13 (7): Punkt mit Anker, aber ohne Ereignis im Logging Vocabulary
DECISION_NO_EVENT = "aufnehmen (ohne ereignis)"

# Export für den Prompt
PROMPT_OUT = HERE.parent / "prompts" / "catalog_block.md"
PROMPT_SECTIONS = ["events", "fields", "forbidden", "rules"]
# Der Block enthält, woran ein Lauf gemessen wird, aber keine Angaben zur
# Auswertung. Feste Zuordnungen für den Export:
# Bedingungen, die im Katalog als Kürzel stehen, in Klartext
PROMPT_CONDITIONS = {
    "request_available": "sofern die Anfrage an dieser Stelle verfügbar ist",
    "bei Ereignissen mit betroffenem Objekt (Parameter des Vocabulary, "
    "z. B. resource, onuserid, field)":
        "bei Ereignissen mit betroffenem Objekt (Parameter des Ereignistyps, "
        "z. B. resource, onuserid, field)",
}
# Anmerkungen, die der Block zusätzlich nennt (je Feld)
PROMPT_NOTES = {
    "event_type": "die Kennung aus der Tabelle der Ereignistypen",
}
# Regeln aus meta, deren Wortlaut (nach Entfernen der Verweise) Feldnamen
# des Katalogs nennt, in Klartext
PROMPT_RULES = {
    "Mindestens so hoch wie log_level; CRITICAL entspricht ERROR.":
        "Mindestens so hoch wie die Stufe des Ereignistyps; CRITICAL entspricht ERROR.",
}
# Nicht zu protokollierende Daten in Klartext (je v_ref)
PROMPT_FORBIDDEN_TEXT = {
    "V05": "Passwörter",
    "V02": "Sitzungskennungen (als Hash erlaubt)",
    "V03": "Zugriffstoken",
    "V07": "Schlüssel und andere Geheimnisse",
    "V06": "Zugangsdaten zu Datenbanken",
    "V01": "Quellcode der Anwendung",
    "V08": "Zahlungsdaten",
    "V04": "sensible personenbezogene Daten",
    "V13": "Dateipfade",
    "V15": "interne Netzwerknamen und -adressen",
    "V16": "Namen, Telefonnummern und E-Mail-Adressen (Benutzername und "
           "Benutzerkennung sind erlaubt)",
}
# Anmerkungen, die nur die Auswertung betreffen, entfallen
PROMPT_DROPPED_NOTES = {
    "stets erfüllt, zählt nicht in die Vollständigkeit (D20)",
}
# Behandlungsstufen, deren Einträge im Block stehen (ohne das Etikett)
PROMPT_TREATMENTS = {"forbidden", "notice"}
# Einträge, die nicht einzeln erscheinen, sondern als eine Regel
PROMPT_FORBIDDEN_AS_RULE = {"V17a", "V17b"}
PROMPT_FORBIDDEN_RULE = ("Nutzerkontrollierte Werte vor dem Protokollieren "
                         "bereinigen (Zeilenumbrüche und Steuerzeichen).")
# interne Verweise auf Entscheidungen, z. B. "(D21 (8))", "(D13 (8))", "(D20)"
INTERNAL_REF_RE = re.compile(r"\s*\(D\d+(?:\s*\(\d+[a-z]?\))?\)")


def load(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _is_todo(value) -> bool:
    return value in (None, "", [], "TODO")


# --------------------------------------------------------------------------
# Abgleich mit der Projektmappe
# --------------------------------------------------------------------------

def read_derivation(path: Path) -> list[dict]:
    """Liest das Blatt "Katalog Ableitung". Spalten werden ueber die
    Kopfzeile ermittelt (Nr, Entscheidung, Begründung, "→ Ereignis-IDs")."""
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise SystemExit("--xlsx braucht das Paket openpyxl "
                         "(pip install openpyxl, siehe requirements.txt)")
    wb = load_workbook(path, read_only=True, data_only=True)
    if XLSX_SHEET not in wb.sheetnames:
        raise SystemExit(f"Blatt '{XLSX_SHEET}' fehlt in {path}")
    rows = list(wb[XLSX_SHEET].iter_rows(values_only=True))

    def norm(c):
        return str(c).strip() if c is not None else ""

    for hi, r in enumerate(rows):
        cells = [norm(c) for c in r]
        if "Nr" in cells and "Entscheidung" in cells and \
                any("Ereignis-IDs" in c for c in cells):
            col_nr = cells.index("Nr")
            col_dec = cells.index("Entscheidung")
            col_ids = max(i for i, c in enumerate(cells) if "Ereignis-IDs" in c)
            col_reason = next((i for i, c in enumerate(cells)
                               if c.startswith("Begründung")), None)
            break
    else:
        raise SystemExit(f"Kopfzeile (Nr | Entscheidung | → Ereignis-IDs) in "
                         f"'{XLSX_SHEET}' nicht gefunden")

    out = []
    for i, r in enumerate(rows[hi + 1:], start=hi + 2):
        cell = lambda c: norm(r[c]) if c < len(r) else ""
        nr = cell(col_nr)
        if not DERIVED_RE.match(nr):
            continue                      # Zwischenueberschriften, Leerzeilen
        ids = [x for x in re.split(r"[,;\s]+", cell(col_ids)) if x]
        reason = cell(col_reason) if col_reason is not None else ""
        out.append({"nr": nr, "row": i, "decision": cell(col_dec),
                    "reason": reason, "ids": ids})
    return out


def _decision(r: dict) -> str:
    """Entscheidung normalisiert: Kleinschreibung, einfache Leerzeichen."""
    return " ".join(r["decision"].split()).lower()


def check_derivation(doc: dict, rows: list[dict], freeze: bool
                     ) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    soft = errors if freeze else warnings      # beim Einfrieren hart
    events = doc.get("events") or []
    ids = {e.get("id") for e in events}
    by_nr = {r["nr"]: r for r in rows}
    used: dict[str, set[str]] = {}             # Nr -> Ereignis-IDs laut YAML
    for e in events:
        for nr in e.get("derived_from") or []:
            used.setdefault(str(nr), set()).add(e.get("id"))

    # (a) jede derived_from-Nummer existiert und ist "aufnehmen"
    for nr, evs in sorted(used.items()):
        r = by_nr.get(nr)
        names = ", ".join(sorted(evs))
        if r is None:
            errors.append(f"{names}: derived_from {nr} gibt es im Blatt nicht")
        elif not r["decision"]:
            soft.append(f"{names}: derived_from {nr}, aber Entscheidung "
                        f"(Zeile {r['row']}) ist leer")
        elif _decision(r) == DECISION_NO_EVENT:
            errors.append(f"{names}: derived_from {nr}, aber Entscheidung ist "
                          f"'aufnehmen (ohne Ereignis)' — darauf darf kein "
                          f"Ereignis verweisen")
        elif _decision(r) != DECISION_INCLUDE:
            errors.append(f"{names}: derived_from {nr}, aber Entscheidung ist "
                          f"'{r['decision']}'")

    for r in rows:
        nr, dec = r["nr"], _decision(r)
        if not dec:
            soft.append(f"Ableitung {nr} (Zeile {r['row']}): Entscheidung leer")
            continue
        if dec == DECISION_NO_EVENT:
            # D13 (7): Begruendung Pflicht, keine Ereignis-IDs
            if not r.get("reason"):
                errors.append(f"Ableitung {nr} (Zeile {r['row']}): 'aufnehmen "
                              f"(ohne Ereignis)' ohne Begründung")
            if r["ids"]:
                errors.append(f"Ableitung {nr}: 'aufnehmen (ohne Ereignis)', "
                              f"nennt aber Ereignis-IDs {', '.join(r['ids'])}")
            continue
        if dec != DECISION_INCLUDE:
            if r["ids"]:
                errors.append(f"Ableitung {nr}: nicht aufgenommen, nennt aber "
                              f"Ereignis-IDs {', '.join(r['ids'])}")
            continue
        # (b) jede aufgenommene Zeile hat mindestens ein Ereignis
        if nr not in used:
            errors.append(f"Ableitung {nr}: 'aufnehmen', aber kein Ereignis "
                          f"mit derived_from {nr}")
        if not r["ids"]:
            soft.append(f"Ableitung {nr} (Zeile {r['row']}): "
                        f"'→ Ereignis-IDs' leer")
            continue
        # (c) Ereignis-IDs der Zeile == Ereignisse mit derived_from Nr
        for x in r["ids"]:
            if x not in ids:
                errors.append(f"Ableitung {nr}: Ereignis-ID '{x}' fehlt in events.yaml")
        listed, yaml_side = set(r["ids"]) & ids, used.get(nr, set())
        for x in sorted(listed - yaml_side):
            errors.append(f"Ableitung {nr} nennt '{x}', dort fehlt derived_from {nr}")
        for x in sorted(yaml_side - set(r["ids"])):
            errors.append(f"{x}: derived_from {nr}, aber im Blatt nicht unter "
                          f"'→ Ereignis-IDs' genannt")
    return errors, warnings


# --------------------------------------------------------------------------
# Schemapruefung
# --------------------------------------------------------------------------

def check_meta(meta: dict) -> tuple[list[str], list[str], list[str]]:
    """Feldmodell und verbotene Daten (D20). Liefert (Fehler, Hinweise,
    beim Einfrieren harte Hinweise)."""
    errors, warnings, soft = [], [], []

    brf = meta.get("baseline_required_fields")
    if not isinstance(brf, dict):
        brf = {}
    seen_nr, seen_key = set(), set()
    for group in FIELD_GROUPS:
        entries = brf.get(group)
        if entries in (None, "", [], "TODO"):
            if group in FIELD_GROUPS_REQUIRED:
                soft.append(f"meta.baseline_required_fields.{group} ist leer "
                            f"(Blatt 'Katalog Felder')")
            continue
        if not isinstance(entries, list):
            errors.append(f"meta.baseline_required_fields.{group} muss eine Liste sein")
            continue
        for f in entries:
            f = f if isinstance(f, dict) else {}
            tag = f"baseline_required_fields.{group} {f.get('nr', '?')}"
            for key in ("nr", "key", "lcs"):
                if f.get(key) in (None, ""):
                    errors.append(f"{tag}: Pflichtfeld '{key}' fehlt")
            if f.get("nr") and not FIELD_RE.match(str(f["nr"])):
                errors.append(f"{tag}: nr entspricht nicht ^F\\d{{2}}$")
            if group == "conditional" and f.get("condition") in (None, ""):
                errors.append(f"{tag}: bedingtes Feld ohne condition")
            if f.get("nr") in seen_nr:
                errors.append(f"{tag}: nr doppelt")
            if f.get("key") in seen_key:
                errors.append(f"{tag}: key '{f.get('key')}' doppelt")
            seen_nr.add(f.get("nr"))
            seen_key.add(f.get("key"))

    gf = meta.get("globally_forbidden") or []
    refs = {g.get("v_ref") for g in gf if isinstance(g, dict)}
    seen_v = set()
    for g in gf:
        g = g if isinstance(g, dict) else {}
        tag = f"globally_forbidden {g.get('v_ref', '?')} {g.get('name')}"
        if g.get("v_ref") in seen_v:
            errors.append(f"{tag}: v_ref doppelt")
        seen_v.add(g.get("v_ref"))
        t = g.get("treatment")
        if _is_todo(t):
            soft.append(f"{tag}: treatment fehlt oder ist TODO")
        else:
            values = t if isinstance(t, list) else [t]
            bad = [v for v in values if v not in TREATMENTS]
            if bad:
                errors.append(f"{tag}: treatment {bad} unbekannt "
                              f"(erlaubt: {', '.join(sorted(TREATMENTS))})")
        if "same_as" in g:
            if g["same_as"] not in refs or g["same_as"] == g.get("v_ref"):
                errors.append(f"{tag}: same_as '{g['same_as']}' verweist auf "
                              f"keinen anderen Eintrag")
    return errors, warnings, soft


def check(doc: dict, freeze: bool = False, derivation: list[dict] | None = None
          ) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    soft = errors if freeze else warnings      # beim Einfrieren hart
    meta = doc.get("meta") or {}
    events = doc.get("events") or []
    seen = set()

    e2, w2, s2 = check_meta(meta)
    errors += e2
    warnings += w2
    soft += s2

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
        if ev.get("operationalized"):
            trig = ev.get("trigger") if isinstance(ev.get("trigger"), dict) else {}
            values = {"position": ev.get("position"),
                      "conditionality": ev.get("conditionality"),
                      "trigger.description": trig.get("description")}
            for key in REQUIRED_OPERATIONALIZED:
                if values[key] in (None, ""):
                    errors.append(f"{tag}: Pflichtfeld '{key}' fehlt")
            if values["position"] not in (None, "") and \
                    values["position"] not in POSITIONS:
                errors.append(f"{tag}: position '{ev.get('position')}' unbekannt")
            if values["conditionality"] not in (None, "") and \
                    values["conditionality"] not in COND:
                errors.append(f"{tag}: conditionality unbekannt")
        if ev.get("log_level") not in LEVELS:
            errors.append(f"{tag}: log_level '{ev.get('log_level')}' unbekannt")

        srcs = ev.get("sources") or []
        if not srcs:
            errors.append(f"{tag}: keine Quelle — jede Zeile braucht eine Herleitung")
        for s in srcs:
            if s.get("std") not in STDS:
                errors.append(f"{tag}: Quelle '{s.get('std')}' nicht im Register")

        derived = ev.get("derived_from")
        if derived is None:
            errors.append(f"{tag}: Feld 'derived_from' fehlt (Liste, ggf. leer)")
            derived = []
        elif not isinstance(derived, list):
            errors.append(f"{tag}: derived_from muss eine Liste sein")
            derived = []
        bad = [str(d) for d in derived if not DERIVED_RE.match(str(d))]
        if bad:
            errors.append(f"{tag}: derived_from {bad} entspricht nicht ^[LO]\\d{{2}}$")

        trig = ev.get("trigger") or {}
        if "anchor" in trig or "symbols" in trig:
            errors.append(f"{tag}: trigger.anchor/symbols gehören nach annotations/")

        # Kernregel: operationalisiert = nach Ableitungsregel D13 aufgenommen
        if ev.get("operationalized"):
            if not derived:
                errors.append(f"{tag}: operationalized ohne derived_from")
            if not any(s.get("std") == "OWASP-ASVS" for s in srcs):
                errors.append(f"{tag}: operationalized ohne Quelle OWASP-ASVS")
        else:
            if not ev.get("not_operationalized_reason"):
                errors.append(f"{tag}: nicht operationalisiert, aber ohne Begruendung "
                              f"— die Begruendung ist Material fuer die Validitaet")

        if ev.get("priority") not in (1, 2):
            errors.append(f"{tag}: priority muss 1 oder 2 sein")
        # priority: 1 = aufgenommen nach D13, 2 = übrige
        elif (ev.get("priority") == 1) != bool(ev.get("operationalized")):
            soft.append(f"{tag}: priority {ev.get('priority')} bei operationalized: "
                        f"{'true' if ev.get('operationalized') else 'false'} "
                        f"— priority: 1 = aufgenommen nach D13, 2 = übrige")

        blob = yaml.safe_dump(ev, allow_unicode=True)
        if ev.get("operationalized") and "TODO" in blob:
            soft.append(f"{tag}: enthaelt noch TODO")   # beim Einfrieren Fehler

    if derivation is not None:
        e2, w2 = check_derivation(doc, derivation, freeze)
        errors += e2
        warnings += w2

    return errors, warnings


# --------------------------------------------------------------------------
# Ausgaben
# --------------------------------------------------------------------------

def stats(doc: dict) -> str:
    events = doc.get("events") or []
    op = [e for e in events if e.get("operationalized")]
    out = ["Ereignisse gesamt:            %d" % len(events),
           "davon Kernkatalog (prio 1):   %d" % len([e for e in events if e.get("priority") == 1]),
           "davon operationalisiert:      %d" % len(op),
           "davon bewusst ausgelassen:    %d" % (len(events) - len(op)),
           "mit derived_from:             %d" % len([e for e in events if e.get("derived_from")]),
           ""]

    by_cat: dict[str, int] = {}
    by_derived: dict[str, int] = {}
    by_std: dict[str, int] = {}
    for e in events:
        by_cat[e.get("category")] = by_cat.get(e.get("category"), 0) + 1
        for d in e.get("derived_from") or []:
            by_derived[d] = by_derived.get(d, 0) + 1
        for s in e.get("sources") or []:
            by_std[s.get("std")] = by_std.get(s.get("std"), 0) + 1

    for title, d in (("Kategorien", by_cat), ("Herleitung (derived_from)", by_derived),
                     ("Quellen", by_std)):
        out.append(title + ":")
        if not d:
            out.append("  (noch keine)")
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


def _derived(e: dict) -> str:
    return ", ".join(str(d) for d in e.get("derived_from") or []) or None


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
            tex_escape(_derived(e)),
            tex_escape(e["position"]),
            tex_escape(e["conditionality"]),
            tex_escape(", ".join(e.get("required_fields") or [])),
            refs,
        ]) + r" \\")

    head = r"ID & Ereignis & Herleitung (derived\_from) & Pos. & Bedingtheit & Pflichtfelder & Quellen \\"
    return "\n".join([
        "% automatisch erzeugt aus catalog/events.yaml — nicht von Hand aendern",
        "% python catalog_tool.py --latex > ../thesis/tab/ereigniskatalog.tex",
        r"\begin{longtable}{@{}p{2.6cm}p{2.6cm}p{1.9cm}p{1.1cm}p{1.5cm}p{3.0cm}p{2.4cm}@{}}",
        r"\caption{Ereigniskatalog v1 (operationalisierter Kernbestand)}"
        r"\label{tab:ereigniskatalog}\\",
        r"\toprule", head, r"\midrule", r"\endfirsthead",
        r"\toprule", head, r"\midrule", r"\endhead",
        r"\bottomrule", r"\endfoot",
        *rows,
        r"\end{longtable}",
    ])


def to_md(doc: dict) -> str:
    lines = ["| ID | Ereignis | Herleitung (derived_from) | Pos. | Bed. | Pflichtfelder | Op. | Prio |",
             "|---|---|---|---|---|---|---|---|"]
    for e in doc["events"]:
        lines.append("| `%s` | %s | %s | %s | %s | %s | %s | %s |" % (
            e.get("id"), e.get("name_de"),
            _derived(e) or "–",
            e.get("position"), e.get("conditionality"),
            ", ".join(e.get("required_fields") or []),
            "ja" if e.get("operationalized") else "nein",
            e.get("priority")))
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Export für den Prompt
# --------------------------------------------------------------------------

def strip_refs(text) -> str:
    """Entfernt interne Verweise wie "(D21 (8))"; sonst bleibt der Wortlaut."""
    return INTERNAL_REF_RE.sub("", str(text))


def _cell(text) -> str:
    return strip_refs(text).replace("\n", " ").replace("|", "\\|").strip()


def _rule(text) -> str:
    text = strip_refs(text)
    return PROMPT_RULES.get(text, text)


def to_prompt_block(doc: dict, digest: str, sections: list[str] | None = None) -> str:
    """Textblock für den Prompt. Erste Zeile: Katalogfassung und SHA-256 von
    events.yaml als Kommentar (der Runner entfernt sie beim Einsetzen).
    Abschnitte: events (aufgenommene Ereignistypen mit Kennung,
    Auslöser, Stufe, Parametern), fields (Felder je Log-Aufruf), forbidden
    (verbotene Daten), rules (Position und Stufe)."""
    sections = PROMPT_SECTIONS if sections is None else sections
    unknown = [s for s in sections if s not in PROMPT_SECTIONS]
    if unknown:
        raise SystemExit("unbekannte Abschnitte: %s (erlaubt: %s)"
                         % (", ".join(unknown), ", ".join(PROMPT_SECTIONS)))
    meta = doc.get("meta") or {}
    out = ["<!-- Ereigniskatalog Fassung %s, SHA-256 von events.yaml: %s -->"
           % (meta.get("version"), digest)]

    if "events" in sections:
        out += ["", "## Ereignistypen", "",
                "| Kennung | Auslöser | Stufe | Parameter |", "|---|---|---|---|"]
        for e in doc.get("events") or []:
            if not e.get("operationalized"):
                continue
            out.append("| %s | %s | %s | %s |" % (
                e["id"], _cell((e.get("trigger") or {}).get("description")),
                e["log_level"], ", ".join(e.get("required_fields") or []) or "–"))

    if "fields" in sections:
        out += ["", "## Pflichtfelder je Log-Aufruf", "",
                "| Feld | Bedeutung | Bedingung | Anmerkung |", "|---|---|---|---|"]
        brf = meta.get("baseline_required_fields") or {}
        for f in (brf.get("call") or []) + (brf.get("conditional") or []):
            cond = f.get("condition")
            note = f.get("note")
            if note in PROMPT_DROPPED_NOTES:
                note = None
            note = PROMPT_NOTES.get(f["key"], note)
            out.append("| %s | %s | %s | %s |" % (
                f["key"], _cell(f["lcs"]),
                _cell(PROMPT_CONDITIONS.get(cond, cond) or "–"), _cell(note or "–")))

    if "forbidden" in sections:
        out += ["", "## Nicht zu protokollierende Daten", ""]
        for g in meta.get("globally_forbidden") or []:
            if "same_as" in g or g.get("v_ref") in PROMPT_FORBIDDEN_AS_RULE:
                continue                      # Dublette bzw. als Regel unten
            t = g.get("treatment")
            if not set(t if isinstance(t, list) else [t]) <= PROMPT_TREATMENTS:
                continue
            if g.get("v_ref") not in PROMPT_FORBIDDEN_TEXT:
                raise SystemExit("kein Klartext für %s (%s)" % (g.get("v_ref"), g.get("name")))
            out.append("- " + PROMPT_FORBIDDEN_TEXT[g["v_ref"]])
        out += ["", PROMPT_FORBIDDEN_RULE]

    if "rules" in sections:
        out += ["", "## Regeln", "",
                "- Position: %s" % _rule(meta.get("position_rule")),
                "- Stufe: %s" % _rule(meta.get("level_rule"))]

    return "\n".join(out) + "\n"


def frozen_digest(frozen_file: Path) -> str | None:
    """SHA-256 laut FROZEN.txt, falls vorhanden."""
    if not frozen_file.is_file():
        return None
    m = re.search(r"(?m)^sha256:\s*([0-9a-f]{64})\s*$",
                  frozen_file.read_text(encoding="utf-8"))
    return m.group(1) if m else None


# --------------------------------------------------------------------------
# Einfrieren
# --------------------------------------------------------------------------

def freeze_file(path: Path, today: str) -> str:
    """Setzt meta.status/frozen_at textuell (Kommentare bleiben erhalten),
    schreibt die Datei und liefert deren SHA-256."""
    text = path.read_text(encoding="utf-8")
    new, n1 = re.subn(r"(?m)^(  status:\s*)\S+", r"\g<1>frozen", text, count=1)
    new, n2 = re.subn(r"(?m)^(  frozen_at:\s*)\S+", r'\g<1>"%s"' % today, new, count=1)
    if n1 != 1 or n2 != 1:
        raise SystemExit("meta.status/frozen_at nicht gefunden — Datei unveraendert")
    path.write_text(new, encoding="utf-8", newline="\n")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--file", type=Path, default=DEFAULT)
    p.add_argument("--check", action="store_true")
    p.add_argument("--stats", action="store_true")
    p.add_argument("--md", action="store_true")
    p.add_argument("--latex", action="store_true")
    p.add_argument("--all", action="store_true", help="bei --latex auch prio 2")
    p.add_argument("--freeze", action="store_true")
    p.add_argument("--xlsx", type=Path, metavar="PFAD",
                   help="Projektmappe; Abgleich mit Blatt 'Katalog Ableitung'")
    p.add_argument("--frozen-file", type=Path, default=FROZEN, help=argparse.SUPPRESS)
    p.add_argument("--prompt-export", action="store_true",
                   help="Textblock für den Prompt schreiben (events.yaml bleibt unverändert)")
    p.add_argument("--prompt-sections", default=",".join(PROMPT_SECTIONS), metavar="LISTE",
                   help="Abschnitte des Exports, durch Komma getrennt: "
                        + ", ".join(PROMPT_SECTIONS) + " (Standard: alle)")
    p.add_argument("--prompt-out", type=Path, default=PROMPT_OUT, metavar="PFAD")
    args = p.parse_args(argv)

    doc = load(args.file)

    if args.prompt_export:
        digest = hashlib.sha256(args.file.read_bytes()).hexdigest()
        expected = frozen_digest(args.frozen_file)
        if expected is not None and digest != expected:
            print("FEHLER   SHA-256 von %s (%s) weicht von %s ab (%s)"
                  % (args.file.name, digest, args.frozen_file.name, expected),
                  file=sys.stderr)
            return 1
        sections = [s.strip() for s in args.prompt_sections.split(",") if s.strip()]
        block = to_prompt_block(doc, digest, sections)
        args.prompt_out.write_text(block, encoding="utf-8", newline="\n")
        print("geschrieben:", args.prompt_out)
        print("Abschnitte: ", ", ".join(sections) or "keine")
        return 0

    derivation = read_derivation(args.xlsx) if args.xlsx else None
    errors, warnings = check(doc, freeze=args.freeze, derivation=derivation)

    if args.latex:
        print(to_latex(doc, only_core=not args.all)); return 0
    if args.md:
        print(to_md(doc)); return 0
    if args.stats:
        print(stats(doc))

    if args.freeze:
        if errors:
            for e in errors:
                print("FEHLER  ", e, file=sys.stderr)
            print("Einfrieren abgelehnt — erst %d Fehler beheben." % len(errors),
                  file=sys.stderr)
            return 1
        if derivation is None:
            print("HINWEIS  ohne --xlsx eingefroren: Abgleich mit der Ableitung "
                  "nicht geprueft")
        today = datetime.date.today().isoformat()
        digest = freeze_file(args.file, today)
        version = (doc.get("meta") or {}).get("version")
        args.frozen_file.write_text(
            "datum:   %s\nversion: %s\ndatei:   %s\nsha256:  %s\n"
            % (today, version, args.file.name, digest), encoding="utf-8")
        print("eingefroren am", today)
        print("SHA-256 %s  %s" % (digest, args.file.name))
        print("festgehalten in", args.frozen_file)
        print("jetzt:  git commit -am 'Katalog: Ereigniskatalog v1 eingefroren' "
              "&& git tag catalog-v1")
        return 0

    events = doc.get("events") or []
    done = len([e for e in events if e.get("operationalized")])
    print("%d/%d Ereignisse aufgenommen (D13)\n" % (done, len(events)))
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
