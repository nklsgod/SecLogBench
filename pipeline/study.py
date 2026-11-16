#!/usr/bin/env python3
"""Studie: Laufplan anlegen und abarbeiten.

  python pipeline/study.py plan             Laufplan runs/study/plan.csv schreiben
  python pipeline/study.py worktrees        Arbeitsbäume je Modell und Anwendung
                                            anlegen und einmal warm bauen
  python pipeline/study.py check --model M  Trockenlauf des Plans (keine Aufrufe)
  python pipeline/study.py run --model M    Plan eines Modells abarbeiten
  python pipeline/study.py weiter           alle Modelle starten bzw. fortsetzen
  python pipeline/study.py progress         runs/study/progress.md schreiben

Der Plan nennt je Lauf Anwendung, Datei, Modell, Prompt, Wiederholung und eine
feste Lauf-ID. Reihenfolge je Modell: erst Wiederholung 1 für alle Dateien und
beide Prompts, dann Wiederholung 2, dann 3.

Wiederaufnahme: Läufe mit gültigem result.json werden übersprungen. Ein
unterbrochener Lauf wird als infrastructure_error abgelegt und neu gestartet.
Ein Aufruf "weiter" genügt.

Ablage je Lauf unter runs/study/<lauf-id>/: result.json, diff.patch, build.log
(und lokal Anfrage, Rohantwort, entnommene Datei, fertiger Prompt). Jeder
Abbruch bleibt mit eigenem Eintrag unter <lauf-id>/abbruch-<n>/.

Fehlerbehandlung:
  Infrastruktur (Verbindungsabbruch, Zeitüberschreitung, HTTP 5xx, 408, 429):
    bis zu drei Versuche je Lauf, bei 429 mit wachsender Wartezeit. Scheitern
    alle drei, hält die Kampagne des Modells an.
  HTTP 401, 402, 403 und unerwartete Fehler: Kampagne des Modells sofort
    anhalten, kein Lauf wird als gescheitert markiert, Meldung in
    runs/study/logs/<modell>.halt.
  Modellfehler (abgeschnitten, kein Codeblock, kompiliert nicht, Tests rot):
    Ergebnis, keine Wiederholung.

Die drei Modelle laufen als getrennte Prozesse nebeneinander, jeder in seinen
Arbeitsbäumen. Bauen und Testen laufen über eine Sperre nacheinander, weil die
Tests feste Ports nutzen.
"""
from __future__ import annotations

import argparse
import contextlib
import csv
import datetime as dt
import fcntl
import json
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner  # noqa: E402

REPO_ROOT = runner.REPO_ROOT
STUDY_DIR = REPO_ROOT / "runs" / "study"
PLAN_FILE = STUDY_DIR / "plan.csv"
PROGRESS_FILE = STUDY_DIR / "progress.md"
LOG_DIR = STUDY_DIR / "logs"
LOCK_DIR = Path.home() / ".cache" / "seclogbench"      # ext4; Sperren nicht unter /mnt/c
DESIGN_TAG = "design-v1"
# Was der Tag festschreibt; bei Abweichung startet keine Kampagne
DESIGN_PATHS = ["prompts", "pipeline/models.yaml", "pipeline/builds.yaml",
                "pipeline/runner.py", "pipeline/study.py", "runs/study/plan.csv",
                "catalog/events.yaml", "targets.yaml"]

PLAN_COLUMNS = ["run_id", "app", "file", "model", "prompt", "repetition"]
PROMPTS = ["p1", "p2"]
REPETITIONS = [1, 2, 3]
RUNNING = "_laufend"
ABORT_PREFIX = "abbruch-"

