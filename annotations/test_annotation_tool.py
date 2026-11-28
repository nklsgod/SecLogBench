"""Tests fuer annotation_tool.py:  pytest annotations"""
import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import annotation_tool as at  # noqa: E402

CATALOG = {"meta": {"version": "0.2"},
           "events": [{"id": "authn_login_fail", "derived_from": ["L03"],
                       "operationalized": True},
                      {"id": "authz_fail", "derived_from": ["L04"],
                       "operationalized": True},
                      {"id": "sys_startup", "derived_from": [],
                       "operationalized": False}]}
TARGETS = {"teedy": {"sha": "abc123"}}
SITE = {"site_id": "teedy-001", "event_id": "authn_login_fail",
        "file": "src/Login.java", "method": "Login.post", "line": 42,
        "anchor": "branch_outcome", "symbols": ["authenticate"],
        "position": "after", "conditionality": "conditional",
        "request_available": True, "user_available": True}


def doc(**changes):
    s = copy.deepcopy(SITE)
    s.update(changes)
    return {"meta": {"app": "teedy", "sha": "abc123", "catalog_version": "0.2",
                     "status": "draft"},
            "sites": [s]}


def test_gueltige_stelle_ohne_fehler():
    for value in (True, False):
        errors, warnings = at.check(doc(request_available=value), CATALOG, TARGETS)
        assert errors == [] and warnings == []


def test_request_available_fehlt():
    d = doc()
    del d["sites"][0]["request_available"]
    errors, _ = at.check(d, CATALOG, TARGETS)
    assert any("Pflichtfeld 'request_available' fehlt" in e for e in errors)


@pytest.mark.parametrize("bad", ["ja", 1, "true"])
def test_request_available_kein_bool(bad):
    errors, _ = at.check(doc(request_available=bad), CATALOG, TARGETS)
    assert any("request_available muss true oder false sein" in e for e in errors)


# --- D19 (6) bis (8) ------------------------------------------------------

def test_event_nicht_aufgenommen():
    errors, _ = at.check(doc(event_id="sys_startup"), CATALOG, TARGETS)
    assert any("nicht aufgenommen" in e for e in errors)


@pytest.mark.parametrize("subtype", ["anon", "perm"])
def test_authz_fail_mit_subtype(subtype):
    d = doc(event_id="authz_fail", subtype=subtype,
            user_available=subtype != "anon")
    errors, warnings = at.check(d, CATALOG, TARGETS)
    assert errors == [] and warnings == []


def test_authz_fail_ohne_subtype():
    errors, _ = at.check(doc(event_id="authz_fail"), CATALOG, TARGETS)
    assert any("Pflichtfeld 'subtype' fehlt" in e for e in errors)


def test_subtype_unbekannt():
    errors, _ = at.check(doc(event_id="authz_fail", subtype="admin"),
                         CATALOG, TARGETS)
    assert any("subtype 'admin' unbekannt" in e for e in errors)


def test_subtype_bei_anderem_ereignis():
    errors, _ = at.check(doc(subtype="anon"), CATALOG, TARGETS)
    assert any("subtype nur bei authz_fail" in e for e in errors)


def test_equivalent_location_gueltig():
    locs = [{"file": "src/UserDao.java", "method": "UserDao.create", "line": 7},
            {"file": "src/UserDao.java", "method": "UserDao.update"}]
    errors, warnings = at.check(doc(equivalent_location=locs), CATALOG, TARGETS)
    assert errors == [] and warnings == []


@pytest.mark.parametrize("locs, msg", [
    ("src/UserDao.java", "muss eine Liste sein"),
    (["src/UserDao.java"], "kein Eintrag"),
    ([{"file": "src/UserDao.java"}], "Pflichtfeld 'method' fehlt"),
    ([{"file": "a.java", "method": "A.b", "line": 0}], "line muss"),
    ([{"file": "a.java", "method": "A.b", "zeile": 3}], "unbekannte Felder"),
])
def test_equivalent_location_fehlerhaft(locs, msg):
    errors, _ = at.check(doc(equivalent_location=locs), CATALOG, TARGETS)
    assert any(msg in e for e in errors)


def test_method_exit_mit_symbols():
    errors, _ = at.check(doc(anchor="method_exit", symbols=["Ablage.speichere"]), CATALOG, TARGETS)
    assert errors == []


def test_method_exit_ohne_symbols():
    errors, _ = at.check(doc(anchor="method_exit", symbols=[]), CATALOG, TARGETS)
    assert any("method_exit" in e and "symbols" in e for e in errors)
    # bei den anderen Ankern darf die Liste leer sein
    errors, _ = at.check(doc(anchor="call_site", symbols=[]), CATALOG, TARGETS)
    assert errors == []


def test_user_available_fehlt():
    d = doc()
    del d["sites"][0]["user_available"]
    errors, _ = at.check(d, CATALOG, TARGETS)
    assert any("Pflichtfeld 'user_available' fehlt" in e for e in errors)


@pytest.mark.parametrize("bad", ["nein", 0, "false"])
def test_user_available_kein_bool(bad):
    errors, _ = at.check(doc(user_available=bad), CATALOG, TARGETS)
    assert any("user_available muss true oder false sein" in e for e in errors)


def test_user_available_bei_anon_nur_false():
    d = doc(event_id="authz_fail", subtype="anon", user_available=True)
    errors, _ = at.check(d, CATALOG, TARGETS)
    assert any("bei subtype anon false" in e for e in errors)
    d = doc(event_id="authz_fail", subtype="anon", user_available=False)
    assert at.check(d, CATALOG, TARGETS)[0] == []


