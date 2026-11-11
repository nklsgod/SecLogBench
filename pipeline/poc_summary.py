#!/usr/bin/env python3
"""Übersicht über PoC-Läufe und loggende Hilfsmethoden (nur Zählungen).

Liest je Lauf runs/poc/<lauf-id>/result.json und output.java.

Hilfsmethode: in output.java deklarierte Methode ohne JAX-RS-Annotation
(@GET/@POST/@PUT/@DELETE/@HEAD/@OPTIONS/@PATCH). Sie „loggt“, wenn ihr Rumpf
einen Aufruf log/logger.(trace|debug|info|warn|error)( enthält.
Aufrufstellen: Vorkommen von <name>( in output.java außerhalb der eigenen
Deklaration, ohne Kommentare und Zeichenketten.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from runner import LOG_CALL_RE  # noqa: E402

HTTP_ANN = re.compile(r"@(GET|POST|PUT|DELETE|HEAD|OPTIONS|PATCH)\b")
DECL_RE = re.compile(
    r"(?:(?:public|protected|private|static|final|synchronized|abstract)\s+)+"
    r"(?:<[^>]+>\s+)?[\w.<>\[\], ?]+?\s+(\w+)\s*\([^;{)]*\)\s*(?:throws\s+[\w.,\s]+)?\{"
)
KEYWORDS = {"if", "for", "while", "switch", "catch", "return", "new", "synchronized"}


def blank_comments_and_strings(src: str) -> str:
    """Kommentare und String-/Zeichenliterale durch Leerzeichen ersetzen (Positionen bleiben)."""
    out = list(src)
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            for k in range(i, j):
                if out[k] != "\n":
                    out[k] = " "
            i = j
        elif c in "\"'":
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            for k in range(i + 1, min(j, n)):
                out[k] = " "
            i = j + 1
        else:
            i += 1
    return "".join(out)


def methods(clean: str):
    """(name, start, body_start, body_end) je Methodendeklaration."""
    for m in DECL_RE.finditer(clean):
        name = m.group(1)
        if name in KEYWORDS:
            continue
        depth, j = 0, m.end() - 1
        while j < len(clean):
            if clean[j] == "{":
                depth += 1
            elif clean[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        yield name, m.start(), m.end(), j


def helper_methods(src: str):
    clean = blank_comments_and_strings(src)
    found = []
    for name, start, bstart, bend in methods(clean):
        prev = max(clean.rfind("}", 0, start), clean.rfind(";", 0, start))
        # Annotationen stehen im Originaltext zwischen vorigem Ende und Deklaration
        header = clean[prev + 1:start]
        if HTTP_ANN.search(header):
            continue
        body = clean[bstart:bend]
        log_lines = sum(1 for line in body.splitlines() if LOG_CALL_RE.search(line))
        if not log_lines:
            continue
        call_re = re.compile(r"(?<![\w.])" + re.escape(name) + r"\s*\(|(?<=\.)" + re.escape(name) + r"\s*\(")
        calls = [m.start() for m in call_re.finditer(clean)
                 if not (start <= m.start() < bstart)]
        found.append({"name": name, "line": src.count("\n", 0, start) + 1,
                      "log_lines_in_body": log_lines, "call_sites": len(calls)})
    return found


def main(argv: list[str]) -> int:
    run_dirs = [Path(a) for a in argv] or sorted((REPO_ROOT / "runs" / "poc").glob("*-live"))
    print("| Lauf | Tokens ein | Tokens aus (davon Denken) | API s | Bau+Test s | gesamt s | compile_ok | tests_ok | + Zeilen | − Zeilen | Log-Zeilen |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    helpers = {}
    for d in run_dirs:
        r = json.loads((d / "result.json").read_text(encoding="utf-8"))
        think = None
        resp = d / "response.json"
        if resp.exists():
            u = json.loads(resp.read_text(encoding="utf-8")).get("usage") or {}
            think = (u.get("output_tokens_details") or {}).get("thinking_tokens")
        print(f"| {r['run_id']} | {r['input_tokens']} | {r['output_tokens']} ({think}) | {r['api_seconds']} | "
              f"{r['build_seconds']} | {r['total_seconds']} | {r['compile_ok']} | {r['tests_ok']} | "
              f"{r['diff_lines_added']} | {r['diff_lines_removed']} | {r['added_log_call_lines']} |")
        out = d / "output.java"
        helpers[r["run_id"]] = helper_methods(out.read_text(encoding="utf-8")) if out.exists() else None
    for run_id, hs in helpers.items():
        print(f"\n{run_id}: loggende Hilfsmethoden")
        if hs is None:
            print("  (keine output.java)")
            continue
        if not hs:
            print("  keine")
            continue
        print("| Methode | Zeile | Log-Zeilen im Rumpf | Aufrufstellen |")
        print("|---|---|---|---|")
        for h in hs:
            print(f"| `{h['name']}` | {h['line']} | {h['log_lines_in_body']} | {h['call_sites']} |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
