#!/usr/bin/env python3
"""Zusätzliche Tabellen zur Rechnung mit Bewerter Fassung 3 (ohne Änderung am Bewerter):

    python evaluator/pruefung_fassung3.py

- eval/study_v3/tabellen/verbotene_daten_pruefung.csv: jeder Fund der Nummern
  V03, V05 und V07 aus Fassung 1 (eval/study/, für die zwölf Läufe der ersten
  Goldstichprobe eval/study_gold_versiegelt/) und Fassung 3 (eval/study_v3/)
  in den offenen Läufen, mit Lauf, Zeile des Aufrufs, Zeile der Log-Anweisung,
  Text des Aufrufs (bei Aufrufen, die mit Fassung 3 keine Log-Aufrufe mehr sind,
  die Anweisung aus der Ausgabe ab dieser Zeile), gemeldetem Wert, Nummer, „in v1“, „in v3“ und leeren
  Spalten „von Hand“ (bestätigt oder Fehltreffer) und „Notiz“. Ein Fund ist
  derselbe, wenn Lauf, Zeile des Aufrufs, Zeile der Log-Anweisung, Nummer und
  gemeldeter Wert gleich sind.
- eval/study_v3/tabellen/f18_zweitzaehlung.csv: je Anwendung × Modell × Prompt
  die Log-Aufrufe mit verlangtem F18, davon erfüllt nach der Regel des Bewerters
  (Spalte F18 in calls.csv) und zusätzlich, wenn der Schlüssel object mit einem
  Laufzeitwert direkt dahinter als erfüllt gilt (fester Text, wie ihn der
  Bewerter für F12 liest). Die Zweitzählung ist keine Regel des Bewerters
  (zweiter Nachtrag zu D42 (l)); sie zeigt nur, wie viel der Schlüssel object
  ausmachen würde. Gezählt über alle Läufe wie die übrigen Tabellen.

Die vier Läufe der zweiten Goldstichprobe erscheinen in keiner Liste mit Werten.
"""

from __future__ import annotations

import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import auswertung_studie as au  # noqa: E402
from fields import VAL, Analysis  # noqa: E402
from javamodel import JavaFile, text  # noqa: E402

NUMBERS = ("V03", "V05", "V07")
V1 = au.ROOT / "eval" / "study"
V1_GOLD = au.ROOT / "eval" / "study_gold_versiegelt"  # erste Goldstichprobe, Fassung 1 (offengelegt)


def v1_dir(rid: str) -> Path:
    return V1 / rid if (V1 / rid).is_dir() else V1_GOLD / rid


def call_texts(src: str) -> dict[int, str]:
    jf = JavaFile(src)
    return {c.line: " ".join(text(c.node).split()) for c in jf.all_calls()}


def statement_at(lines: list[str], zeile: int) -> str:
    """Anweisung ab der Zeile (bis zum ersten ;, höchstens acht Zeilen), für Aufrufe,
    die mit Fassung 3 keine Log-Aufrufe mehr sind."""
    out = []
    for ln in lines[zeile - 1:zeile + 7]:
        out.append(ln.strip())
        if ";" in ln:
            break
    return " ".join(out)


def finds(d: Path) -> dict[tuple, dict]:
    p = d / "funde.csv"
    out = {}
    for r in au.read_csv(p) if p.exists() else []:
        if r["nr"] in NUMBERS:
            out.setdefault((r["zeile"], r["log_zeile"], r["nr"], r["argument"]), r)
    return out


def forbidden_list(plan: list[dict], sealed: set[str]) -> int:
    rows = []
    for p in plan:
        rid = p["run_id"]
        src = au.STUDY / rid / "output.java"
        if rid in sealed or not src.exists():
            continue
        a, b = finds(v1_dir(rid)), finds(au.OUT / rid)
        if not a and not b:
            continue
        code = src.read_text(encoding="utf-8", errors="replace")
        texts = call_texts(code)
        lines = code.splitlines()
        for k in sorted(set(a) | set(b), key=lambda k: (int(k[0] or 0), int(k[1] or 0), k[2], k[3])):
            zeile, log_zeile, nr, arg = k
            rows.append([rid, zeile, log_zeile, texts.get(int(zeile)) or statement_at(lines, int(zeile)), arg, nr,
                         "ja" if k in a else "nein", "ja" if k in b else "nein", "", ""])
    au.write_csv(au.TABLES / "verbotene_daten_pruefung.csv",
                 ["lauf", "zeile", "log_zeile", "text_des_aufrufs", "gemeldeter_wert", "nummer", "in_v1", "in_v3",
                  "von_hand", "notiz"], rows)
    return len(rows)


def f18_table(plan: list[dict], sealed: set[str]) -> None:
    obj = re.compile(r"(?<![A-Za-z0-9_])object\s*[=:]\s*[\"'\[(<{]?" + re.escape(VAL), re.IGNORECASE)
    cells = defaultdict(lambda: [0, 0, 0])
    for p in plan:
        rid = p["run_id"]
        src = au.STUDY / rid / "output.java"
        path = au.out_dir(rid, sealed) / "calls.csv"
        if not src.exists() or not path.exists():
            continue
        f18 = {r["zeile"]: r["F18"] for r in au.read_csv(path)}
        jf = JavaFile(src.read_text(encoding="utf-8", errors="replace"))
        an = Analysis(jf)
        c = cells[(p["app"], p["model"], p["prompt"])]
        for call in jf.all_calls():
            v = f18.get(str(call.line))
            if v not in ("ja", "nein"):
                continue
            c[0] += 1
            c[1] += v == "ja"
            c[2] += v == "ja" or any(obj.search(x.text) for x in an.views(call))
    rows = []
    for (a, mo, pr) in sorted(cells):
        n, k, k2 = cells[(a, mo, pr)]
        rows.append([a, mo, pr, n, k, round(k / n, 4) if n else "", k2, round(k2 / n, 4) if n else ""])
    n, k, k2 = (sum(c[i] for c in cells.values()) for i in range(3))
    rows.append(["alle", "", "", n, k, round(k / n, 4) if n else "", k2, round(k2 / n, 4) if n else ""])
    au.write_csv(au.TABLES / "f18_zweitzaehlung.csv",
                 ["anwendung", "modell", "prompt", "f18_verlangt", "erfuellt_nach_regel", "anteil_nach_regel",
                  "erfuellt_mit_schluessel_object", "anteil_mit_schluessel_object"], rows)


def main() -> int:
    au.configure(3)
    plan = au.read_csv(au.STUDY / "plan.csv")
    sealed = au.sample_ids()
    if len(sealed) != au.SAMPLE_SIZE:
        sys.exit(f"Stichprobe nicht lesbar: {len(sealed)} Läufe")
    n = forbidden_list(plan, sealed)
    print(f"verbotene Daten zur Prüfung: {n} Funde")
    f18_table(plan, sealed)
    print("F18-Zweitzählung geschrieben")
    return 0


if __name__ == "__main__":
    sys.exit(main())