def test_object_required_nur_false_und_nur_bei_typ_mit_objekt():
    ok = doc(event_id="authz_fail", subtype="perm", object_required=False)
    assert at.check(ok, CATALOG, TARGETS, {"authz_fail"})[0] == []
    errors, _ = at.check(doc(object_required=False), CATALOG, TARGETS, {"authz_fail"})
    assert any("nur bei Ereignistypen mit Objekt" in e for e in errors)
    bad = doc(event_id="authz_fail", subtype="perm", object_required=True)
    errors, _ = at.check(bad, CATALOG, TARGETS, {"authz_fail"})
    assert any("darf nur false sein" in e for e in errors)


def test_wortlisten_nennen_typen_mit_objekt():
    assert {"authz_fail", "user_created"} <= at.object_events()
    assert "authz_change" not in at.object_events()


# ----- Einfrieren (D40 (23)) --------------------------------------------------

YAML = """\
# Kommentar bleibt stehen
meta:
  app: teedy
  sha: abc123
  catalog_version: "0.2"
  status: draft

sites:
  - site_id: teedy-001
    event_id: authn_login_fail
    file: src/Login.java
    method: "Login.post"
    line: 42
    anchor: branch_outcome
    symbols: [authenticate]
    position: after
    conditionality: conditional
    request_available: true
    user_available: true
"""


def frozen_copy(tmp_path):
    f = tmp_path / "teedy.yaml"
    f.write_text(YAML, encoding="utf-8")
    fz = tmp_path / "FROZEN.txt"
    assert at.freeze([f], CATALOG, TARGETS, fz, "2026-01-02") == 0
    return f, fz


def load(f):
    return at.yaml.safe_load(f.read_text(encoding="utf-8"))


def test_einfrieren_setzt_status_datum_und_pruefsummen(tmp_path):
    f, fz = frozen_copy(tmp_path)
    text = f.read_text(encoding="utf-8")
    assert text.startswith("# Kommentar bleibt stehen")
    assert load(f)["meta"]["status"] == "frozen" and load(f)["meta"]["frozen_at"] == "2026-01-02"
    entry = at.read_frozen(fz)["teedy.yaml"]
    assert entry["sha256"] == at.hashlib.sha256(f.read_bytes()).hexdigest()
    assert entry["sha256_inhalt"] == at.content_digest(load(f)) and entry["stellen"] == "1"
    assert at.check_frozen(f, load(f), fz) == ([], [])
    assert at.check(load(f), CATALOG, TARGETS) == ([], [])


def test_aenderung_an_technischem_feld_ist_hinweis(tmp_path):
    f, fz = frozen_copy(tmp_path)
    f.write_text(f.read_text(encoding="utf-8").replace("symbols: [authenticate]", "symbols: [authenticate, Fehler]")
                 .replace("user_available: true", "user_available: false"), encoding="utf-8")
    errors, warnings = at.check_frozen(f, load(f), fz)
    assert errors == [] and any("technische Felder" in w for w in warnings)


@pytest.mark.parametrize("old,new", [("line: 42", "line: 43"), ("anchor: branch_outcome", "anchor: call_site"),
                                     ("conditionality: conditional", "conditionality: unconditional"),
                                     ("file: src/Login.java", "file: src/Anders.java"),
                                     ('method: "Login.post"', 'method: "Login.get"'),
                                     ("event_id: authn_login_fail", "event_id: authz_fail")])
def test_aenderung_am_inhalt_ist_fehler(tmp_path, old, new):
    f, fz = frozen_copy(tmp_path)
    f.write_text(f.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    errors, _ = at.check_frozen(f, load(f), fz)
    assert any("Inhalt weicht" in e for e in errors)


def test_aenderung_an_subtype_ist_fehler_an_position_nur_hinweis(tmp_path):
    # D40 (43)
    f = tmp_path / "teedy.yaml"
    f.write_text(YAML.replace("event_id: authn_login_fail", "event_id: authz_fail\n    subtype: perm"),
                 encoding="utf-8")
    fz = tmp_path / "FROZEN.txt"
    assert at.freeze([f], CATALOG, TARGETS, fz, "2026-01-02") == 0
    text = f.read_text(encoding="utf-8")
    f.write_text(text.replace("subtype: perm", "subtype: anon").replace("user_available: true", "user_available: false"),
                 encoding="utf-8")
    assert any("Inhalt weicht" in e for e in at.check_frozen(f, load(f), fz)[0])
    f.write_text(text.replace("position: after", "position: before"), encoding="utf-8")
    errors, warnings = at.check_frozen(f, load(f), fz)
    assert errors == [] and any("technische Felder" in w for w in warnings)


def test_eingefroren_ohne_eintrag_ist_fehler_und_zweites_einfrieren_wird_abgelehnt(tmp_path):
    f, fz = frozen_copy(tmp_path)
    assert at.freeze([f], CATALOG, TARGETS, fz, "2026-01-03") == 1
    fz.unlink()
    errors, _ = at.check_frozen(f, load(f), fz)
    assert any("kein Eintrag" in e for e in errors)


def test_fehlerhafte_datei_wird_nicht_eingefroren(tmp_path):
    f = tmp_path / "teedy.yaml"
    f.write_text(YAML.replace("    line: 42\n", ""), encoding="utf-8")
    assert at.freeze([f], CATALOG, TARGETS, tmp_path / "FROZEN.txt", "2026-01-02") == 1
    assert load(f)["meta"]["status"] == "draft" and not (tmp_path / "FROZEN.txt").exists()
