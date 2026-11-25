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
        "request_available": True}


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
    errors, warnings = at.check(doc(event_id="authz_fail", subtype=subtype),
                                CATALOG, TARGETS)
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
