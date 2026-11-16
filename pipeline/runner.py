#!/usr/bin/env python3
"""Einzelner Lauf: Datei an das Modell, Antwort entnehmen, bauen, testen, ablegen.

Ablauf je Lauf (PoC):
  1. Originaldatei aus dem Arbeitsbaum lesen, Baum muss sauber sein.
  2. Anfrage: Prompt aus der Vorlage (prompts/p1.md, prompts/p2.md). Ersetzt
     werden {logging_api} (targets.yaml, logging.api), {file_path},
     {source_code} (die Datei in einem Java-Codeblock) und in P2
     {catalog_block} (prompts/catalog_block.md, ohne die Kommentarzeile).
  3. Antwort roh speichern (Modellkennung, stop_reason, Tokenzahlen).
  4. Datei aus der Antwort entnehmen (genau ein Codeblock).
  5. Datei schreiben, bauen und testen (Arbeitsbaum, Befehl und Zeitlimit je
     Anwendung aus pipeline/builds.yaml, einheitlich für alle Dateien).
  6. git diff speichern, Baum zurücksetzen, Sauberkeit prüfen.
  7. Ablage unter runs/poc/<lauf-id>/.

Mit --dry-run gibt es keinen Modellaufruf; die Originaldatei gilt als Antwort.
Mit --ping geht nur eine kurze Frage an das Modell (Kennung und Anbieter
bestätigen); Arbeitsbaum und Ablage bleiben unberührt.

Modell, Zugangsweg, Anbieter und Parameter stehen in pipeline/models.yaml.
Zugangswege: "anthropic" (Claude API) und "openrouter". Eine temperature wird
nur gesendet, wenn models.yaml eine vorgibt.

Abgebrochene Läufe: Scheitert ein Lauf an der Infrastruktur
(Verbindungsabbruch, Standby, Zeitüberschreitung, HTTP 5xx, 408, 429), gibt
es bis zu drei Versuche je Lauf; jeder Abbruch bleibt mit eigenem Eintrag in
der Ablage (run_status infrastructure_error, der nächste Versuch nennt ihn in
retry_of). Bei HTTP 401, 402 und 403 wird angehalten, ohne einen Lauf als
gescheitert zu markieren. Scheitert ein Lauf am Modell (abgeschnitten, kein
Codeblock, kompiliert nicht, Tests rot), zählt er als Ergebnis und wird
nicht wiederholt. Die Studie arbeitet pipeline/study.py ab.

Die Schlüssel kommen ausschließlich aus SECLOGBENCH_ANTHROPIC_KEY bzw.
SECLOGBENCH_OPENROUTER_KEY in ~/.config/seclogbench/keys.env und werden
nirgends gespeichert.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import http.client
import json
import os
import re
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PROMPT = REPO_ROOT / "prompts" / "p1.md"
CATALOG_BLOCK = REPO_ROOT / "prompts" / "catalog_block.md"
# der Katalogblock geht mit allen vier Abschnitten in den Prompt
CATALOG_HEADINGS = ["## Ereignistypen", "## Pflichtfelder je Log-Aufruf",
                    "## Nicht zu protokollierende Daten", "## Regeln"]
# erste Zeile von catalog_block.md: Fassung und SHA-256 als Kommentar
CATALOG_COMMENT_RE = re.compile(r"\A<!-- .* -->\n+")
DEFAULT_RUNS = REPO_ROOT / "runs" / "poc"
KEY_FILE = Path.home() / ".config" / "seclogbench" / "keys.env"
KEY_VARS = {"anthropic": "SECLOGBENCH_ANTHROPIC_KEY",
            "openrouter": "SECLOGBENCH_OPENROUTER_KEY"}

MODELS_FILE = REPO_ROOT / "pipeline" / "models.yaml"
BUILDS_FILE = REPO_ROOT / "pipeline" / "builds.yaml"
TARGETS_FILE = REPO_ROOT / "targets.yaml"
DEFAULT_TARGET = "teedy"
PLACEHOLDERS = ("logging_api", "file_path", "source_code", "catalog_block")
PLACEHOLDER_RE = re.compile(r"\{([a-z_]+)\}")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_GENERATION_URL = "https://openrouter.ai/api/v1/generation"
OPENROUTER_TIMEOUT_S = 600   # Wartezeit je Lesevorgang im Datenstrom
NOT_GIVEN = "nicht angegeben"
PING_TEXT = "Antworte nur mit dem Wort: bereit"
# Schlüssel der Anfrage, die der Runner selbst setzt; unter params in
# models.yaml nicht erlaubt
RESERVED_PARAMS = {"model", "messages", "provider", "stream"}

# Log-Aufrufe in hinzugefügten Zeilen (nur Zählung, keine Bewertung). Nicht
# verlässlich: erkennt nur Logger mit den Namen log, logger, LOG, LOGGER und
# keine Aufrufe über Hilfsmethoden. In result.json: added_log_call_lines_naive.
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


def load_key(access: str) -> str:
    key_var = KEY_VARS[access]
    if not KEY_FILE.is_file():
        sys.exit(f"Schlüsseldatei fehlt: {KEY_FILE}")
    for raw in KEY_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        if name.strip() == key_var:
            value = value.strip().strip('"').strip("'")
            if value:
                return value
    sys.exit(f"{key_var} nicht in {KEY_FILE} gefunden")


def parse_surefire(log: str) -> dict:
    """Summe der Surefire-Zusammenfassungen aller Module (eine Zeile je
    Modul, ohne die Zeilen je Testklasse)."""
    pat = re.compile(r"Tests run: (\d+), Failures: (\d+), Errors: (\d+), Skipped: (\d+)\s*$")
    total = None
    for line in log.splitlines():
        if " - in " in line or " -- in " in line:
            continue
        m = pat.search(line)
        if m:
            total = [a + int(b) for a, b in zip(total or [0, 0, 0, 0], m.groups())]
    if total is None:
        return {"tests_run": None, "tests_failures": None, "tests_errors": None, "tests_skipped": None}
    run, fail, err, skip = total
    return {"tests_run": run, "tests_failures": fail, "tests_errors": err, "tests_skipped": skip}


def load_build_config(builds_file: Path, targets_file: Path, target: str) -> dict:
    """Arbeitsbaum, Befehl und Zeitlimit der Anwendung aus builds.yaml; der
    erwartete Stand (sha) kommt aus targets.yaml."""
    doc = yaml.safe_load(builds_file.read_text(encoding="utf-8")) or {}
    entry = (doc.get("targets") or {}).get(target)
    if not isinstance(entry, dict):
        raise ValueError(f"{builds_file.name}: Anwendung '{target}' fehlt")
    worktree, command, timeout = entry.get("worktree"), entry.get("command"), entry.get("timeout_s")
    if not worktree or not isinstance(command, list) or not command \
            or not all(isinstance(c, str) for c in command) or not isinstance(timeout, int):
        raise ValueError(f"{builds_file.name}: {target} braucht worktree, command (Liste) "
                         f"und timeout_s (Zahl)")
    sha = ((yaml.safe_load(targets_file.read_text(encoding="utf-8")) or {}).get(target) or {}).get("sha")
    if not sha:
        raise ValueError(f"{targets_file.name}: sha für '{target}' fehlt")
    return {"worktree": Path(worktree).expanduser(), "command": command,
            "timeout_s": timeout, "sha": sha, "study_worktree": entry.get("study_worktree")}


_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def java_major(version_output: str) -> int | None:
    """Hauptversion aus `java -version` (version "11.0.33") oder
    `mvn -version` (Java version: 11.0.33)."""
    m = re.search(r'(?:version "|Java version: )(\d+)', version_output)
    return int(m.group(1)) if m else None


def java_environment(builds_file: Path) -> tuple[dict, dict]:
    """Umgebung für den Bau mit ausdrücklich gesetztem JAVA_HOME. Prüft die
    Hauptversion laut `java -version` und `mvn -version`. Rückgabe:
    (Umgebungsvariablen, Angaben für result.json)."""
    cfg = (yaml.safe_load(builds_file.read_text(encoding="utf-8")) or {}).get("java") or {}
    home, major = cfg.get("home"), cfg.get("major")
    if not home or not isinstance(major, int):
        raise ValueError(f"{builds_file.name}: java.home und java.major fehlen")
    home = Path(home).expanduser()
    env = {**os.environ, "JAVA_HOME": str(home),
           "PATH": f"{home / 'bin'}{os.pathsep}{os.environ.get('PATH', '')}"}
    try:
        java = subprocess.run([str(home / "bin" / "java"), "-version"], env=env,
                              capture_output=True, text=True)
        mvn = subprocess.run(["mvn", "-version"], env=env, capture_output=True, text=True)
    except OSError as e:
        raise ValueError(f"java oder mvn nicht ausführbar: {e}")
    java_out = (java.stderr + java.stdout).strip()
    mvn_out = _ANSI_RE.sub("", mvn.stdout + mvn.stderr).strip()
    check_java_major(java_out, mvn_out, major)
    return env, {"java_home": str(home), "java_version": java_out, "mvn_version": mvn_out}


def check_java_major(java_out: str, mvn_out: str, major: int) -> None:
    for name, out in (("java -version", java_out), ("mvn -version", mvn_out)):
        found = java_major(out)
        if found != major:
            raise ValueError(f"{name} meldet Java {found}, verlangt ist {major}; "
                             f"kein Modellaufruf")


def run_build(tree: Path, command: list[str], timeout_s: int,
              env: dict | None = None) -> tuple[int | None, bool, float, str]:
    """Bauen und testen mit Zeitlimit. Rückgabe: (rc, timeout, sekunden, log)."""
    t0 = time.monotonic()
    proc = subprocess.Popen(command, cwd=tree, stdout=subprocess.PIPE, env=env,
                            stderr=subprocess.STDOUT, text=True, start_new_session=True)
    try:
        out, _ = proc.communicate(timeout=timeout_s)
        return proc.returncode, False, time.monotonic() - t0, out
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        out, _ = proc.communicate()
        return None, True, time.monotonic() - t0, out + f"\n[runner] Zeitlimit {timeout_s}s überschritten, abgebrochen\n"


def diff_stats(patch: str) -> dict:
    added = [l[1:] for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++")]
    removed = [l for l in patch.splitlines() if l.startswith("-") and not l.startswith("---")]
    return {
        "diff_lines_added": len(added),
        "diff_lines_removed": len(removed),
        "added_log_call_lines_naive": sum(1 for l in added if LOG_CALL_RE.search(l)),
    }


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# Prompt: Platzhalter
# --------------------------------------------------------------------------

def load_logging_api(targets_file: Path, target: str) -> str:
    """logging.api der Anwendung aus targets.yaml."""
    doc = yaml.safe_load(targets_file.read_text(encoding="utf-8")) or {}
    if target not in doc:
        raise ValueError(f"Anwendung '{target}' fehlt in {targets_file.name}")
    api = ((doc[target] or {}).get("logging") or {}).get("api")
    if not isinstance(api, str) or not api.strip():
        raise ValueError(f"logging.api für '{target}' fehlt in {targets_file.name}")
    return api


def load_catalog_block(path: Path) -> str:
    """Katalogblock für P2 im Wortlaut der Datei; verlangt die Kommentarzeile
    am Anfang und alle vier Abschnitte."""
    text = path.read_text(encoding="utf-8")
    if not CATALOG_COMMENT_RE.match(text):
        raise ValueError(f"{path.name}: Kommentarzeile mit Fassung und SHA-256 fehlt")
    missing = [h for h in CATALOG_HEADINGS if h not in text.splitlines()]
    if missing:
        raise ValueError(f"{path.name}: Abschnitte fehlen: {', '.join(missing)}")
    return text


def strip_catalog_comment(block: str) -> str:
    """Entfernt die Kommentarzeile (Fassung, SHA-256); sie geht nicht in den Prompt."""
    return CATALOG_COMMENT_RE.sub("", block, count=1)


def code_block(source: str) -> str:
    """Die Datei in einem Java-Codeblock."""
    return "```java\n" + source + ("" if source.endswith("\n") else "\n") + "```"


def render_prompt(template: str, *, logging_api: str, file_path: str, source: str,
                  catalog_block: str | None = None) -> str:
    """Fertiger Prompt aus der Vorlage. Ersetzt wird in einem Durchgang und
    nur in der Vorlage; eingesetzter Text (Quellcode, Katalog) wird nicht
    erneut durchsucht. Die Vorlage muss {source_code} enthalten; unbekannte
    Platzhalter und fehlende Werte sind Fehler."""
    values = {"logging_api": logging_api, "file_path": file_path,
              "source_code": code_block(source),
              "catalog_block": (None if catalog_block is None
                                else strip_catalog_comment(catalog_block).rstrip("\n"))}
    found = PLACEHOLDER_RE.findall(template)
    unknown = sorted(set(found) - set(PLACEHOLDERS))
    if unknown:
        raise ValueError("unbekannte Platzhalter in der Vorlage: "
                         + ", ".join("{%s}" % u for u in unknown))
    if "source_code" not in found:
        raise ValueError("die Vorlage enthält {source_code} nicht")
    missing = sorted(n for n in set(found) if values[n] is None)
    if missing:
        raise ValueError("kein Wert für " + ", ".join("{%s}" % m for m in missing))
    return PLACEHOLDER_RE.sub(lambda m: values[m.group(1)], template)


# --------------------------------------------------------------------------
# Modellkonfiguration (pipeline/models.yaml) und Anfrage
# --------------------------------------------------------------------------

def load_model_config(path: Path, name: str | None = None) -> dict:
    """Liest einen Eintrag aus models.yaml und prüft ihn. Ohne name gilt
    der Eintrag unter 'default'."""
    doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    models = doc.get("models") or {}
    name = name or doc.get("default")
    if not name:
        raise ValueError(f"{path.name}: kein Modell gewählt und kein 'default' gesetzt")
    if name not in models:
        raise ValueError(f"{path.name}: Modell '{name}' fehlt "
                         f"(vorhanden: {', '.join(sorted(models)) or 'keine'})")
    return validate_model_config(name, models[name])


def validate_model_config(name: str, entry: dict) -> dict:
    entry = entry if isinstance(entry, dict) else {}
    access = entry.get("access")
    if access not in KEY_VARS:
        raise ValueError(f"{name}: access '{access}' unbekannt "
                         f"(erlaubt: {', '.join(sorted(KEY_VARS))})")
    model = entry.get("model")
    if not isinstance(model, str) or not model.strip():
        raise ValueError(f"{name}: model fehlt")
    params = entry.get("params") or {}
    if not isinstance(params, dict):
        raise ValueError(f"{name}: params muss eine Zuordnung sein")
    reserved = RESERVED_PARAMS & set(params)
    if reserved:
        raise ValueError(f"{name}: params darf {sorted(reserved)} nicht enthalten")
    provider = entry.get("provider")
    quantization = entry.get("quantization")
    open_weights = bool(entry.get("open_weights"))
    if access == "openrouter":
        # genau ein Anbieter, kein Ausweichen
        if not isinstance(provider, str) or not provider.strip():
            raise ValueError(f"{name}: provider muss genau ein Anbieter sein (Zeichenkette)")
        if quantization is not None and (not isinstance(quantization, str) or not quantization.strip()):
            raise ValueError(f"{name}: quantization muss ein fester Wert sein (Zeichenkette)")
        if open_weights and quantization is None:
            raise ValueError(f"{name}: offene Gewichte verlangen einen festen Wert für quantization")
    elif provider is not None or quantization is not None or open_weights:
        raise ValueError(f"{name}: provider, quantization und open_weights gibt es nur "
                         f"beim Zugangsweg openrouter")
    return {"name": name, "access": access, "model": model, "provider": provider,
            "quantization": quantization, "open_weights": open_weights, "params": dict(params),
            "reserve": bool(entry.get("reserve"))}


def build_request(cfg: dict, user_text: str) -> dict:
    """Anfrage für den Zugangsweg des Modells. Parameter kommen unverändert
    aus models.yaml; nichts wird ergänzt, auch keine temperature."""
    req = {"model": cfg["model"], **cfg["params"],
           "messages": [{"role": "user", "content": user_text}]}
    if cfg["access"] == "openrouter":
        provider = {"order": [cfg["provider"]],
                    "allow_fallbacks": False,
                    "require_parameters": True}
        if cfg["quantization"] is not None:
            provider["quantizations"] = [cfg["quantization"]]
        req["provider"] = provider
        req["stream"] = True
    return req


# --------------------------------------------------------------------------
# Modellaufruf
# --------------------------------------------------------------------------

EMPTY_ANSWER = {"text": "", "model_returned": None, "served_provider": None,
                "served_service_tier": None, "cost": None,
                "request_id": None, "stop_reason": None, "truncated": False,
                "api_error": None, "input_tokens": None, "output_tokens": None,
                "reasoning_tokens": None, "cache_read_input_tokens": None,
                "cache_creation_input_tokens": None}


MAX_ATTEMPTS = 3                 # Versuche je Lauf bei Infrastrukturfehlern
HALT_STATUS = {401, 402, 403}    # Zugang oder Guthaben: anhalten


class CallFailed(Exception):
    """Der Aufruf lieferte keine Antwort des Modells. kind:
    "infrastructure" (Verbindungsabbruch, Zeitüberschreitung, HTTP 5xx, 408,
    429; bis zu drei Versuche je Lauf), "halt" (HTTP 401, 402, 403: anhalten,
    kein Lauf gilt als gescheitert) oder "request" (übrige HTTP-Fehler,
    unerwartet: anhalten und melden)."""

    def __init__(self, kind: str, detail: str, seconds: float | None = None,
                 status: int | None = None):
        super().__init__(detail)
        self.kind, self.detail, self.seconds, self.status = kind, detail, seconds, status


def _status_code(status) -> int | None:
    try:
        return int(status)
    except (TypeError, ValueError):
        return None


def failure_kind(status) -> str:
    """Einordnung eines HTTP-Status oder Fehlercodes aus dem Datenstrom."""
    code = _status_code(status)
    if code is None:
        return "infrastructure"          # ohne Status: Verbindung oder Zeitüberschreitung
    if code in HALT_STATUS:
        return "halt"
    return "infrastructure" if code >= 500 or code in (408, 429) else "request"


def call_anthropic(params: dict) -> tuple[dict, float, str | None]:
    import anthropic  # nur im echten Lauf nötig

    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        sys.exit("ANTHROPIC_API_KEY/ANTHROPIC_AUTH_TOKEN ist gesetzt; abgebrochen, um nur "
                 f"{KEY_VARS['anthropic']} zu verwenden")
    key = load_key("anthropic")
    client = anthropic.Anthropic(api_key=key, max_retries=0)
    t0 = time.monotonic()
    try:
        with client.messages.stream(**params) as stream:
            message = stream.get_final_message()
            request_id = getattr(stream, "request_id", None) or getattr(message, "_request_id", None)
    except anthropic.APIStatusError as e:
        raise CallFailed(failure_kind(e.status_code),
                         f"HTTP {e.status_code}: {e}".replace(key, "***")[:1000],
                         time.monotonic() - t0, _status_code(e.status_code))
    except Exception as e:               # Verbindungsabbruch, Zeitüberschreitung
        raise CallFailed("infrastructure", f"{type(e).__name__}: {e}".replace(key, "***")[:1000],
                         time.monotonic() - t0)
    return message.to_dict(), time.monotonic() - t0, request_id


def assemble_stream(lines: Iterable[str]) -> dict:
    """Setzt die Antwort aus dem Datenstrom (SSE) von OpenRouter zusammen.
    Kommentarzeilen (": ...") und Leerzeilen werden übergangen."""
    out: dict = {"id": None, "model": None, "provider": None, "content": "",
                 "reasoning": "", "finish_reason": None, "native_finish_reason": None,
                 "service_tier": None, "usage": None, "error": None, "chunks": 0,
                 "done": False}
    for raw in lines:
        line = raw.rstrip("\r\n")
        if not line.startswith("data:"):
            continue
        data = line[len("data:"):].strip()
        if data == "[DONE]":
            out["done"] = True
            break
        chunk = json.loads(data)
        out["chunks"] += 1
        for key in ("id", "model", "provider", "service_tier"):
            if out[key] is None and chunk.get(key):
                out[key] = chunk[key]
        if chunk.get("usage"):
            out["usage"] = chunk["usage"]
        if chunk.get("error"):
            out["error"] = chunk["error"]
        for choice in chunk.get("choices") or []:
            delta = choice.get("delta") or {}
            out["content"] += delta.get("content") or ""
            out["reasoning"] += delta.get("reasoning") or ""
            for key in ("finish_reason", "native_finish_reason"):
                if choice.get(key):
                    out[key] = choice[key]
            if choice.get("error"):
                out["error"] = choice["error"]
    return out


def call_openrouter(body: dict) -> tuple[dict, float, str]:
    """Rückgabe: (zusammengesetzte Antwort, Sekunden, Datenstrom im Wortlaut)."""
    key = load_key("openrouter")
    req = urllib.request.Request(
        OPENROUTER_URL, data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    t0 = time.monotonic()
    raw_lines: list[str] = []
    try:
        with urllib.request.urlopen(req, timeout=OPENROUTER_TIMEOUT_S) as resp:
            for raw in resp:
                raw_lines.append(raw.decode("utf-8"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace").replace(key, "***")[:1000]
        raise CallFailed(failure_kind(e.code), f"HTTP {e.code}: {detail}", time.monotonic() - t0,
                         e.code)
    except (OSError, http.client.HTTPException) as e:   # Verbindungsabbruch, Zeitüberschreitung
        raise CallFailed("infrastructure", f"{type(e).__name__}: {e}".replace(key, "***")[:1000],
                         time.monotonic() - t0)
    resp = assemble_stream(raw_lines)
    seconds = time.monotonic() - t0
    if resp["error"] is not None:
        code = resp["error"].get("code") if isinstance(resp["error"], dict) else None
        raise CallFailed(failure_kind(code), f"Fehler im Datenstrom: {json.dumps(resp['error'], ensure_ascii=False)}"[:1000],
                         seconds, _status_code(code))
    if not resp["done"] and resp["finish_reason"] is None:
        raise CallFailed("infrastructure", "Datenstrom endet ohne Abschluss", seconds)
    return resp, seconds, "".join(raw_lines)


def normalize_anthropic(message: dict, request_id: str | None) -> dict:
    usage = message.get("usage") or {}
    stop = message.get("stop_reason")
    return {
        "text": "".join(b.get("text", "") for b in message.get("content", [])
                        if b.get("type") == "text"),
        "model_returned": message.get("model"),
        "served_provider": "anthropic (Claude API)",
        "served_service_tier": usage.get("service_tier"),
        "request_id": request_id,
        "stop_reason": stop,
        "truncated": stop == "max_tokens",
        "api_error": None,
        "input_tokens": usage.get("input_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "reasoning_tokens": None,
        "cache_read_input_tokens": usage.get("cache_read_input_tokens"),
        "cache_creation_input_tokens": usage.get("cache_creation_input_tokens"),
        "cost": None,
    }


def normalize_openrouter(resp: dict) -> dict:
    usage = resp.get("usage") or {}
    stop = resp.get("finish_reason")
    return {
        "text": resp.get("content") or "",
        "model_returned": resp.get("model"),
        "served_provider": resp.get("provider") or NOT_GIVEN,
        "served_service_tier": resp.get("service_tier") or NOT_GIVEN,
        "request_id": resp.get("id"),
        "stop_reason": stop,
        "truncated": stop == "length",
        "api_error": resp.get("error"),
        "input_tokens": usage.get("prompt_tokens"),
        "output_tokens": usage.get("completion_tokens"),
        "reasoning_tokens": (usage.get("completion_tokens_details") or {}).get("reasoning_tokens"),
        "cache_read_input_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
        "cache_creation_input_tokens": None,
        "cost": usage.get("cost"),
    }


def call_model(cfg: dict, request: dict, out_dir: Path | None) -> tuple[dict, float]:
    """Ruft das Modell über den Zugangsweg aus der Konfiguration auf und
    legt die Rohantwort ab (falls out_dir gesetzt)."""
    if cfg["access"] == "anthropic":
        message, seconds, request_id = call_anthropic(request)
        if out_dir is not None:
            write_json(out_dir / "response.json", message)
        return normalize_anthropic(message, request_id), seconds
    resp, seconds, raw = call_openrouter(request)
    if out_dir is not None:
        (out_dir / "response.sse").write_text(raw, encoding="utf-8")
        write_json(out_dir / "response.json", resp)
    return normalize_openrouter(resp), seconds


def fetch_generation(generation_id: str) -> dict | str:
    """Angaben von OpenRouter zu einer Anfrage (Anbieter, Kosten); kein
    Modellaufruf. Die Angaben stehen erst kurz nach der Antwort bereit."""
    key = load_key("openrouter")
    req = urllib.request.Request(OPENROUTER_GENERATION_URL + "?id=" + generation_id,
                                 headers={"Authorization": f"Bearer {key}"})
    for _ in range(5):
        time.sleep(2)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8")).get("data")
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
        except (urllib.error.URLError, ValueError) as e:
            last = type(e).__name__
    return f"nicht abrufbar ({last})"


def ping(cfg: dict, max_tokens: int | None = None) -> int:
    """Eine kurze Frage; zeigt Kennung und Anbieter laut Antwort. max_tokens
    begrenzt nur diesen Testaufruf, nicht die Läufe."""
    request = build_request(cfg, PING_TEXT)
    if max_tokens is not None:
        request["max_tokens"] = max_tokens
    try:
        answer, seconds = call_model(cfg, request, None)
    except CallFailed as e:
        sys.exit(f"Aufruf gescheitert ({e.kind}): {e.detail}")
    generation = None
    if cfg["access"] == "openrouter" and answer["request_id"]:
        generation = fetch_generation(answer["request_id"])
    print(json.dumps({
        "access": cfg["access"],
        "model_requested": cfg["model"],
        "provider_requested": cfg["provider"],
        "quantization_requested": cfg["quantization"],
        "request_sent": {k: v for k, v in request.items() if k != "messages"},
        "model_returned": answer["model_returned"],
        "served_provider": answer["served_provider"],
        "served_service_tier": answer["served_service_tier"],
        "cost": answer["cost"],
        "generation": generation,
        "request_id": answer["request_id"],
        "stop_reason": answer["stop_reason"],
        "input_tokens": answer["input_tokens"],
        "output_tokens": answer["output_tokens"],
        "reasoning_tokens": answer["reasoning_tokens"],
        "api_seconds": round(seconds, 2),
        "text": answer["text"][:200],
    }, indent=2, ensure_ascii=False))
    return 0


# --------------------------------------------------------------------------
# Lauf
# --------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", help="Pfad relativ zum Arbeitsbaum")
    ap.add_argument("--dry-run", action="store_true", help="kein Modellaufruf; Original gilt als Antwort")
    ap.add_argument("--ping", action="store_true",
                    help="nur eine kurze Frage an das Modell; kein Lauf, keine Ablage")
    ap.add_argument("--ping-max-tokens", type=int, metavar="N",
                    help="Obergrenze der Ausgabe nur für --ping")
    ap.add_argument("--model", help="Eintrag in models.yaml (Standard: dortiger 'default')")
    ap.add_argument("--models-file", type=Path, default=MODELS_FILE)
    ap.add_argument("--target", default=DEFAULT_TARGET,
                    help="Anwendung in targets.yaml und builds.yaml (logging.api, Stand, "
                         "Arbeitsbaum, Bau-Befehl)")
    ap.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT)
    ap.add_argument("--catalog-block", type=Path, default=CATALOG_BLOCK,
                    help="Katalogblock für Vorlagen mit {catalog_block}")
    ap.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS)
    ap.add_argument("--retry-of", metavar="LAUF-ID",
                    help="dieser Lauf ist die einmalige Wiederholung eines an der "
                         "Infrastruktur gescheiterten Laufs")
    args = ap.parse_args()

    try:
        cfg = load_model_config(args.models_file, args.model)
        logging_api = load_logging_api(TARGETS_FILE, args.target)
    except ValueError as e:
        sys.exit(str(e))
    if cfg["reserve"]:
        sys.exit(f"{cfg['name']} ist in {args.models_file.name} als reserve gekennzeichnet "
                 f"und wird nicht verwendet")

    if args.ping:
        return ping(cfg, args.ping_max_tokens)
    if not args.file:
        ap.error("file fehlt")
    # JDK prüfen, bevor ein Modell aufgerufen wird
    try:
        args.build = load_build_config(BUILDS_FILE, TARGETS_FILE, args.target)
        args.build_env, args.java_info = java_environment(BUILDS_FILE)
    except ValueError as e:
        sys.exit(str(e))

    # Scheitert der Aufruf an der Infrastruktur, gibt es bis zu drei
    # Versuche; jeder Abbruch bleibt mit eigenem Eintrag in der Ablage.
    retry_of = args.retry_of
    attempts = 1 if (retry_of or args.dry_run) else MAX_ATTEMPTS
    for attempt in range(1, attempts + 1):
        result = run_attempt(args, cfg, logging_api, retry_of)
        if result["run_status"] != "infrastructure_error":
            break
        if attempt < attempts:
            print(f"Lauf {result['run_id']} an der Infrastruktur gescheitert "
                  f"({result['error']}); neuer Versuch", file=sys.stderr)
            retry_of = result["run_id"]
            time.sleep(retry_wait(attempt, result.get("error_status")))
    if not result["tree_clean_after"]:
        return 1
    if result["run_status"] in ("halt_error", "request_error"):
        print(f"Angehalten: {result['error']}", file=sys.stderr)
    return 0 if result["run_status"] == "ok" else 2


def retry_wait(attempt: int, status: int | None) -> int:
    """Wartezeit in Sekunden vor dem nächsten Versuch; bei HTTP 429 wachsend."""
    return (60, 180, 300)[min(attempt, 3) - 1] if status == 429 else 10 * attempt


def run_attempt(args, cfg: dict, logging_api: str, retry_of: str | None) -> dict:
    """Ein Versuch eines Laufs. args braucht: file, prompt, catalog_block,
    runs_dir, dry_run, target, build, build_env, java_info. Wahlweise:
    out_dir und run_id (feste Ablage statt Zeitstempel), build_lock
    (Kontextmanager um Bauen und Testen), extra (weitere Felder für
    result.json)."""
    tree: Path = args.build["worktree"].resolve()
    t_start = time.monotonic()

    # 1. Arbeitsbaum prüfen, Originaldatei lesen
    head = git(tree, "rev-parse", "HEAD").strip()
    if head != args.build["sha"]:
        sys.exit(f"Arbeitsbaum steht auf {head}, erwartet {args.build['sha']}")
    if not tree_clean(tree):
        sys.exit("Arbeitsbaum ist nicht sauber")
    target = tree / args.file
    original_bytes = target.read_bytes()
    original = original_bytes.decode("utf-8")

    prompt_bytes = args.prompt.read_bytes()
    template = prompt_bytes.decode("utf-8")
    catalog_block = None
    try:
        if "{catalog_block}" in template:
            catalog_block = load_catalog_block(args.catalog_block)
        prompt_rendered = render_prompt(template, logging_api=logging_api, file_path=args.file,
                                        source=original, catalog_block=catalog_block)
    except ValueError as e:
        sys.exit(str(e))
    user_text = prompt_rendered

    mode = "dry" if args.dry_run else "live"
    if getattr(args, "out_dir", None) is not None:
        started = dt.datetime.now(dt.timezone.utc)
        run_id, out_dir = args.run_id, args.out_dir
    else:
        while True:
            started = dt.datetime.now(dt.timezone.utc)
            run_id = started.strftime("%Y%m%dT%H%M%SZ") + f"-{mode}"
            out_dir = args.runs_dir / run_id
            if not out_dir.exists():
                break
            time.sleep(1)
    out_dir.mkdir(parents=True, exist_ok=False)
    build_lock = getattr(args, "build_lock", None) or contextlib.nullcontext
    (out_dir / "prompt_rendered.md").write_text(prompt_rendered, encoding="utf-8", newline="")

    # 2. Anfrage
    request = build_request(cfg, user_text)
    endpoints = {"anthropic": "POST /v1/messages (streaming, Python SDK messages.stream)",
                 "openrouter": f"POST {OPENROUTER_URL} (streaming)"}
    not_sent = {"system": "keiner"}
    if "temperature" not in cfg["params"]:
        not_sent["temperature"] = "nicht gesetzt (models.yaml gibt keine vor)"
    request_record = {
        "access": cfg["access"],
        "endpoint": endpoints[cfg["access"]],
        "model_config": cfg["name"],
        "params": request,
        "not_sent": not_sent,
        "prompt_path": str(args.prompt.relative_to(REPO_ROOT)) if args.prompt.is_relative_to(REPO_ROOT) else str(args.prompt),
        "prompt_sha256": sha256_bytes(prompt_bytes),
        "target": args.target,
        "logging_api": logging_api,
        "prompt_rendered_sha256": sha256_bytes(prompt_rendered.encode("utf-8")),
        "catalog_block_sha256": (sha256_bytes(catalog_block.encode("utf-8"))
                                 if catalog_block is not None else None),
        "user_text_sha256": sha256_bytes(user_text.encode("utf-8")),
        "dry_run": args.dry_run,
        "retry_of": retry_of,
    }
    write_json(out_dir / "request.json", request_record)

    # 3. Antwort
    api_seconds = None
    failure: CallFailed | None = None
    if args.dry_run:
        text = "```java\n" + original + "```\n"
        write_json(out_dir / "response.json", {"dry_run": True, "content": [{"type": "text", "text": text}],
                                               "model": None, "stop_reason": None, "usage": None})
        answer = {**EMPTY_ANSWER, "text": text}
    else:
        try:
            answer, api_seconds = call_model(cfg, request, out_dir)
        except CallFailed as e:
            failure, answer, api_seconds = e, dict(EMPTY_ANSWER), e.seconds

    text = answer["text"]
    truncated = answer["truncated"]

    # 4. Entnehmen
    ex = extract_code(text)
    extract_ok = ex.ok and not truncated and failure is None
    if failure is not None:
        extract_reason = "not_run"
    elif truncated and ex.ok:
        extract_reason = "truncated"
    else:
        extract_reason = ex.reason

    result: dict = {
        "run_id": run_id,
        "timestamp_utc": started.isoformat(timespec="seconds"),
        "mode": mode,
        # ok | infrastructure_error (wird einmal wiederholt) | request_error
        "run_status": "ok" if failure is None else f"{failure.kind}_error",
        "error": None if failure is None else failure.detail,
        "error_status": None if failure is None else failure.status,
        "retry_of": retry_of,
        **(getattr(args, "extra", None) or {}),
        "runner_commit": subprocess.run(["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
                                        capture_output=True, text=True).stdout.strip(),
        "target": args.target,
        "target_repo": str(tree),
        "target_commit": head,
        "target_file": args.file,
        **args.java_info,
        "build_command": " ".join(args.build["command"]),
        "build_timeout_s": args.build["timeout_s"],
        "file_sha256_before": sha256_bytes(original_bytes),
        "prompt_path": request_record["prompt_path"],
        "prompt_sha256": request_record["prompt_sha256"],
        "logging_api": logging_api,
        # der fertige Prompt selbst liegt in prompt_rendered.md (enthält die
        # vollständige Quelldatei, daher nicht im Repository)
        "prompt_rendered_file": "prompt_rendered.md",
        "prompt_rendered_sha256": request_record["prompt_rendered_sha256"],
        "catalog_block_sha256": request_record["catalog_block_sha256"],
        "access": cfg["access"],
        "model_config": cfg["name"],
        "model_requested": cfg["model"],
        "model_returned": answer["model_returned"],
        "provider_requested": cfg["provider"],
        "quantization_requested": cfg["quantization"],
        "served_provider": answer["served_provider"],
        "served_service_tier": answer["served_service_tier"],
        "request_id": answer["request_id"],
        "params": {**cfg["params"], "temperature": cfg["params"].get("temperature")},
        "stop_reason": answer["stop_reason"],
        "truncated": truncated,
        "input_tokens": answer["input_tokens"],
        "output_tokens": answer["output_tokens"],
        "reasoning_tokens": answer["reasoning_tokens"],
        "cache_read_input_tokens": answer["cache_read_input_tokens"],
        "cache_creation_input_tokens": answer["cache_creation_input_tokens"],
        "cost": answer["cost"],
        "api_seconds": round(api_seconds, 2) if api_seconds is not None else None,
        "extract_ok": extract_ok,
        "extract_reason": extract_reason,
        "text_outside_block": ex.text_outside_block,
        "compile_ok": None,
        "tests_ok": None,
        "build_timeout": None,
        "build_wait_seconds": None,
        "build_seconds": None,
        "file_sha256_after": None,
        "tests_run": None, "tests_failures": None, "tests_errors": None, "tests_skipped": None,
        "diff_lines_added": None, "diff_lines_removed": None, "added_log_call_lines_naive": None,
        "tree_clean_after": None,
    }

    if ex.code is not None:
        (out_dir / "output.java").write_text(ex.code, encoding="utf-8")

    # 5. Bauen und testen
    try:
        if extract_ok:
            target.write_text(ex.code, encoding="utf-8")
            result["file_sha256_after"] = sha256_bytes(target.read_bytes())
            t_wait = time.monotonic()
            with build_lock():
                result["build_wait_seconds"] = round(time.monotonic() - t_wait, 2)
                rc, timed_out, secs, log = run_build(tree, args.build["command"],
                                                     args.build["timeout_s"], args.build_env)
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
            (out_dir / "build.log").write_text(
                "[runner] nicht gebaut: " + ("extract_ok=false" if failure is None
                                             else f"run_status={result['run_status']}") + "\n",
                encoding="utf-8")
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
        key = load_key(cfg["access"])
        for p in out_dir.iterdir():
            if key in p.read_text(encoding="utf-8", errors="ignore"):
                p.unlink()
                sys.exit(f"Schlüssel in {p.name} gefunden, Datei gelöscht")

    print(json.dumps({k: result[k] for k in (
        "run_id", "run_status", "error", "retry_of", "access", "model_requested", "model_returned", "served_provider",
        "stop_reason", "truncated", "input_tokens", "output_tokens",
        "extract_ok", "compile_ok", "tests_ok", "tests_run", "diff_lines_added",
        "diff_lines_removed", "added_log_call_lines_naive", "api_seconds", "build_seconds",
        "total_seconds", "tree_clean_after")}, indent=2, ensure_ascii=False))
    print(f"Ablage: {out_dir}")
    return result


if __name__ == "__main__":
    sys.exit(main())
