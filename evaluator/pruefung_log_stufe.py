#!/usr/bin/env python3
"""Einzelnachweis zur Log-Stufe bei Hilfsmethoden mit mehreren Stufen.

Liest die Ergebnisse je Lauf (sites.csv, Bewerter Fassung 3) und die Ausgaben der
Läufe (runs/study/<lauf>/output.java) und bestimmt für jeden Treffer, mit welcher
Stufe seine Log-Aufrufe laut Quellcode loggen. Schreibt
eval/study_v3/tabellen/log_stufe/log_stufe_faelle.csv. Ändert nichts am Bewerter
und nichts an den Ergebnissen je Lauf.

    python evaluator/pruefung_log_stufe.py

Über den Bewerter hinaus aufgelöst werden nur hier:
- Konstanten der Datei (static final String NAME = "..."),
- lokale Variablen, die einen Parameter durch die Methode sanitize leiten. Sie
  ersetzt Steuerzeichen und kürzt höchstens; feste Stufentexte bleiben gleich.

Einordnung eines Treffers mit stufe_zu_niedrig und stufe_nicht_aufloesbar:
- moegliche_fehlbewertung_technisch: Alle Aufrufe erreichen die Katalogstufe.
- regelkonformer_mangel: Ein Aufruf setzt auch nach der Auflösung Meldungen mit
  mehreren Stufen ab, die niedrigste liegt unter der Katalogstufe. Die Einordnung
  dieser Fälle hat der Autor festgelegt (REGELKONFORM).
- sonst ist die Stufe auch laut Quellcode zu niedrig; diese Treffer werden nur
  ausgegeben und stehen nicht in der CSV.
"""

from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import evaluate  # noqa: E402
from auswertung_d45 import STUDY, TABLES, read_csv, result_dir, write_csv  # noqa: E402
from javamodel import LEVEL_ORDER, JavaFile, line, named, text, walk  # noqa: E402
from rules import catalog_level  # noqa: E402

OUT = TABLES / "log_stufe" / "log_stufe_faelle.csv"
TECHNICAL, BY_RULE, LOW = "moegliche_fehlbewertung_technisch", "regelkonformer_mangel", "zu_niedrig"
PASS_THROUGH = {"sanitize"}
CONST_RE = re.compile(r'static\s+final\s+String\s+(\w+)\s*=\s*"([^"]*)"\s*;')

COLS = ["nr", "lauf", "anwendung", "modell", "prompt", "wiederholung", "quelldatei", "soll_stelle", "ereignistyp",
        "methode", "zeile_aufruf", "zeile_log_anweisung", "stufe_gefordert_katalog", "stufe_gefordert_java",
        "stufe_bewerter", "stufe_quellcode", "aufrufe_bewerter", "aufrufe_quellcode", "einordnung", "begruendung"]


def _validation(warn: int, error: int) -> str:
    return (f"logLengthValidation meldet bei unzulässigem Passwort input_validation_fail mit WARN (Z. {warn}) und "
            f"authn_password_change_fail mit ERROR (Z. {error}). Das geforderte Ereignis hat die geforderte Stufe; "
            "nach D31 (1) und D32 (6) zählt die niedrigste Stufe der Stelle.")


# Vom Autor am 13.12.2026 eingeordnete Fälle mit Begründung: (Lauf, Soll-Stelle) -> Text
REGELKONFORM = {
    ("roller-UserEdit-qwen3.8-27b-p2-r2", "roller-025"):
        "logUserLifecycleIfSuccess (Z. 219) meldet bei neuem Passwort zusätzlich authn_password_change mit INFO "
        "(Z. 548-550); die Rechteänderung selbst steht mit WARN in Z. 218. Nach D32 (3) gehören die Aufrufe zur "
        "letzten Aktion davor, nach D31 (1) und D32 (6) zählt die niedrigste Stufe. Die Stelle hat zusätzlich den "
        "Mangel bedingung_fehlt.",
    **{(f"teedy-UserResource-gpt-6.1-sol-p2-{rep}", site): _validation(*lines)
       for rep, lines in (("r1", (1342, 1346)), ("r2", (1353, 1347)), ("r3", (1386, 1390)))
       for site in ("teedy-014", "teedy-020", "teedy-060")},
}


