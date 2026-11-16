"""Tests für Zugangsweg, Anfrage und Platzhalter im Prompt (ohne Modellaufruf)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import runner  # noqa: E402
from runner import (assemble_stream, build_request, load_logging_api,  # noqa: E402
                    load_model_config, normalize_openrouter, render_prompt,
                    validate_model_config)

MODELS = """\
default: claude
models:
  claude:
    access: anthropic
    model: claude-opus-5-5
    params:
      max_tokens: 128000
      output_config: {effort: medium}
  geschlossen:
    access: openrouter
    model: hersteller/modell-a
    provider: hersteller
    params:
      max_tokens: 64000
  offen:
    access: openrouter
    model: hersteller/modell-b
    provider: anbieter/fp8
    open_weights: true
    quantization: fp8
    params:
      max_tokens: 64000
      temperature: 0.2
"""


@pytest.fixture
def models_file(tmp_path):
    f = tmp_path / "models.yaml"
    f.write_text(MODELS, encoding="utf-8")
    return f


# ---- Auswahl des Zugangswegs ---------------------------------------------

def test_default_ist_anthropic(models_file):
    cfg = load_model_config(models_file)
    assert cfg["name"] == "claude" and cfg["access"] == "anthropic"
    assert cfg["provider"] is None and cfg["quantization"] is None


def test_auswahl_openrouter(models_file):
    cfg = load_model_config(models_file, "geschlossen")
    assert cfg["access"] == "openrouter" and cfg["provider"] == "hersteller"


def test_unbekanntes_modell(models_file):
    with pytest.raises(ValueError, match="fehlt"):
        load_model_config(models_file, "gibt-es-nicht")


def test_unbekannter_zugangsweg():
    with pytest.raises(ValueError, match="access"):
        validate_model_config("x", {"access": "direkt", "model": "m"})


def test_call_model_waehlt_zugangsweg(models_file, monkeypatch):
    called = []
    monkeypatch.setattr(runner, "call_anthropic",
                        lambda req: (called.append("anthropic") or {"content": []}, 0.0, "req_1"))
    monkeypatch.setattr(runner, "call_openrouter",
                        lambda req: (called.append("openrouter") or assemble_stream([]), 0.0, ""))
    for name in ("claude", "geschlossen", "offen"):
        cfg = load_model_config(models_file, name)
        runner.call_model(cfg, build_request(cfg, "hallo"), None)
    assert called == ["anthropic", "openrouter", "openrouter"]


def test_modelldatei_im_repo_ist_gueltig():
    import yaml
    doc = yaml.safe_load(runner.MODELS_FILE.read_text(encoding="utf-8"))
    cfgs = {n: load_model_config(runner.MODELS_FILE, n) for n in doc["models"]}
    assert load_model_config(runner.MODELS_FILE)["name"] == "claude-opus-5-5"
    aktiv = {n: c for n, c in cfgs.items() if not c["reserve"]}
    assert {c["model"]: (c["access"], c["provider"], c["quantization"]) for c in aktiv.values()} == {
        "claude-opus-5-5": ("anthropic", None, None),
        "openai/gpt-6.1-sol": ("openrouter", "openai", None),
        "qwen/qwen3.8-27b": ("openrouter", "deepinfra/bf16", "bf16"),
    }
    for c in aktiv.values():                    # gemeinsame Obergrenze, sonst Standard
        expected = {"max_tokens": 64000}
        if c["access"] == "anthropic":
            expected["output_config"] = {"effort": "medium"}
        assert c["params"] == expected
    reserve = [c for c in cfgs.values() if c["reserve"]]
    assert [(c["model"], c["provider"]) for c in reserve] == [
        ("deepseek/deepseek-v4-pro-0813", "deepseek")]
    for c in cfgs.values():                     # Standard des Anbieters
        assert "temperature" not in c["params"] and "seed" not in c["params"]
        req = build_request(c, "x")
        if c["access"] == "openrouter":
            assert len(req["provider"]["order"]) == 1
            assert req["provider"]["allow_fallbacks"] is False
            assert req["provider"]["require_parameters"] is True
        for key in ("price_usd_per_mtok", "max_output_tokens", "retrieved"):
            assert key in doc["models"][c["name"]]["info"]


def test_reserve_wird_nicht_verwendet(monkeypatch, tmp_path):
    f = tmp_path / "models.yaml"
    f.write_text("models:\n  r:\n    access: openrouter\n    model: a/b\n"
                 "    provider: a\n    reserve: true\n", encoding="utf-8")
    assert load_model_config(f, "r")["reserve"] is True
    monkeypatch.setattr(sys, "argv", ["runner.py", "--ping", "--model", "r",
                                      "--models-file", str(f)])
    monkeypatch.setattr(runner, "call_model", lambda *a: pytest.fail("Modell aufgerufen"))
    with pytest.raises(SystemExit, match="reserve"):
        runner.main()


# ---- Anfrage ---------------------------------------------------------------

def test_anfrage_anthropic_ohne_provider_und_temperature(models_file):
    cfg = load_model_config(models_file, "claude")
    req = build_request(cfg, "hallo")
    assert req == {"model": "claude-opus-5-5", "max_tokens": 128000,
                   "output_config": {"effort": "medium"},
                   "messages": [{"role": "user", "content": "hallo"}]}


def test_anfrage_openrouter_legt_einen_anbieter_fest(models_file):
    req = build_request(load_model_config(models_file, "geschlossen"), "hallo")
    assert req["provider"] == {"order": ["hersteller"], "allow_fallbacks": False,
                               "require_parameters": True}
    assert req["model"] == "hersteller/modell-a" and req["stream"] is True
    assert "temperature" not in req


def test_anfrage_offene_gewichte_mit_fester_quantisierung(models_file):
    req = build_request(load_model_config(models_file, "offen"), "hallo")
    assert req["provider"] == {"order": ["anbieter/fp8"], "allow_fallbacks": False,
                               "require_parameters": True, "quantizations": ["fp8"]}


def test_temperature_nur_wenn_vorgegeben(models_file):
    assert build_request(load_model_config(models_file, "offen"), "x")["temperature"] == 0.2
    for name in ("claude", "geschlossen"):
        assert "temperature" not in build_request(load_model_config(models_file, name), "x")


@pytest.mark.parametrize("entry, text", [
    ({"access": "openrouter", "model": "a/b"}, "provider"),
    ({"access": "openrouter", "model": "a/b", "provider": ["a", "b"]}, "provider"),
    ({"access": "openrouter", "model": "a/b", "provider": "a", "open_weights": True}, "quantization"),
    ({"access": "openrouter", "model": "a/b", "provider": "a", "quantization": ["fp8", "fp4"]}, "quantization"),
    ({"access": "anthropic", "model": "m", "provider": "a"}, "openrouter"),
    ({"access": "openrouter", "model": "a/b", "provider": "a",
      "params": {"provider": {"allow_fallbacks": True}}}, "params"),
    ({"access": "openrouter", "provider": "a"}, "model"),
])
def test_ungueltige_eintraege(entry, text):
    with pytest.raises(ValueError, match=text):
        validate_model_config("x", entry)


# ---- Antwort von OpenRouter ----------------------------------------------

def _sse(*chunks):
    lines = [": OPENROUTER PROCESSING\n", "\n"]
    for c in chunks:
        lines += ["data: " + json.dumps(c) + "\n", "\n"]
    return lines + ["data: [DONE]\n"]


def test_antwort_mit_anbieter():
    resp = assemble_stream(_sse(
        {"id": "gen-1", "model": "a/b-2026", "provider": "Anbieter", "service_tier": "default",
         "choices": [{"delta": {"content": "Hal"}}]},
        {"id": "gen-1", "choices": [{"delta": {"content": "lo", "reasoning": "r"}}]},
        {"id": "gen-1", "choices": [{"delta": {}, "finish_reason": "stop",
                                     "native_finish_reason": "end"}],
         "usage": {"prompt_tokens": 7, "completion_tokens": 5,
                   "completion_tokens_details": {"reasoning_tokens": 3}}}))
    a = normalize_openrouter(resp)
    assert a["text"] == "Hallo" and resp["reasoning"] == "r" and resp["chunks"] == 3
    assert a["model_returned"] == "a/b-2026" and a["served_provider"] == "Anbieter"
    assert a["served_service_tier"] == "default"
    assert a["request_id"] == "gen-1" and a["stop_reason"] == "stop" and not a["truncated"]
    assert (a["input_tokens"], a["output_tokens"], a["reasoning_tokens"]) == (7, 5, 3)


def test_antwort_ohne_anbieter_und_abgeschnitten():
    a = normalize_openrouter(assemble_stream(_sse(
        {"id": "gen-2", "model": "a/b", "choices": [{"delta": {"content": "x"},
                                                     "finish_reason": "length"}]})))
    assert a["served_provider"] == "nicht angegeben"
    assert a["served_service_tier"] == "nicht angegeben"
    assert a["truncated"] and a["input_tokens"] is None


@pytest.mark.parametrize("status, kind", [
    (500, "infrastructure"), (502, "infrastructure"), (529, "infrastructure"),
    (408, "infrastructure"), (None, "infrastructure"), ("503", "infrastructure"),
    (429, "infrastructure"), (401, "halt"), (402, "halt"), (403, "halt"),
    (400, "request"), (404, "request"), (422, "request"),
])
def test_einordnung_von_fehlern(status, kind):
    assert runner.failure_kind(status) == kind


def test_datenstrom_ohne_abschluss():
    resp = assemble_stream(_sse({"id": "g", "choices": [{"delta": {"content": "x"}}]})[:-1])
    assert resp["done"] is False and resp["finish_reason"] is None
    assert assemble_stream(_sse({"id": "g", "choices": [{"delta": {}}]}))["done"] is True


# ---- JDK -------------------------------------------------------------------

JAVA11 = 'openjdk version "11.0.33" 2026-10-20\nOpenJDK Runtime Environment (build 11.0.33+9)'
JAVA21 = 'openjdk version "21.0.13.0.3" 2026-10-24'
MVN11 = "Apache Maven 3.8.7\nMaven home: /usr/share/maven\nJava version: 11.0.33, vendor: Ubuntu"
MVN21 = "Apache Maven 3.8.7\nJava version: 21.0.13.0.3, vendor: Ubuntu"


def test_java_hauptversion():
    assert runner.java_major(JAVA11) == 11 and runner.java_major(MVN11) == 11
    assert runner.java_major(JAVA21) == 21 and runner.java_major(MVN21) == 21
    assert runner.java_major("command not found") is None


def test_falsche_java_version_bricht_ab():
    runner.check_java_major(JAVA11, MVN11, 11)
    for java_out, mvn_out in ((JAVA21, MVN21), (JAVA11, MVN21), (JAVA21, MVN11), ("", MVN11)):
        with pytest.raises(ValueError, match="kein Modellaufruf"):
            runner.check_java_major(java_out, mvn_out, 11)


def test_falsches_jdk_vor_dem_modellaufruf(monkeypatch, tmp_path):
    def falsch(path):
        raise ValueError("java -version meldet Java 21, verlangt ist 11; kein Modellaufruf")
    monkeypatch.setattr(runner, "java_environment", falsch)
    monkeypatch.setattr(runner, "run_attempt", lambda *a: pytest.fail("Lauf gestartet"))
    monkeypatch.setattr(sys, "argv", _args(tmp_path))
    with pytest.raises(SystemExit, match="kein Modellaufruf"):
        runner.main()


def test_bau_je_anwendung():
    teedy = runner.load_build_config(runner.BUILDS_FILE, runner.TARGETS_FILE, "teedy")
    roller = runner.load_build_config(runner.BUILDS_FILE, runner.TARGETS_FILE, "roller")
    assert teedy["sha"].startswith("59597e96") and roller["sha"].startswith("395cfa30")
    assert teedy["timeout_s"] == 600 and roller["timeout_s"] == 300
    assert "-Dtest" not in " ".join(teedy["command"] + roller["command"])   # alle Tests
    assert roller["command"][-2:] == ["-pl", "app"]
    with pytest.raises(ValueError, match="fehlt"):
        runner.load_build_config(runner.BUILDS_FILE, runner.TARGETS_FILE, "unbekannt")


def test_tests_ueber_alle_module_summiert():
    log = ("[INFO] Tests run: 4, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 7.4 sec\n"
           "[INFO] Tests run: 16, Failures: 0, Errors: 0, Skipped: 0\n"
           "[INFO] Tests run: 1, Failures: 0, Errors: 0, Skipped: 0\n"
           "[INFO] Tests run: 3, Failures: 0, Errors: 0, Skipped: 0, Time elapsed: 0.05 s -- in a.UserTest\n"
           "[ERROR] Tests run: 40, Failures: 1, Errors: 2, Skipped: 3\n")
    assert runner.parse_surefire(log) == {"tests_run": 57, "tests_failures": 1,
                                          "tests_errors": 2, "tests_skipped": 3}
    assert runner.parse_surefire("BUILD FAILURE")["tests_run"] is None


def test_builds_yaml_verlangt_jdk_11():
    import yaml
    java = yaml.safe_load(runner.BUILDS_FILE.read_text(encoding="utf-8"))["java"]
    assert java["major"] == 11 and "java-11" in java["home"]


def _args(tmp_path, *extra):
    return ["runner.py", "a/A.java", "--runs-dir", str(tmp_path), *extra]


def _fake_attempts(monkeypatch, statuses):
    calls = []

    def fake(args, cfg, logging_api, retry_of):
        status = statuses[len(calls)]
        run_id = f"lauf-{len(calls) + 1}"
        calls.append(retry_of)
        return {"run_id": run_id, "run_status": status, "error": "x", "tree_clean_after": True}
    monkeypatch.setattr(runner, "run_attempt", fake)
    monkeypatch.setattr(runner, "java_environment", lambda path: ({}, {}))
    monkeypatch.setattr(runner.time, "sleep", lambda s: None)
    return calls


def test_infrastrukturfehler_wird_einmal_wiederholt(monkeypatch, tmp_path):
    calls = _fake_attempts(monkeypatch, ["infrastructure_error", "ok"])
    monkeypatch.setattr(sys, "argv", _args(tmp_path))
    assert runner.main() == 0
    assert calls == [None, "lauf-1"]            # die Wiederholung nennt den Abbruch


def test_hoechstens_drei_versuche(monkeypatch, tmp_path):
    calls = _fake_attempts(monkeypatch, ["infrastructure_error"] * 5)
    monkeypatch.setattr(sys, "argv", _args(tmp_path))
    assert runner.main() == 2
    assert calls == [None, "lauf-1", "lauf-2"]


def test_wartezeit_waechst_bei_429():
    assert [runner.retry_wait(a, 429) for a in (1, 2, 3)] == [60, 180, 300]
    assert [runner.retry_wait(a, 503) for a in (1, 2)] == [10, 20]


def test_ergebnis_und_anfragefehler_werden_nicht_wiederholt(monkeypatch, tmp_path):
    for status, rc in (("ok", 0), ("request_error", 2), ("halt_error", 2)):
        calls = _fake_attempts(monkeypatch, [status, "ok"])
        monkeypatch.setattr(sys, "argv", _args(tmp_path))
        assert runner.main() == rc and len(calls) == 1


def test_nachgeholter_lauf_wird_nicht_erneut_wiederholt(monkeypatch, tmp_path):
    calls = _fake_attempts(monkeypatch, ["infrastructure_error", "ok"])
    monkeypatch.setattr(sys, "argv", _args(tmp_path, "--retry-of", "alt"))
    assert runner.main() == 2 and calls == ["alt"]


def test_fehler_im_datenstrom():
    a = normalize_openrouter(assemble_stream(_sse(
        {"id": "gen-3", "error": {"code": 502, "message": "kaputt"},
         "choices": [{"delta": {"content": ""}, "finish_reason": "error"}]})))
    assert a["api_error"] == {"code": 502, "message": "kaputt"}


# ---- Prompts P1 und P2, Platzhalter ---------------------------------------

PROMPTS = runner.REPO_ROOT / "prompts"
EINSCHUB = """\
Protokolliere dabei mindestens die Ereignisse des folgenden Katalogs, sofern sie
im Code vorkommen, und halte dich an seine Vorgaben zu Ereignistyp, Stufe,
Feldern und nicht zu protokollierenden Daten:

