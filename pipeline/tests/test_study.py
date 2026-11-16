"""Tests für Laufplan, Wiederaufnahme und Fehlerbehandlung der Studie (ohne Modellaufruf)."""
import csv
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import runner  # noqa: E402
import study  # noqa: E402

MODELS = ["claude-opus-5-5", "gpt-6.1-sol", "qwen3.8-27b"]


# ---- Plan ------------------------------------------------------------------

def test_modelle_der_studie_ohne_reserve():
    assert study.study_models() == MODELS


def test_plan_in_zahlen():
    rows = study.build_plan(MODELS)
    assert len(rows) == 252 and len({r["run_id"] for r in rows}) == 252
    for model in MODELS:
        mine = [r for r in rows if r["model"] == model]
        assert len(mine) == 84
        assert [r["repetition"] for r in mine] == [1] * 28 + [2] * 28 + [3] * 28
        for rep in (1, 2, 3):                    # je Wiederholung ein vollständiger Satz
            block = [r for r in mine if r["repetition"] == rep]
            assert {(r["file"], r["prompt"]) for r in block} == \
                {(f, p) for files in study.FILES.values() for f in files for p in ("p1", "p2")}
    assert {a: len(f) for a, f in study.FILES.items()} == {"teedy": 7, "roller": 7}


def test_lauf_id_ist_fest():
    row = study.build_plan(MODELS)[0]
    assert row == {"run_id": "teedy-UserResource-claude-opus-5-5-p1-r1", "app": "teedy",
                   "file": "docs-web/src/main/java/com/sismics/docs/rest/resource/UserResource.java",
                   "model": "claude-opus-5-5", "prompt": "p1", "repetition": 1}


def test_plan_im_repo_ist_der_erzeugte_plan():
    assert study.PLAN_FILE.read_text(encoding="utf-8") == study.plan_text(study.build_plan(MODELS))
    assert study.check_plan(study.load_plan(), MODELS) == []


def test_pfade_stammen_aus_der_kandidatenliste():
    for app, files in study.FILES.items():
        path = runner.REPO_ROOT / "annotations" / f"candidates_{app}_files.csv"
        with path.open(encoding="utf-8") as fh:
            rows = {r["datei"]: r for r in csv.DictReader(l for l in fh if not l.startswith("#"))}
        for f in files:
            assert f in rows and rows[f]["schicht"] in {"resource", "action", "servlet", "filter"}


def test_plan_mit_dublette_oder_anderer_reihenfolge_faellt_auf():
    rows = study.build_plan(MODELS)
    assert study.check_plan(rows + [rows[0]], MODELS)
    assert study.check_plan(list(reversed(rows)), MODELS)
    assert study.check_plan(rows[:-1], MODELS)


# ---- Wiederaufnahme und Fehlerbehandlung -----------------------------------

ROWS = [{"run_id": f"lauf-{i}", "app": "teedy", "file": "a/A.java", "model": "m",
         "prompt": "p1", "repetition": 1} for i in (1, 2, 3)]


def fake_execute(statuses, calls):
    """statuses: Lauf-ID -> Liste der Ergebnisse je Versuch."""
    def execute(row, out_dir, retry_of, attempt):
        status = statuses[row["run_id"]].pop(0)
        calls.append((row["run_id"], retry_of, attempt))
        out_dir.mkdir(parents=True)
        code = None
        if isinstance(status, tuple):
            status, code = status
        result = {"run_id": row["run_id"], "run_status": status, "error": "x",
                  "error_status": code}
        (out_dir / "result.json").write_text(json.dumps(result), encoding="utf-8")
        (out_dir / "diff.patch").write_text("", encoding="utf-8")
        return result
    return execute


def run(tmp_path, statuses, rows=ROWS):
    calls, waits = [], []
    code, message = study.campaign("m", rows, fake_execute(statuses, calls), tmp_path,
                                   sleep=waits.append, log=lambda *a: None)
    return code, message, calls, waits


def test_alle_laeufe_fertig(tmp_path):
    code, message, calls, _ = run(tmp_path, {r["run_id"]: ["ok"] for r in ROWS})
    assert (code, message) == (0, None) and [c[0] for c in calls] == ["lauf-1", "lauf-2", "lauf-3"]
    for r in ROWS:
        d = tmp_path / r["run_id"]
        assert study.valid_result(d) and (d / "diff.patch").exists()
        assert not (d / study.RUNNING).exists()


def test_fertige_laeufe_werden_uebersprungen(tmp_path):
    run(tmp_path, {"lauf-1": ["ok"], "lauf-2": ["ok"], "lauf-3": ["ok"]})
    code, _, calls, _ = run(tmp_path, {r["run_id"]: [] for r in ROWS})
    assert code == 0 and calls == []