class ResolvedFile(JavaFile):
    """Wie JavaFile, löst aber zusätzlich Konstanten und bereinigte Stufentexte auf."""

    def __init__(self, src: str):
        super().__init__(src)
        self.constants = dict(CONST_RE.findall(src))

    def value(self, node, env: dict) -> str | None:
        """Fester Text eines Arguments: Literal, Parameter mit bekanntem Wert oder Konstante."""
        if node.type == "string_literal":
            return self._lit_text(node)
        if node.type == "identifier":
            name = text(node)
            return env[name] if name in env else self.constants.get(name)
        return None

    def _env(self, helper, inv, outer: dict) -> dict:
        args = inv.child_by_field_name("arguments")
        env = {p: self.value(a, outer) for p, a in zip(helper.params, named(args) if args is not None else [])}
        for n in walk(helper.body):
            val = n.child_by_field_name("value") if n.type == "variable_declarator" else None
            if val is None or val.type != "method_invocation" or text(val.child_by_field_name("name")) not in PASS_THROUGH:
                continue
            first = named(val.child_by_field_name("arguments"))[:1]
            if first and first[0].type == "identifier" and env.get(text(first[0])) is not None:
                env.setdefault(text(n.child_by_field_name("name")), env[text(first[0])])
        return env

    def _truth(self, e, env: dict):
        if e is not None and e.type == "method_invocation":
            name, obj = text(e.child_by_field_name("name")), e.child_by_field_name("object")
            args = named(e.child_by_field_name("arguments"))
            if name in ("equals", "equalsIgnoreCase") and obj is not None and len(args) == 1:
                a, b = self.value(obj, env), self.value(args[0], env)
                if a is None or b is None:
                    return None
                return a == b if name == "equals" else a.lower() == b.lower()
        return super()._truth(e, env)

    def statements(self, m, env: dict, seen: frozenset = frozenset()) -> set[tuple[int, str]]:
        """(Zeile, Stufe) der Log-Anweisungen, die m mit diesen festen Texten erreichen kann."""
        out = {(line(inv), self.log_level(inv)) for inv in self.direct_logs.get(m.id, [])
               if not self.emergency(m, inv) and self._path_possible(inv, m, env)}
        for inv, tgt in self.local_calls.get(m.id, []):
            if tgt.id not in seen and not self.emergency(m, inv) and self._path_possible(inv, m, env):
                out |= self.statements(tgt, self._env(tgt, inv, env), seen | {m.id})
        return out


def lowest(levels) -> str:
    return min(levels, key=LEVEL_ORDER.get)


def source_calls(jf: ResolvedFile) -> dict[int, list[dict]]:
    """Je Zeile die Log-Aufrufe der Datei mit den erreichbaren Log-Anweisungen."""
    out = defaultdict(list)
    for invs in jf.direct_logs.values():
        for inv in invs:
            out[line(inv)].append({"helper": None, "inv": inv, "statements": {(line(inv), jf.log_level(inv))}})
    for calls in jf.local_calls.values():
        for inv, tgt in calls:
            stm = jf.statements(tgt, jf._env(tgt, inv, {}))
            if stm:
                out[line(inv)].append({"helper": tgt.name, "inv": inv, "statements": stm})
    return out


def check_site(site: dict, calls: dict, where: str) -> list[dict]:
    """Die Log-Aufrufe einer Soll-Stelle mit der Stufe des Bewerters und den Stufen im Quellcode."""
    out = []
    for item in site["log_aufrufe"].split(";"):
        ln, level = item.split(":")
        found = calls.get(int(ln), [])
        if len(found) != 1:
            raise SystemExit(f"{where} Z. {ln}: {len(found)} Log-Aufrufe statt einem")
        c = found[0]
        out.append(dict(c, line=int(ln), rated=level,
                        levels=sorted({lv for _, lv in c["statements"]}, key=LEVEL_ORDER.get)))
    return out