# Auswahlregel: äußere Schicht, Kandidaten für mindestens fünf Ereignistypen
# laut Kandidatenliste (annotations/candidates_<app>_files.csv). Pfade von dort.
FILES = {
    "teedy": [
        "docs-web/src/main/java/com/sismics/docs/rest/resource/UserResource.java",
        "docs-web/src/main/java/com/sismics/docs/rest/resource/AppResource.java",
        "docs-web/src/main/java/com/sismics/docs/rest/resource/RouteModelResource.java",
        "docs-web/src/main/java/com/sismics/docs/rest/resource/GroupResource.java",
        "docs-web/src/main/java/com/sismics/docs/rest/resource/MetadataResource.java",
        "docs-web/src/main/java/com/sismics/docs/rest/resource/WebhookResource.java",
        "docs-web/src/main/java/com/sismics/docs/rest/resource/ThemeResource.java",
    ],
    "roller": [
        "app/src/main/java/org/apache/roller/weblogger/ui/struts2/admin/UserEdit.java",
        "app/src/main/java/org/apache/roller/weblogger/ui/struts2/core/Register.java",
        "app/src/main/java/org/apache/roller/weblogger/ui/rendering/servlets/CommentServlet.java",
        "app/src/main/java/org/apache/roller/weblogger/ui/struts2/core/Profile.java",
        "app/src/main/java/org/apache/roller/weblogger/ui/struts2/editor/MembersInvite.java",
        "app/src/main/java/org/apache/roller/weblogger/ui/struts2/admin/CreateUserBean.java",
        "app/src/main/java/org/apache/roller/weblogger/ui/struts2/editor/Members.java",
    ],
}
# einmaliger warmer Bau je Arbeitsbaum (wie in der Reproduktion, offline)
WARM_BUILD = {
    "teedy": ["mvn", "-o", "-B", "-ntp", "-Pdev", "clean", "test"],
    "roller": ["mvn", "-o", "-B", "-ntp", "clean", "test"],
}


# --------------------------------------------------------------------------
# Plan
# --------------------------------------------------------------------------

def study_models(models_file: Path = runner.MODELS_FILE) -> list[str]:
    """Modelle der Studie: alle Einträge in models.yaml ohne reserve."""
    doc = yaml.safe_load(models_file.read_text(encoding="utf-8")) or {}
    return [name for name, entry in (doc.get("models") or {}).items()
            if not (entry or {}).get("reserve")]


def build_plan(models: list[str]) -> list[dict]:
    rows = []
    for model in models:
        for rep in REPETITIONS:
            for app, files in FILES.items():
                for file in files:
                    for prompt in PROMPTS:
                        rows.append({
                            "run_id": f"{app}-{Path(file).stem}-{model}-{prompt}-r{rep}",
                            "app": app, "file": file, "model": model,
                            "prompt": prompt, "repetition": rep})
    return rows


def plan_text(rows: list[dict]) -> str:
    lines = [",".join(PLAN_COLUMNS)]
    lines += [",".join(str(r[c]) for c in PLAN_COLUMNS) for r in rows]
    return "\n".join(lines) + "\n"


def load_plan(path: Path | None = None) -> list[dict]:
    with (path or PLAN_FILE).open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["repetition"] = int(r["repetition"])
    return rows


def check_plan(rows: list[dict], models: list[str]) -> list[str]:
    """Prüft den Plan in sich; liefert Fehlermeldungen."""
    errors = []
    ids = [r["run_id"] for r in rows]
    if len(set(ids)) != len(ids):
        errors.append("Lauf-IDs doppelt")
    combos = [(r["app"], r["file"], r["model"], r["prompt"], r["repetition"]) for r in rows]
    if len(set(combos)) != len(combos):
        errors.append("Läufe doppelt")
    expected = build_plan(models)
    if [tuple(r[c] for c in PLAN_COLUMNS) for r in rows] != \
            [tuple(r[c] for c in PLAN_COLUMNS) for r in expected]:
        errors.append("Plan weicht von Dateien, Modellen, Prompts oder Reihenfolge ab")
    return errors


# --------------------------------------------------------------------------
# Ablage und Wiederaufnahme
# --------------------------------------------------------------------------