def test_infrastrukturfehler_bleibt_mit_eigenem_eintrag(tmp_path):
    code, _, calls, waits = run(tmp_path, {"lauf-1": [("infrastructure_error", 503), "ok"],
                                           "lauf-2": ["ok"], "lauf-3": ["ok"]})
    assert code == 0
    assert calls[:2] == [("lauf-1", None, 1), ("lauf-1", "lauf-1/abbruch-1", 2)]
    d = tmp_path / "lauf-1"
    aborted = json.loads((d / "abbruch-1" / "result.json").read_text(encoding="utf-8"))
    assert aborted["run_status"] == "infrastructure_error" and study.valid_result(d)
    assert waits == [10]


def test_wartezeit_bei_429_waechst(tmp_path):
    _, _, _, waits = run(tmp_path, {"lauf-1": [("infrastructure_error", 429)] * 2 + ["ok"],
                                    "lauf-2": ["ok"], "lauf-3": ["ok"]})
    assert waits == [60, 180]


def test_drei_fehlversuche_halten_an(tmp_path):
    code, message, calls, _ = run(tmp_path, {"lauf-1": ["infrastructure_error"] * 3,
                                             "lauf-2": ["ok"], "lauf-3": ["ok"]})
    assert code == 3 and "lauf-1" in message and len(calls) == 3
    assert [p.name for p in study.abort_dirs(tmp_path / "lauf-1")] == \
        ["abbruch-1", "abbruch-2", "abbruch-3"]
    assert not (tmp_path / "lauf-2").exists()
    # „weiter“ versucht denselben Lauf erneut und zählt die Versuche neu
    code, _, calls, _ = run(tmp_path, {"lauf-1": ["ok"], "lauf-2": ["ok"], "lauf-3": ["ok"]})
    assert code == 0 and calls[0] == ("lauf-1", "lauf-1/abbruch-3", 4)


@pytest.mark.parametrize("status", ["halt_error", "request_error"])
def test_401_402_403_halten_an_ohne_gescheiterten_lauf(tmp_path, status):
    code, message, calls, _ = run(tmp_path, {"lauf-1": ["ok"], "lauf-2": [status],
                                             "lauf-3": ["ok"]})
    assert code == 3 and "lauf-2" in message and len(calls) == 2
    assert study.valid_result(tmp_path / "lauf-1")
    assert not (tmp_path / "lauf-2").exists() and not (tmp_path / "lauf-3").exists()


def test_unterbrochener_lauf_wird_abgelegt_und_neu_gestartet(tmp_path):
    running = tmp_path / "lauf-2" / study.RUNNING
    running.mkdir(parents=True)
    (running / "request.json").write_text("{}", encoding="utf-8")
    code, _, calls, _ = run(tmp_path, {r["run_id"]: ["ok"] for r in ROWS})
    assert code == 0 and ("lauf-2", "lauf-2/abbruch-1", 2) in calls
    aborted = json.loads((tmp_path / "lauf-2" / "abbruch-1" / "result.json").read_text("utf-8"))
    assert aborted["run_status"] == "infrastructure_error" and aborted["interrupted"] is True
    assert (tmp_path / "lauf-2" / "abbruch-1" / "request.json").exists()
    assert study.valid_result(tmp_path / "lauf-2")


def test_ungueltiges_ergebnis_zaehlt_nicht(tmp_path):
    d = tmp_path / "lauf-1"
    d.mkdir()
    assert not study.valid_result(d)
    (d / "result.json").write_text("{kaputt", encoding="utf-8")
    assert not study.valid_result(d)
    (d / "result.json").write_text(json.dumps({"run_id": "anders", "run_status": "ok"}), "utf-8")
    assert not study.valid_result(d)
    (d / "result.json").write_text(json.dumps({"run_id": "lauf-1",
                                               "run_status": "infrastructure_error"}), "utf-8")
    assert not study.valid_result(d)


# ---- Fortschritt -------------------------------------------------------------

def test_fortschritt_zaehlt(tmp_path):
    run(tmp_path, {"lauf-1": ["infrastructure_error", "ok"], "lauf-2": ["halt_error"],
                   "lauf-3": ["ok"]})
    p = study.model_progress("m", ROWS, tmp_path, None)
    assert (p["total"], p["done"], p["open"], p["aborts"]) == (3, 1, 2, 1)


def test_festgeschriebene_pfade_gibt_es():
    for path in study.DESIGN_PATHS:
        assert (runner.REPO_ROOT / path).exists(), path
