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


def test_fehler_im_datenstrom():
    a = normalize_openrouter(assemble_stream(_sse(
        {"id": "gen-3", "error": {"code": 502, "message": "kaputt"},
         "choices": [{"delta": {"content": ""}, "finish_reason": "error"}]})))
    assert a["api_error"] == {"code": 502, "message": "kaputt"}


# ---- Platzhalter {logging_api} -------------------------------------------

def test_platzhalter_wird_ersetzt():
    assert render_prompt("Nutze {logging_api}.\nNur {logging_api}.\n", "SLF4J") == \
        "Nutze SLF4J.\nNur SLF4J.\n"


def test_prompt_ohne_platzhalter_bleibt_unveraendert():
    text = runner.DEFAULT_PROMPT.read_text(encoding="utf-8")
    assert render_prompt(text, "SLF4J") == text
    assert render_prompt("Code: {x} und {}", "SLF4J") == "Code: {x} und {}"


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