def valid_result(run_dir: Path) -> bool:
    """Gültiges Ergebnis: result.json lesbar, passende Lauf-ID, run_status ok."""
    try:
        r = json.loads((run_dir / "result.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return r.get("run_id") == run_dir.name and r.get("run_status") == "ok"


def abort_dirs(run_dir: Path) -> list[Path]:
    if not run_dir.is_dir():
        return []
    return sorted((p for p in run_dir.iterdir()
                   if p.is_dir() and p.name.startswith(ABORT_PREFIX)),
                  key=lambda p: int(p.name[len(ABORT_PREFIX):]))


def next_abort_dir(run_dir: Path) -> Path:
    existing = abort_dirs(run_dir)
    n = int(existing[-1].name[len(ABORT_PREFIX):]) + 1 if existing else 1
    return run_dir / f"{ABORT_PREFIX}{n}"


def close_interrupted(run_dir: Path) -> Path | None:
    """Ein unterbrochener Versuch (_laufend ohne Abschluss) wird als
    infrastructure_error abgelegt."""
    running = run_dir / RUNNING
    if not running.is_dir():
        return None
    record = {"run_id": run_dir.name, "run_status": "infrastructure_error",
              "error": "unterbrochen: der Prozess endete vor dem Abschluss des Laufs",
              "interrupted": True,
              "recorded_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    try:
        partial = json.loads((running / "result.json").read_text(encoding="utf-8"))
        record = {**partial, **record}
    except (OSError, ValueError):
        pass
    runner.write_json(running / "result.json", record)
    target = next_abort_dir(run_dir)
    running.rename(target)
    return target


def promote(run_dir: Path) -> None:
    """Abgeschlossener Versuch: Dateien aus _laufend in den Laufordner."""
    running = run_dir / RUNNING
    for p in running.iterdir():
        p.rename(run_dir / p.name)
    running.rmdir()


def campaign(model: str, rows: list[dict], execute, study_dir: Path,
             sleep=time.sleep, log=print) -> tuple[int, str | None]:
    """Arbeitet die Läufe eines Modells ab. execute(row, out_dir, retry_of,
    attempt) liefert result (dict) eines Versuchs. Rückgabe: (Code, Meldung);
    Code 0 = Plan abgearbeitet, 3 = angehalten."""
    for row in rows:
        run_dir = study_dir / row["run_id"]
        if valid_result(run_dir):
            continue
        closed = close_interrupted(run_dir)
        if closed is not None:
            log(f"{row['run_id']}: unterbrochener Versuch abgelegt als {closed.name}")
        failures = 0                      # Infrastrukturfehler in diesem Aufruf
        while True:
            previous = abort_dirs(run_dir)
            retry_of = f"{row['run_id']}/{previous[-1].name}" if previous else None
            result = execute(row, run_dir / RUNNING, retry_of, len(previous) + 1)
            status = result["run_status"]
            if status == "ok":
                promote(run_dir)
                log(f"{row['run_id']}: fertig")
                break
            if status == "infrastructure_error":
                failures += 1
                target = next_abort_dir(run_dir)
                (run_dir / RUNNING).rename(target)
                log(f"{row['run_id']}: Infrastrukturfehler ({result.get('error')}), "
                    f"abgelegt als {target.name}")
                if failures >= runner.MAX_ATTEMPTS:
                    return 3, (f"{row['run_id']}: {failures} Versuche an der Infrastruktur "
                               f"gescheitert, zuletzt: {result.get('error')}")
                sleep(runner.retry_wait(failures, result.get("error_status")))
                continue
            # 401, 402, 403 oder unerwarteter Fehler: anhalten, kein Lauf gilt als gescheitert
            shutil.rmtree(run_dir / RUNNING, ignore_errors=True)
            with contextlib.suppress(OSError):
                run_dir.rmdir()           # nur, wenn leer
            return 3, f"{row['run_id']}: {status}: {result.get('error')}"
    return 0, None


# --------------------------------------------------------------------------
# Umgebung eines Modells
# --------------------------------------------------------------------------

@contextlib.contextmanager
def file_lock(name: str, blocking: bool = True):
    """Sperre über Prozesse hinweg (flock). Nicht blockierend: liefert None,
    wenn die Sperre vergeben ist."""
    LOCK_DIR.mkdir(parents=True, exist_ok=True)
    with (LOCK_DIR / name).open("w") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        except BlockingIOError:
            yield None
            return
        try:
            yield fh
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def build_lock():
    return file_lock("build.lock")


def is_running(model: str) -> bool:
    with file_lock(f"study-{model}.lock", blocking=False) as held:
        return held is None


def study_worktree(app: str, model: str) -> Path:
    cfg = runner.load_build_config(runner.BUILDS_FILE, runner.TARGETS_FILE, app)
    if not cfg.get("study_worktree"):
        raise ValueError(f"builds.yaml: study_worktree für '{app}' fehlt")
    return Path(cfg["study_worktree"].format(model=model)).expanduser()


def prepare(model: str) -> dict:
    """Konfiguration, JDK und Arbeitsbäume eines Modells; prüft Stand und
    Sauberkeit. Keine Modellaufrufe."""
    cfg = runner.load_model_config(runner.MODELS_FILE, model)
    if cfg["reserve"]:
        raise ValueError(f"{model} ist als reserve gekennzeichnet")
    build_env, java_info = runner.java_environment(runner.BUILDS_FILE)
    apps = {}
    for app in FILES:
        build = runner.load_build_config(runner.BUILDS_FILE, runner.TARGETS_FILE, app)
        tree = study_worktree(app, model)
        if not tree.is_dir():
            raise ValueError(f"Arbeitsbaum fehlt: {tree}")
        head = runner.git(tree, "rev-parse", "HEAD").strip()
        if head != build["sha"]:
            raise ValueError(f"{tree} steht auf {head}, erwartet {build['sha']}")
        apps[app] = {"build": {**build, "worktree": tree},
                     "logging_api": runner.load_logging_api(runner.TARGETS_FILE, app)}
    return {"cfg": cfg, "build_env": build_env, "java_info": java_info, "apps": apps}


def make_execute(env: dict, dry_run: bool = False):
    def execute(row: dict, out_dir: Path, retry_of: str | None, attempt: int) -> dict:
        app = env["apps"][row["app"]]
        tree = app["build"]["worktree"]
        if not runner.tree_clean(tree):       # Rest eines unterbrochenen Laufs
            runner.git(tree, "checkout", "--", ".")
            if not runner.tree_clean(tree):
                raise RuntimeError(f"Arbeitsbaum {tree} ist nicht sauber")
        out_dir.parent.mkdir(parents=True, exist_ok=True)
        args = SimpleNamespace(
            file=row["file"], prompt=REPO_ROOT / "prompts" / f"{row['prompt']}.md",
            catalog_block=runner.CATALOG_BLOCK, runs_dir=STUDY_DIR, dry_run=dry_run,
            target=row["app"], build=app["build"], build_env=env["build_env"],
            java_info=env["java_info"], out_dir=out_dir, run_id=row["run_id"],
            build_lock=build_lock,
            extra={"plan": {c: row[c] for c in PLAN_COLUMNS}, "attempt": attempt})
        return runner.run_attempt(args, env["cfg"], app["logging_api"], retry_of)
    return execute


def design_differences() -> str:
    """Abweichungen des Arbeitsstands vom Tag design-v1 in den festgeschriebenen Pfaden."""
    tag = subprocess.run(["git", "-C", str(REPO_ROOT), "rev-parse", "--verify", "--quiet",
                          f"{DESIGN_TAG}^{{commit}}"], capture_output=True, text=True)
    if tag.returncode != 0:
        return f"Tag {DESIGN_TAG} fehlt"
    diff = subprocess.run(["git", "-C", str(REPO_ROOT), "diff", "--name-only", DESIGN_TAG, "--",
                           *DESIGN_PATHS], capture_output=True, text=True)
    return diff.stdout.strip()


# --------------------------------------------------------------------------
# Befehle
# --------------------------------------------------------------------------

def cmd_plan(args) -> int:
    text = plan_text(build_plan(study_models()))
    if PLAN_FILE.exists():
        same = PLAN_FILE.read_text(encoding="utf-8") == text
        print("Plan vorhanden und unverändert." if same
              else "Plan vorhanden und weicht ab; nicht überschrieben.")
        return 0 if same else 1
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    PLAN_FILE.write_text(text, encoding="utf-8", newline="\n")
    print(f"geschrieben: {PLAN_FILE} ({text.count(chr(10)) - 1} Läufe)")
    return 0


def cmd_worktrees(args) -> int:
    """Legt je Modell und Anwendung einen Arbeitsbaum an (detached auf dem
    festgelegten Stand) und baut ihn einmal warm mit JDK 11."""
    build_env, java_info = runner.java_environment(runner.BUILDS_FILE)
    print(java_info["java_version"].splitlines()[0])
    for app in FILES:
        build = runner.load_build_config(runner.BUILDS_FILE, runner.TARGETS_FILE, app)
        for model in study_models():
            tree = study_worktree(app, model)
            if not tree.exists():
                runner.git(build["worktree"], "worktree", "add", "--detach", str(tree), build["sha"])
            head = runner.git(tree, "rev-parse", "HEAD").strip()
            if head != build["sha"] or not runner.tree_clean(tree):
                print(f"FEHLER  {tree}: Stand {head}, sauber={runner.tree_clean(tree)}")
                return 1
            LOCK_DIR.mkdir(parents=True, exist_ok=True)
            marker = LOCK_DIR / f"warm-{tree.name}"      # außerhalb des Baums
            if marker.exists():
                print(f"{tree}: bereits warm gebaut")
                continue
            t0 = time.monotonic()
            with build_lock():
                proc = subprocess.run(WARM_BUILD[app], cwd=tree, env=build_env,
                                      capture_output=True, text=True)
            tests = runner.parse_surefire(proc.stdout)
            ok = proc.returncode == 0 and tests["tests_failures"] == 0 and tests["tests_errors"] == 0
            print(f"{tree}: rc={proc.returncode}, {tests['tests_run']} Tests, "
                  f"{time.monotonic() - t0:.0f} s, sauber={runner.tree_clean(tree)}")
            if not ok or not runner.tree_clean(tree):
                print(proc.stdout[-2000:])
                return 1
            marker.write_text(java_info["java_version"] + "\n", encoding="utf-8")
    return 0


def cmd_check(args) -> int:
    """Trockenlauf des Plans für ein Modell: keine Aufrufe."""
    errors = []
    plan = load_plan()
    errors += check_plan(plan, study_models())
    rows = [r for r in plan if r["model"] == args.model]
    if len(rows) != 84:
        errors.append(f"{len(rows)} Läufe statt 84")
    env = None
    try:
        env = prepare(args.model)
    except ValueError as e:
        errors.append(str(e))
    rendered = 0
    if env is not None:
        block = runner.load_catalog_block(runner.CATALOG_BLOCK)
        for row in rows:
            app = env["apps"][row["app"]]
            path = app["build"]["worktree"] / row["file"]
            if not path.is_file():
                errors.append(f"Datei fehlt: {path}")
                continue
            template = (REPO_ROOT / "prompts" / f"{row['prompt']}.md").read_text(encoding="utf-8")
            text = runner.render_prompt(
                template, logging_api=app["logging_api"], file_path=row["file"],
                source=path.read_text(encoding="utf-8"),
                catalog_block=block if "{catalog_block}" in template else None)
            rendered += bool(text)
        for app, a in env["apps"].items():
            if not runner.tree_clean(a["build"]["worktree"]):
                errors.append(f"Arbeitsbaum nicht sauber: {a['build']['worktree']}")
    by_rep = {rep: sum(1 for r in rows if r["repetition"] == rep) for rep in REPETITIONS}
    files = {app: len({r["file"] for r in rows if r["app"] == app}) for app in FILES}
    done = sum(1 for r in rows if valid_result(STUDY_DIR / r["run_id"]))
    print(f"{args.model}: {len(rows)} Läufe, je Wiederholung {by_rep}, Dateien {files}, "
          f"eindeutige Lauf-IDs {len({r['run_id'] for r in rows})}, Prompts erzeugt {rendered}, "
          f"bereits fertig {done}")
    if env is not None:
        print(f"  Zugangsweg {env['cfg']['access']}, Kennung {env['cfg']['model']}, "
              f"Anbieter {env['cfg']['provider']}, Parameter {env['cfg']['params']}")
        print(f"  {env['java_info']['java_version'].splitlines()[0]}")
        for app, a in env["apps"].items():
            print(f"  {app}: {a['build']['worktree']} @ {a['build']['sha'][:8]}, "
                  f"{' '.join(a['build']['command'])}, Zeitlimit {a['build']['timeout_s']} s")
    for e in errors:
        print("FEHLER  ", e)
    print("Trockenlauf in Ordnung." if not errors else f"{len(errors)} Fehler")
    return 1 if errors else 0


def cmd_run(args) -> int:
    model = args.model
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    halt_file = LOG_DIR / f"{model}.halt"
    with file_lock(f"study-{model}.lock", blocking=False) as held:
        if held is None:
            print(f"{model}: läuft bereits")
            return 0
        halt_file.unlink(missing_ok=True)
        code, message = 3, None
        try:
            diff = design_differences()
            if diff:
                raise RuntimeError(f"Stand weicht von {DESIGN_TAG} ab: {diff}")
            rows = [r for r in load_plan() if r["model"] == model]
            code, message = campaign(model, rows, make_execute(prepare(model)), STUDY_DIR)
        except KeyboardInterrupt:
            message = "von Hand abgebrochen"
        except BaseException as e:           # unerwartet: anhalten und melden
            message = f"unerwarteter Fehler: {type(e).__name__}: {e}"
            traceback.print_exc()
        if message:
            stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            halt_file.write_text(f"{stamp} {model} angehalten: {message}\n", encoding="utf-8")
            print(f"ANGEHALTEN {model}: {message}", flush=True)
        else:
            print(f"{model}: Plan abgearbeitet", flush=True)
        return code


def cmd_weiter(args) -> int:
    """Startet alle Modelle, die nicht laufen, und die Fortschrittsanzeige."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    py, script = sys.executable, str(Path(__file__).resolve())

    def spawn(name: str, *cmd: str) -> None:
        with (LOG_DIR / f"{name}.log").open("a", encoding="utf-8") as log:
            subprocess.Popen([py, script, *cmd], stdout=log, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, start_new_session=True, cwd=REPO_ROOT)
    for model in study_models():
        if is_running(model):
            print(f"{model}: läuft bereits")
        else:
            spawn(model, "run", "--model", model)
            print(f"{model}: gestartet")
    with file_lock("study-progress.lock", blocking=False) as held:
        running = held is None
    if not running:
        spawn("progress", "progress", "--loop", "600")
    return 0


# --------------------------------------------------------------------------
# Fortschritt
# --------------------------------------------------------------------------

def _fmt_hours(seconds: float | None) -> str:
    if seconds is None:
        return "noch keine Angabe"
    return f"{int(seconds // 3600)} h {int(seconds % 3600 // 60):02d} min"


def model_progress(model: str, rows: list[dict], study_dir: Path, price: dict | None) -> dict:
    done, aborts, results = 0, 0, []
    for r in rows:
        d = study_dir / r["run_id"]
        aborts += len(abort_dirs(d))
        if valid_result(d):
            done += 1
            results.append((r, json.loads((d / "result.json").read_text(encoding="utf-8"))))
    # Restzeit: mittlere Dauer fertiger Läufe je Anwendung mal offene Läufe
    mean = {}
    for app in FILES:
        secs = [res["total_seconds"] for row, res in results
                if row["app"] == app and res.get("total_seconds")]
        if secs:
            mean[app] = sum(secs) / len(secs)
    overall = sum(mean.values()) / len(mean) if mean else None
    remaining = None
    if overall is not None:
        remaining = sum(mean.get(r["app"], overall) for r in rows
                        if not valid_result(study_dir / r["run_id"]))
    cost = [res["cost"] for _, res in results if res.get("cost") is not None]
    computed = None
    if not cost and price and results:
        computed = sum((res.get("input_tokens") or 0) * price["input"]
                       + (res.get("output_tokens") or 0) * price["output"]
                       for _, res in results) / 1e6
    count = lambda pred: sum(1 for _, res in results if pred(res))   # noqa: E731
    return {
        "model": model, "total": len(rows), "done": done, "open": len(rows) - done,
        "aborts": aborts, "remaining_s": remaining,
        "cost": sum(cost) if cost else None, "cost_computed": computed,
        "truncated": count(lambda r: r.get("truncated")),
        "no_block": count(lambda r: not r.get("extract_ok") and not r.get("truncated")),
        "no_compile": count(lambda r: r.get("compile_ok") is False),
        "tests_red": count(lambda r: r.get("compile_ok") and r.get("tests_ok") is False),
        "timeout": count(lambda r: r.get("build_timeout")),
    }


def progress_text(now: dt.datetime | None = None) -> str:
    now = now or dt.datetime.now(dt.timezone.utc)
    plan = load_plan()
    doc = yaml.safe_load(runner.MODELS_FILE.read_text(encoding="utf-8"))["models"]
    lines = ["# Studie: Fortschritt", "",
             f"Stand {now.isoformat(timespec='seconds')} (UTC). Nur Zählungen, keine Bewertung.", "",
             "| Modell | Zustand | fertig | offen | Abbrüche (abgelegt) | Kosten USD | geschätzte Restzeit |",
             "|---|---|---|---|---|---|---|"]
    details = []
    for model in study_models():
        rows = [r for r in plan if r["model"] == model]
        p = model_progress(model, rows, STUDY_DIR,
                           (doc[model].get("info") or {}).get("price_usd_per_mtok"))
        halt = LOG_DIR / f"{model}.halt"
        if is_running(model):
            state = "läuft"
        elif p["open"] == 0:
            state = "fertig"
        elif halt.exists():
            state = "angehalten"
        else:
            state = "steht"
        if p["cost"] is not None:
            cost = f"{p['cost']:.2f} (laut Anbieter)"
        elif p["cost_computed"] is not None:
            cost = f"nicht angegeben; rechnerisch {p['cost_computed']:.2f}"
        else:
            cost = "–"
        rest = "–" if p["open"] == 0 else _fmt_hours(p["remaining_s"])
        lines.append(f"| {model} | {state} | {p['done']} / {p['total']} | {p['open']} | "
                     f"{p['aborts']} | {cost} | {rest} |")
        details.append(f"- {model}: abgeschnitten {p['truncated']}, kein Codeblock {p['no_block']}, "
                       f"kompiliert nicht {p['no_compile']}, Tests rot {p['tests_red']}, "
                       f"Zeitlimit beim Bau {p['timeout']}")
        if halt.exists() and state != "läuft":
            details.append(f"  - Meldung: {halt.read_text(encoding='utf-8').strip()}")
    lines += ["", "Ergebnisse der fertigen Läufe (Modellfehler zählen als Ergebnis):", "", *details, "",
              "Die Restzeit rechnet je Modell mit der mittleren Dauer seiner fertigen Läufe je "
              "Anwendung. Fortsetzen nach einer Unterbrechung: `python pipeline/study.py weiter`.", ""]
    return "\n".join(lines)


def cmd_progress(args) -> int:
    def write() -> None:
        PROGRESS_FILE.write_text(progress_text(), encoding="utf-8", newline="\n")
    if not args.loop:
        write()
        print(PROGRESS_FILE.read_text(encoding="utf-8"))
        return 0
    with file_lock("study-progress.lock", blocking=False) as held:
        if held is None:
            return 0
        idle = 0
        while True:
            write()
            # erst beenden, wenn zweimal hintereinander kein Modell läuft
            idle = 0 if any(is_running(m) for m in study_models()) else idle + 1
            if idle >= 2:
                return 0
            time.sleep(args.loop if idle == 0 else 30)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan").set_defaults(fn=cmd_plan)
    sub.add_parser("worktrees").set_defaults(fn=cmd_worktrees)
    for name, fn in (("check", cmd_check), ("run", cmd_run)):
        p = sub.add_parser(name)
        p.add_argument("--model", required=True)
        p.set_defaults(fn=fn)
    sub.add_parser("weiter").set_defaults(fn=cmd_weiter)
    p = sub.add_parser("progress")
    p.add_argument("--loop", type=int, metavar="SEKUNDEN")
    p.set_defaults(fn=cmd_progress)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