def technical_reason(jf: ResolvedFile, changed: list[dict]) -> str:
    """Begründung aus dem Stufenargument des ersten betroffenen Aufrufs."""
    c = changed[0]
    at = f"{c['helper']} (Z. {', '.join(str(x['line']) for x in changed)})"
    for a in named(c["inv"].child_by_field_name("arguments")):
        v = jf.value(a, {})
        if v is None or v.upper() not in ("INFO", "WARN", "ERROR", "CRITICAL"):
            continue
        what = (f"erhält {text(a)}; der Text läuft vor dem Vergleich durch eine Zwischenvariable"
                if a.type == "string_literal" else f'erhält die Konstante {text(a)} = "{v}"')
        break
    else:
        name = "SECURITY_SEVERITY_WARN"
        what = f'gibt die Konstante {name} = "{jf.constants[name]}" an logSecurityEvent weiter'
    return (f"{at} {what}, der Bewerter löst das nicht auf und nimmt die niedrigste Stufe der Hilfsmethode "
            "(info) an (D42 (8)).")


def main() -> None:
    catalog = {e["id"]: e["log_level"] for e in evaluate.load_yaml(evaluate.ROOT / "catalog" / "events.yaml")["events"]}
    cases, low, stat = [], [], Counter()
    for p in read_csv(STUDY / "plan.csv"):
        rid = p["run_id"]
        rd, src_path = result_dir(rid), STUDY / rid / "output.java"
        if rd is None or not src_path.exists():
            continue
        jf = ResolvedFile(src_path.read_text(encoding="utf-8", errors="replace"))
        calls = source_calls(jf)
        for s in read_csv(rd / "sites.csv"):
            if s["zeichen"] not in ("T", "T*"):
                continue
            where, want = f"{rid} {s['site_id']}", s["stufe_katalog"]
            if catalog_level(catalog[s["event_id"]]) != want:
                raise SystemExit(f"{where}: Katalogstufe weicht ab")
            cs = check_site(s, calls, where)
            rated_low = "stufe_zu_niedrig" in s["mangel"].split(";")
            src_low = LEVEL_ORDER[lowest(lv for c in cs for lv in c["levels"])] < LEVEL_ORDER[want]
            stat["treffer"] += 1
            stat["zu_niedrig_bewerter"] += rated_low
            stat["zu_niedrig_quellcode"] += src_low
            selected = rated_low and "stufe_nicht_aufloesbar" in s["marken"].split(";")
            if rated_low != src_low and not (selected and rated_low):
                raise SystemExit(f"{where}: Ergebnis ändert sich außerhalb der Auswahl")
            if not selected:
                continue
            stat["ausgewaehlt"] += 1
            kind = TECHNICAL if not src_low else BY_RULE if any(len(c["levels"]) > 1 for c in cs) else LOW
            if (kind == BY_RULE) != ((rid, s["site_id"]) in REGELKONFORM):
                raise SystemExit(f"{where}: Einordnung {kind} passt nicht zu REGELKONFORM")
            stat[kind] += 1
            source = ";".join(f"{c['line']}:{'+'.join(c['levels'])}" for c in cs)
            if kind == LOW:
                low.append(f"{where}: gefordert {want}, laut Quellcode {source}")
                continue
            changed = [c for c in cs if c["levels"] != [c["rated"]]]
            levels = sorted({lv for c in changed for lv in c["levels"]}, key=LEVEL_ORDER.get)
            cases.append([
                rid, p["app"], p["model"], p["prompt"], p["repetition"], p["file"], s["site_id"], s["event_id"],
                s["method"], ";".join(str(c["line"]) for c in changed),
                ";".join(map(str, sorted({ln for c in changed for ln, _ in c["statements"]}))),
                catalog[s["event_id"]], want.upper(), lowest(c["rated"] for c in cs).upper(),
                "+".join(lv.upper() for lv in levels), s["log_aufrufe"], source, kind,
                technical_reason(jf, changed) if kind == TECHNICAL else REGELKONFORM[(rid, s["site_id"])]])
    cases.sort(key=lambda r: (r[-2] != TECHNICAL, r[0], r[6]))
    write_csv(OUT, COLS, [[n, *r] for n, r in enumerate(cases, 1)])
    for k, v in stat.items():
        print(f"{k}: {v}")
    print("Auch laut Quellcode zu niedrig, nicht in der CSV:", *low, sep="\n  ")


if __name__ == "__main__":
    main()
