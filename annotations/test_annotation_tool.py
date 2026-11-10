"""Tests fuer annotation_tool.py:  pytest annotations"""
import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import annotation_tool as at  # noqa: E402

CATALOG = {"meta": {"version": "0.2"},
           "events": [{"id": "authn_login_fail", "derived_from": ["L03"]}]}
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
