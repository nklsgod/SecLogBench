#!/usr/bin/env python3
"""Einzelner Lauf: Datei an das Modell, Antwort entnehmen, bauen, testen, ablegen.

Ablauf je Lauf (PoC):
  1. Originaldatei aus dem Arbeitsbaum lesen, Baum muss sauber sein.
  2. Anfrage: Prompttext + Datei.
  3. Antwort roh speichern (Modellkennung, stop_reason, Tokenzahlen).
  4. Datei aus der Antwort entnehmen (genau ein Codeblock).
  5. Datei schreiben, bauen und testen (Befehl aus pipeline/poc_notes.md).
  6. git diff speichern, Baum zurücksetzen, Sauberkeit prüfen.
  7. Ablage unter runs/poc/<lauf-id>/.

Mit --dry-run gibt es keinen Modellaufruf; die Originaldatei gilt als Antwort.

Der Schlüssel kommt ausschließlich aus SECLOGBENCH_ANTHROPIC_KEY in
~/.config/seclogbench/keys.env und wird nirgends gespeichert.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_WORKTREE = Path.home() / "repos" / "Teedy_LogSecBench-runs"
DEFAULT_PROMPT = REPO_ROOT / "prompts" / "poc_p1.md"
DEFAULT_RUNS = REPO_ROOT / "runs" / "poc"
KEY_FILE = Path.home() / ".config" / "seclogbench" / "keys.env"
KEY_VAR = "SECLOGBENCH_ANTHROPIC_KEY"
EXPECTED_SHA = "59597e962d6b2929d3ec81269e3056e9b54f1a2e"

MODEL = "claude-opus-5-5"
MAX_TOKENS = 128000          # Höchstwert laut Modellübersicht (synchrone Messages API)
EFFORT = "medium"            # entspricht dem API-Standard für claude-opus-5-5; explizit gesetzt
BUILD_CMD = ["mvn", "-o", "-B", "-ntp", "-Pdev", "test",
             "-Dtest=TestUserResource", "-DfailIfNoTests=false"]
BUILD_TIMEOUT_S = 120

# Log-Aufrufe in hinzugefügten Zeilen (nur Zählung, keine Bewertung)
LOG_CALL_RE = re.compile(r"\b(?:log|logger|LOG|LOGGER)\s*\.\s*(?:trace|debug|info|warn|error)\s*\(")


# --------------------------------------------------------------------------
# Entnehmen der Datei aus der Antwort
# --------------------------------------------------------------------------

_OPEN_RE = re.compile(r"^\s*```([A-Za-z0-9_+.-]*)\s*$")
_CLOSE_RE = re.compile(r"^\s*```\s*$")


@dataclass
class Extraction:
    ok: bool
    reason: str               # "ok" | "no_block" | "multiple_blocks" | "unclosed_block"
    code: str | None
    blocks_complete: int
    text_outside_block: bool


def extract_code(text: str) -> Extraction:
    """Genau einen vollständigen Codeblock entnehmen.

    Ein Codeblock beginnt mit einer Zeile ```[sprache] und endet mit einer
    Zeile ```. Ein offener Block ohne Abschluss (z. B. abgeschnittene
    Antwort) gilt als Fehlschlag.
    """
    lines = text.split("\n")
    blocks: list[list[str]] = []
    outside: list[str] = []
    current: list[str] | None = None
    for line in lines:
        if current is None:
            if _OPEN_RE.match(line):
                current = []
            else:
                outside.append(line)
        else:
            if _CLOSE_RE.match(line):
                blocks.append(current)
                current = None
            else:
                current.append(line)
    text_outside = any(l.strip() for l in outside)
    if current is not None:
        return Extraction(False, "unclosed_block", None, len(blocks), text_outside)
    if not blocks:
        return Extraction(False, "no_block", None, 0, text_outside)
    if len(blocks) > 1:
        return Extraction(False, "multiple_blocks", None, len(blocks), text_outside)
    return Extraction(True, "ok", "\n".join(blocks[0]) + "\n", 1, text_outside)


# --------------------------------------------------------------------------
# Hilfsfunktionen
# --------------------------------------------------------------------------

def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git(tree: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(tree), *args], check=True,
                          capture_output=True, text=True).stdout


def tree_clean(tree: Path) -> bool:
    return git(tree, "status", "--porcelain") == ""


def load_key() -> str:
    if not KEY_FILE.is_file():
        sys.exit(f"Schlüsseldatei fehlt: {KEY_FILE}")
    for raw in KEY_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        if name.strip() == KEY_VAR:
            value = value.strip().strip('"').strip("'")
            if value:
                return value
    sys.exit(f"{KEY_VAR} nicht in {KEY_FILE} gefunden")


def parse_surefire(log: str) -> dict:
    """Letzte Surefire-Zusammenfassung (ohne ' - in <Klasse>')."""
    pat = re.compile(r"Tests run: (\d+), Failures: (\d+), Errors: (\d+), Skipped: (\d+)\s*$")
    found = None
    for line in log.splitlines():
        if " - in " in line:
            continue
        m = pat.search(line)
        if m:
            found = m
    if not found:
        return {"tests_run": None, "tests_failures": None, "tests_errors": None, "tests_skipped": None}
    run, fail, err, skip = map(int, found.groups())
    return {"tests_run": run, "tests_failures": fail, "tests_errors": err, "tests_skipped": skip}


def run_build(tree: Path) -> tuple[int | None, bool, float, str]:
    """Bauen und testen mit Zeitlimit. Rückgabe: (rc, timeout, sekunden, log)."""
    t0 = time.monotonic()
    proc = subprocess.Popen(BUILD_CMD, cwd=tree, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=BUILD_TIMEOUT_S)
        return proc.returncode, False, time.monotonic() - t0, out
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        out, _ = proc.communicate()
        return None, True, time.monotonic() - t0, out + f"\n[runner] Zeitlimit {BUILD_TIMEOUT_S}s überschritten, abgebrochen\n"


def diff_stats(patch: str) -> dict:
    added = [l[1:] for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++")]
    removed = [l for l in patch.splitlines() if l.startswith("-") and not l.startswith("---")]
    return {
        "diff_lines_added": len(added),
        "diff_lines_removed": len(removed),
        "added_log_call_lines": sum(1 for l in added if LOG_CALL_RE.search(l)),
    }


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# Modellaufruf
# --------------------------------------------------------------------------

def call_model(params: dict) -> tuple[dict, float, str | None]:
    import anthropic  # nur im echten Lauf nötig

    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        sys.exit("ANTHROPIC_API_KEY/ANTHROPIC_AUTH_TOKEN ist gesetzt; abgebrochen, um nur "
                 f"{KEY_VAR} zu verwenden")
    client = anthropic.Anthropic(api_key=load_key(), max_retries=0)
    t0 = time.monotonic()
    with client.messages.stream(**params) as stream:
        message = stream.get_final_message()
        request_id = getattr(stream, "request_id", None) or getattr(message, "_request_id", None)
    return message.to_dict(), time.monotonic() - t0, request_id


# --------------------------------------------------------------------------
# Lauf
# --------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", help="Pfad relativ zum Arbeitsbaum")
    ap.add_argument("--dry-run", action="store_true", help="kein Modellaufruf; Original gilt als Antwort")
    ap.add_argument("--worktree", type=Path, default=DEFAULT_WORKTREE)
    ap.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT)
    ap.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS)
    args = ap.parse_args()

    tree: Path = args.worktree.resolve()
    t_start = time.monotonic()
    started = dt.datetime.now(dt.timezone.utc)

    # 1. Arbeitsbaum prüfen, Originaldatei lesen
    head = git(tree, "rev-parse", "HEAD").strip()
    if head != EXPECTED_SHA:
        sys.exit(f"Arbeitsbaum steht auf {head}, erwartet {EXPECTED_SHA}")
    if not tree_clean(tree):
        sys.exit("Arbeitsbaum ist nicht sauber")
    target = tree / args.file
    original_bytes = target.read_bytes()
    original = original_bytes.decode("utf-8")

    prompt_bytes = args.prompt.read_bytes()
    prompt_text = prompt_bytes.decode("utf-8").rstrip("\n")
    user_text = prompt_text + "\n\n" + original

    mode = "dry" if args.dry_run else "live"
    run_id = started.strftime("%Y%m%dT%H%M%SZ") + f"-{mode}"
    out_dir = args.runs_dir / run_id
    out_dir.mkdir(parents=True, exist_ok=False)

    # 2. Anfrage
    params = {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "output_config": {"effort": EFFORT},
        "messages": [{"role": "user", "content": user_text}],
    }
    request_record = {
        "endpoint": "POST /v1/messages (streaming, Python SDK messages.stream)",
        "params": params,
        "not_sent": {
            "temperature": "für claude-opus-5-5 nicht unterstützt (400), daher weggelassen",
            "thinking": "weggelassen; bei claude-opus-5-5 immer adaptiv",
            "system": "keiner",
        },
        "prompt_path": str(args.prompt.relative_to(REPO_ROOT)) if args.prompt.is_relative_to(REPO_ROOT) else str(args.prompt),
        "prompt_sha256": sha256_bytes(prompt_bytes),
        "user_text_sha256": sha256_bytes(user_text.encode("utf-8")),
        "dry_run": args.dry_run,
    }
    write_json(out_dir / "request.json", request_record)

    # 3. Antwort
    api_seconds = None
    request_id = None
    if args.dry_run:
        response = {"dry_run": True, "content": [{"type": "text", "text": "```java\n" + original + "```\n"}],
                    "model": None, "stop_reason": None, "usage": None}
    else:
        response, api_seconds, request_id = call_model(params)
    write_json(out_dir / "response.json", response)

    text = "".join(b.get("text", "") for b in response.get("content", []) if b.get("type") == "text")
    stop_reason = response.get("stop_reason")
    truncated = stop_reason == "max_tokens"
    usage = response.get("usage") or {}

    # 4. Entnehmen
    ex = extract_code(text)
    extract_ok = ex.ok and not truncated
    extract_reason = "truncated" if (truncated and ex.ok) else ex.reason

    result: dict = {
        "run_id": run_id,
        "timestamp_utc": started.isoformat(timespec="seconds"),
        "mode": mode,
        "runner_commit": subprocess.run(["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
                                        capture_output=True, text=True).stdout.strip(),
        "target_repo": str(tree),
        "target_commit": head,
        "target_file": args.file,
        "file_sha256_before": sha256_bytes(original_bytes),
        "prompt_path": request_record["prompt_path"],
        "prompt_sha256": request_record["prompt_sha256"],
        "model_requested": MODEL,
        "model_returned": response.get("model"),
        "served_provider": None if args.dry_run else "anthropic (Claude API)",
        "request_id": request_id,
        "params": {"max_tokens": MAX_TOKENS, "effort": EFFORT, "temperature": None, "seed": None},
        "stop_reason": stop_reason,
        "truncated": truncated,
        "input_tokens": usage.get("input_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "cache_read_input_tokens": usage.get("cache_read_input_tokens"),
        "cache_creation_input_tokens": usage.get("cache_creation_input_tokens"),
        "api_seconds": round(api_seconds, 2) if api_seconds is not None else None,
        "extract_ok": extract_ok,
        "extract_reason": extract_reason,
        "text_outside_block": ex.text_outside_block,
        "compile_ok": None,
        "tests_ok": None,
        "build_timeout": None,
        "build_seconds": None,
        "file_sha256_after": None,
        "tests_run": None, "tests_failures": None, "tests_errors": None, "tests_skipped": None,
        "diff_lines_added": None, "diff_lines_removed": None, "added_log_call_lines": None,
        "tree_clean_after": None,
    }

    if ex.code is not None:
        (out_dir / "output.java").write_text(ex.code, encoding="utf-8")

    # 5. Bauen und testen
    try:
        if extract_ok:
            target.write_text(ex.code, encoding="utf-8")
            result["file_sha256_after"] = sha256_bytes(target.read_bytes())
            rc, timed_out, secs, log = run_build(tree)
            (out_dir / "build.log").write_text(log, encoding="utf-8")
            compile_failed = ("COMPILATION ERROR" in log) or ("Compilation failure" in log)
            reached_tests = "T E S T S" in log
            result.update(parse_surefire(log))
            result["build_timeout"] = timed_out
            result["build_seconds"] = round(secs, 2)
            result["compile_ok"] = (not compile_failed) and reached_tests
            result["tests_ok"] = (rc == 0 and not timed_out and (result["tests_run"] or 0) > 0
                                  and result["tests_failures"] == 0 and result["tests_errors"] == 0)
        else:
            (out_dir / "build.log").write_text("[runner] nicht gebaut: extract_ok=false\n", encoding="utf-8")
        # 6. Diff, zurücksetzen
        patch = git(tree, "diff", "--", args.file)
    finally:
        git(tree, "checkout", "--", args.file)
    (out_dir / "diff.patch").write_text(patch, encoding="utf-8")
    result.update(diff_stats(patch))
    result["tree_clean_after"] = tree_clean(tree)
    result["total_seconds"] = round(time.monotonic() - t_start, 2)
    write_json(out_dir / "result.json", result)

    # Sicherheitsprüfung: Schlüssel darf in keiner Ablage stehen
    if not args.dry_run:
        key = load_key()
        for p in out_dir.iterdir():
            if key in p.read_text(encoding="utf-8", errors="ignore"):
                p.unlink()
                sys.exit(f"Schlüssel in {p.name} gefunden, Datei gelöscht")

    print(json.dumps({k: result[k] for k in (
        "run_id", "model_returned", "stop_reason", "truncated", "input_tokens", "output_tokens",
        "extract_ok", "compile_ok", "tests_ok", "tests_run", "diff_lines_added",
        "diff_lines_removed", "added_log_call_lines", "api_seconds", "build_seconds",
        "total_seconds", "tree_clean_after")}, indent=2, ensure_ascii=False))
    print(f"Ablage: {out_dir}")
    return 0 if result["tree_clean_after"] else 1


if __name__ == "__main__":
    sys.exit(main())