{catalog_block}

"""
SOURCE = 'package a;\n\npublic class A {\n    String s = "{file_path} {x} {}";\n}\n'


def _p(name):
    return (PROMPTS / name).read_text(encoding="utf-8")


def _render(name, **kw):
    args = dict(logging_api="SLF4J", file_path="a/A.java", source=SOURCE,
                catalog_block=runner.load_catalog_block(runner.CATALOG_BLOCK))
    args.update(kw)
    return render_prompt(_p(name), **args)


def test_p2_ohne_einschub_ist_p1():
    p1, p2 = _p("p1.md"), _p("p2.md")
    assert p2.count(EINSCHUB) == 1
    assert p2.replace(EINSCHUB, "") == p1
    absaetze = p2.split("\n\n")
    assert absaetze[2].startswith("Protokolliere dabei") and absaetze[3] == "{catalog_block}"


def test_platzhalter_der_vorlagen():
    assert sorted(set(runner.PLACEHOLDER_RE.findall(_p("p1.md")))) == \
        ["file_path", "logging_api", "source_code"]
    assert sorted(set(runner.PLACEHOLDER_RE.findall(_p("p2.md")))) == \
        ["catalog_block", "file_path", "logging_api", "source_code"]


@pytest.mark.parametrize("name", ["p1.md", "p2.md"])
def test_kein_platzhalter_bleibt_stehen(name):
    text = _render(name, source="package a;\n\npublic class A {\n}\n")
    assert not runner.PLACEHOLDER_RE.search(text)
    for ph in runner.PLACEHOLDERS:
        assert "{%s}" % ph not in text
    assert "ausschließlich SLF4J." in text and "\nDatei: a/A.java\n```java\n" in text


def test_quellcode_im_java_codeblock_und_nicht_erneut_ersetzt():
    text = _render("p1.md")
    assert text.endswith("Datei: a/A.java\n```java\n" + SOURCE + "```\n")
    assert _render("p1.md", source=SOURCE.rstrip("\n")) == text      # fehlender Zeilenumbruch


def test_p2_enthaelt_katalogblock_mit_vier_abschnitten():
    text = _render("p2.md")
    datei = runner.CATALOG_BLOCK.read_text(encoding="utf-8")
    block = runner.strip_catalog_comment(datei)
    assert datei.startswith("<!-- Ereigniskatalog Fassung") and block.startswith("## Ereignistypen\n")
    assert datei.split("\n", 2)[2] == block
    assert "Daten:\n\n" + block + "\nVerwende für das Logging" in text
    assert "<!--" not in text and "SHA-256" not in text and "Ereigniskatalog Fassung" not in text
    for head in runner.CATALOG_HEADINGS:
        assert text.count("\n" + head + "\n") == 1
    kopf = text.split("```java")[0]
    assert _render("p1.md").split("```java")[0] == kopf.replace(
        EINSCHUB.replace("{catalog_block}", block.rstrip("\n")), "")


def test_fehlerfaelle_beim_ersetzen(tmp_path):
    with pytest.raises(ValueError, match="catalog_block"):
        _render("p2.md", catalog_block=None)
    with pytest.raises(ValueError, match="unbekannte Platzhalter"):
        render_prompt("{source_code} {anderes}", logging_api="x", file_path="f", source="s")
    with pytest.raises(ValueError, match="source_code"):
        render_prompt(_p("poc_p1.md"), logging_api="x", file_path="f", source="s")
    f = tmp_path / "block.md"
    f.write_text("<!-- Kopf -->\n\n## Ereignistypen\n\n## Regeln\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Abschnitte fehlen"):
        runner.load_catalog_block(f)
    f.write_text("Kopf\n\n" + "\n\n".join(runner.CATALOG_HEADINGS) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Kommentarzeile"):
        runner.load_catalog_block(f)


def test_poc_prompt_unveraendert():
    import hashlib
    assert hashlib.sha256((PROMPTS / "poc_p1.md").read_bytes()).hexdigest() == \
        "5a23208511a3a254e61a1fe635af8a73b7a3101423cbd8b550eb8f66e002c682"


def test_logging_api_aus_targets_yaml():
    assert load_logging_api(runner.TARGETS_FILE, "teedy") == "SLF4J"
    assert load_logging_api(runner.TARGETS_FILE, "roller") == "Apache Commons Logging"


def test_logging_api_fehlt(tmp_path):
    f = tmp_path / "targets.yaml"
    f.write_text("a:\n  name: A\n", encoding="utf-8")
    with pytest.raises(ValueError, match="logging.api"):
        load_logging_api(f, "a")
    with pytest.raises(ValueError, match="fehlt"):
        load_logging_api(f, "b")
