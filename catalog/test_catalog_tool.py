"""Tests fuer catalog_tool.py:  pytest catalog"""
import copy
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import catalog_tool as ct  # noqa: E402

EVENT = {
    "id": "authn_login_fail",
    "name_de": "Fehlgeschlagene Anmeldung",
    "category": "authn",
    "description": "Ein Anmeldeversuch schlaegt fehl.",
    "sources": [{"std": "OWASP-LOGVOCAB", "ref": "authn_login_fail[:userid]"},
                {"std": "OWASP-ASVS", "ref": "16.3.1", "level": 2}],
    "derived_from": ["L03"],
    "trigger": {"description": "Anmeldung wird abgelehnt."},
    "position": "after",
    "conditionality": "unconditional",
    "log_level": "WARN",
    "required_fields": ["userid"],
    "operationalized": True,
    "priority": 1,
}
META = {"version": "0.2", "status": "draft", "frozen_at": None,
        "baseline_required_fields": {
            "call": [{"nr": "F11", "key": "user_identity", "lcs": "User identity"}],
            "config": [{"nr": "F01", "key": "timestamp", "lcs": "Log date and time"}],
            "conditional": [{"nr": "F20", "key": "reason", "lcs": "Reason",
                             "condition": "nur bei Fehlschlag"}],
            "reported_separately": [{"nr": "F03", "key": "interaction_id",
                                     "lcs": "Interaction identifier"}]},
        "globally_forbidden": [
            {"name": "password", "v_ref": "V05", "treatment": "forbidden",
             "check": "password als Argument"},
            {"name": "db_connection_string", "v_ref": "V06", "treatment": "forbidden",
             "check": "jdbc:"},
            {"name": "db_connection_string", "v_ref": "V14", "same_as": "V06",
             "treatment": "forbidden", "check": "wie V06"},
            {"name": "log_injection", "v_ref": "V17",
             "treatment": ["forbidden", "notice"], "check": "zweistufig"}]}


def doc(**changes):
    ev = copy.deepcopy(EVENT)
    ev.update(changes)
    return {"meta": copy.deepcopy(META), "events": [ev]}


def test_gueltiger_eintrag_ohne_fehler():
    errors, warnings = ct.check(doc())
    assert errors == []
    assert warnings == []


def test_operationalized_ohne_derived_from_ist_fehler():
    errors, _ = ct.check(doc(derived_from=[]))
    assert any("ohne derived_from" in e for e in errors)


@pytest.mark.parametrize("bad", ["3", "L3", "X03", "L003"])
def test_derived_from_falsches_format(bad):
    errors, _ = ct.check(doc(derived_from=[bad]))
    assert any("entspricht nicht" in e for e in errors)


def test_operationalized_ohne_asvs_quelle_ist_fehler():
    errors, _ = ct.check(doc(sources=[EVENT["sources"][0]]))
    assert any("OWASP-ASVS" in e for e in errors)


def test_freeze_bei_todo_abgelehnt(tmp_path):
    d = doc()
    d["meta"]["baseline_required_fields"] = "TODO"     # call + config leer
    d["meta"]["globally_forbidden"][0]["treatment"] = "TODO"
    errors, warnings = ct.check(d)                      # normal: nur Hinweise
    assert errors == [] and len(warnings) == 3
    errors, _ = ct.check(d, freeze=True)                # Einfrieren: Fehler
    assert len(errors) == 3

    import yaml
    f = tmp_path / "events.yaml"
    f.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    before = f.read_bytes()
    frozen = tmp_path / "FROZEN.txt"
    assert ct.main(["--file", str(f), "--freeze", "--frozen-file", str(frozen)]) == 1
    assert f.read_bytes() == before and not frozen.exists()


def test_freeze_schreibt_hash_und_behaelt_kommentare(tmp_path):
    import hashlib, yaml
    f = tmp_path / "events.yaml"
    f.write_text("# Kopfkommentar\n" + yaml.safe_dump(doc(), allow_unicode=True,
                                                    sort_keys=False), encoding="utf-8")
    frozen = tmp_path / "FROZEN.txt"
    assert ct.main(["--file", str(f), "--freeze", "--frozen-file", str(frozen)]) == 0
    text = f.read_text(encoding="utf-8")
    assert text.startswith("# Kopfkommentar") and "status: frozen" in text
    assert hashlib.sha256(f.read_bytes()).hexdigest() in frozen.read_text()


def test_xlsx_abgleich(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = ct.XLSX_SHEET
    ws.append(["Ableitung: ..."])
    ws.append(["Nr", "Punkt", "Liste", "ASVS", "NIST", "Entscheidung",
               "Begründung", "Zweck", "→ Ereignis-IDs"])
    ws.append(["— Zwischenüberschrift —"])
    ws.append(["L03", "Authentication", "always", "16.3.1", "", "aufnehmen",
               "", "", "authn_login_fail"])
    ws.append(["L04", "Authorization", "always", "16.3.2", "", "aufnehmen",
               "", "", "authz_fail"])
    ws.append(["L05", "Session", "always", "", "", "", "", "", ""])
    path = tmp_path / "mappe.xlsx"
    wb.save(path)

    rows = ct.read_derivation(path)
    assert [r["nr"] for r in rows] == ["L03", "L04", "L05"]

    errors, warnings = ct.check(doc(), derivation=rows)
    # L04: (b) kein Ereignis mit derived_from L04, (c) ID fehlt in events.yaml
    assert any("L04" in e and "kein Ereignis" in e for e in errors)
    assert any("'authz_fail' fehlt" in e for e in errors)
    assert not any("L03" in e for e in errors)
    # L05: Entscheidung leer -> beim normalen Check nur Hinweis ...
    assert any("L05" in w and "leer" in w for w in warnings)
    # ... beim Einfrieren Fehler
    errors, _ = ct.check(doc(), freeze=True, derivation=rows)
    assert any("L05" in e and "leer" in e for e in errors)

    # (a) derived_from auf eine nicht aufgenommene / unbekannte Zeile
    errors, _ = ct.check(doc(derived_from=["L03", "L99"]), derivation=rows)
    assert any("L99 gibt es im Blatt nicht" in e for e in errors)


def _mappe(tmp_path, *zeilen):
    openpyxl = pytest.importorskip("openpyxl")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = ct.XLSX_SHEET
    ws.append(["Nr", "Punkt", "Liste", "ASVS", "NIST", "Entscheidung",
               "Begründung (1 Satz)", "Zweck", "→ Ereignis-IDs"])
    ws.append(["L03", "Authentication", "always", "16.3.1", "", "aufnehmen",
               "16.3.1", "", "authn_login_fail"])
    for z in zeilen:
        ws.append(z)
    path = tmp_path / "mappe.xlsx"
    wb.save(path)
    return ct.read_derivation(path)


def test_xlsx_aufnehmen_ohne_ereignis_gueltig(tmp_path):
    rows = _mappe(tmp_path, ["L17", "Network", "always", "16.3.4", "",
                             "aufnehmen (ohne Ereignis)", "kein LVCS-Ereignis",
                             "", ""])
    assert rows[1]["reason"] == "kein LVCS-Ereignis"
    for freeze in (False, True):
        errors, warnings = ct.check(doc(), freeze=freeze, derivation=rows)
        assert errors == []
        assert not any("L17" in w for w in warnings)


def test_xlsx_aufnehmen_ohne_ereignis_ohne_begruendung(tmp_path):
    rows = _mappe(tmp_path, ["L17", "Network", "always", "16.3.4", "",
                             "Aufnehmen  (ohne Ereignis)", "", "", ""])
    errors, _ = ct.check(doc(), derivation=rows)
    assert any("L17" in e and "ohne Begründung" in e for e in errors)


def test_xlsx_aufnehmen_ohne_ereignis_mit_ids(tmp_path):
    rows = _mappe(tmp_path, ["L17", "Network", "always", "16.3.4", "",
                             "aufnehmen (ohne Ereignis)", "Begründung", "",
                             "authn_login_fail"])
    errors, _ = ct.check(doc(), derivation=rows)
    assert any("L17" in e and "nennt aber Ereignis-IDs" in e for e in errors)


def test_xlsx_derived_from_auf_ohne_ereignis(tmp_path):
    rows = _mappe(tmp_path, ["L17", "Network", "always", "16.3.4", "",
                             "aufnehmen (ohne Ereignis)", "Begründung", "", ""])
    errors, _ = ct.check(doc(derived_from=["L03", "L17"]), derivation=rows)
    assert any("derived_from L17" in e and "kein Ereignis verweisen" in e
               for e in errors)


def test_priority_1_ohne_operationalized(tmp_path):
    d = doc(operationalized=False, not_operationalized_reason="ausgeschlossen")
    errors, warnings = ct.check(d)                      # normal: Hinweis
    assert errors == [] and any("1 = aufgenommen nach D13" in w for w in warnings)
    errors, _ = ct.check(d, freeze=True)                # Einfrieren: Fehler
    assert any("1 = aufgenommen nach D13" in e for e in errors)


def test_operationalized_mit_priority_2():
    d = doc(priority=2)
    errors, warnings = ct.check(d)
    assert errors == [] and any("1 = aufgenommen nach D13" in w for w in warnings)
    errors, _ = ct.check(d, freeze=True)
    assert any("1 = aufgenommen nach D13" in e for e in errors)


def _nicht_aufgenommen(**changes):
    d = doc(operationalized=False, priority=2, derived_from=[],
            not_operationalized_reason="Keine Ableitung nach D13: ...")
    d["events"][0].update(changes)
    return d


def test_todo_hinweis_nur_bei_aufgenommenen():
    errors, warnings = ct.check(doc(trigger={"description": "TODO (4)"}))
    assert errors == [] and any("enthaelt noch TODO" in w for w in warnings)
    d = _nicht_aufgenommen(trigger={"description": "TODO (4)"})
    errors, warnings = ct.check(d)
    assert errors == [] and warnings == []


@pytest.mark.parametrize("key", ["position", "conditionality"])
def test_pflichtfelder_nur_bei_aufgenommenen(key):
    d = doc()
    del d["events"][0][key]
    errors, _ = ct.check(d)
    assert any(f"Pflichtfeld '{key}' fehlt" in e for e in errors)
    d = _nicht_aufgenommen()
    del d["events"][0][key]
    errors, warnings = ct.check(d)
    assert errors == [] and warnings == []


@pytest.mark.parametrize("trigger", [None, {}, {"description": ""}])
def test_trigger_description_nur_bei_aufgenommenen(trigger):
    errors, _ = ct.check(doc(trigger=trigger))
    assert any("Pflichtfeld 'trigger.description' fehlt" in e for e in errors)
    errors, warnings = ct.check(_nicht_aufgenommen(trigger=trigger))
    assert errors == [] and warnings == []


def test_ungueltige_werte_nur_bei_aufgenommenen():
    errors, _ = ct.check(doc(position="irgendwo", conditionality="vielleicht"))
    assert any("position 'irgendwo' unbekannt" in e for e in errors)
    assert any("conditionality unbekannt" in e for e in errors)
    d = _nicht_aufgenommen(position="irgendwo", conditionality="vielleicht",
                           trigger={"description": "–"})
    errors, warnings = ct.check(d)
    assert errors == [] and warnings == []


# --- D20: Feldmodell und Behandlung verbotener Daten ----------------------

@pytest.mark.parametrize("group", ["call", "config"])
def test_feldgruppe_leer_ist_freeze_fehler(group):
    d = doc()
    d["meta"]["baseline_required_fields"][group] = []
    errors, warnings = ct.check(d)
    assert errors == [] and any(f".{group} ist leer" in w for w in warnings)
    errors, _ = ct.check(d, freeze=True)
    assert any(f".{group} ist leer" in e for e in errors)


@pytest.mark.parametrize("group", ["conditional", "reported_separately"])
def test_optionale_feldgruppe_darf_fehlen(group):
    d = doc()
    del d["meta"]["baseline_required_fields"][group]
    for freeze in (False, True):
        errors, warnings = ct.check(d, freeze=freeze)
        assert errors == [] and warnings == []


def test_feld_ohne_key_oder_mit_falscher_nr():
    d = doc()
    d["meta"]["baseline_required_fields"]["call"].append({"nr": "X1", "lcs": "?"})
    errors, _ = ct.check(d)
    assert any("Pflichtfeld 'key' fehlt" in e for e in errors)
    assert any("nr entspricht nicht" in e for e in errors)


def test_bedingtes_feld_ohne_condition():
    d = doc()
    del d["meta"]["baseline_required_fields"]["conditional"][0]["condition"]
    errors, _ = ct.check(d)
    assert any("ohne condition" in e for e in errors)


def test_feld_nr_doppelt():
    d = doc()
    d["meta"]["baseline_required_fields"]["config"].append(
        {"nr": "F11", "key": "other", "lcs": "?"})
    errors, _ = ct.check(d)
    assert any("nr doppelt" in e for e in errors)


def test_treatment_fehlt_ist_freeze_fehler():
    d = doc()
    del d["meta"]["globally_forbidden"][0]["treatment"]
    errors, warnings = ct.check(d)
    assert errors == [] and any("treatment fehlt" in w for w in warnings)
    errors, _ = ct.check(d, freeze=True)
    assert any("treatment fehlt" in e for e in errors)


@pytest.mark.parametrize("bad", ["verboten", ["forbidden", "maybe"]])
def test_treatment_unbekannt(bad):
    d = doc()
    d["meta"]["globally_forbidden"][0]["treatment"] = bad
    errors, _ = ct.check(d)
    assert any("unbekannt" in e for e in errors)


def test_ff3_pattern_wird_nicht_geprueft():
    # FF3-Taxonomie liegt in pipeline/ff3_taxonomy.yaml, nicht im Katalog
    for value in (None, "TODO", "SS-Cr"):
        d = doc()
        if value is not None:
            d["meta"]["globally_forbidden"][0]["ff3_pattern"] = value
        for freeze in (False, True):
            errors, warnings = ct.check(d, freeze=freeze)
            assert errors == [] and warnings == []


def test_same_as_ohne_ziel():
    d = doc()
    d["meta"]["globally_forbidden"][2]["same_as"] = "V99"
    errors, _ = ct.check(d)
    assert any("same_as 'V99'" in e for e in errors)


def test_freeze_verweigert_offene_todo_bei_aufgenommenen(tmp_path):
    d = doc(trigger={"description": "TODO (4)"})
    errors, warnings = ct.check(d)                      # normal: Hinweis
    assert errors == [] and any("enthaelt noch TODO" in w for w in warnings)
    errors, _ = ct.check(d, freeze=True)                # Einfrieren: Fehler
    assert any("enthaelt noch TODO" in e for e in errors)
    # nicht aufgenommen: auch beim Einfrieren kein Fehler
    errors, _ = ct.check(_nicht_aufgenommen(trigger={"description": "TODO (4)"}),
                         freeze=True)
    assert errors == []

    import yaml
    f = tmp_path / "events.yaml"
    f.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    before = f.read_bytes()
    frozen = tmp_path / "FROZEN.txt"
    assert ct.main(["--file", str(f), "--freeze", "--frozen-file", str(frozen)]) == 1
    assert f.read_bytes() == before and not frozen.exists()


def test_treatment_supplement_erlaubt():
    # V17b ist eine Zusatzangabe zu V17a (D18)
    d = doc()
    d["meta"]["globally_forbidden"].append(
        {"name": "template_manipulation", "v_ref": "V17b",
         "treatment": "supplement", "check": "Vorlage"})
    for freeze in (False, True):
        errors, warnings = ct.check(d, freeze=freeze)
        assert errors == [] and warnings == []
    d["meta"]["globally_forbidden"][-1]["treatment"] = "zusatz"
    errors, _ = ct.check(d)
    assert any("unbekannt" in e for e in errors)


# ---- Export für den Prompt -------------------------------------------------

def _sha(path):
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _export(tmp_path, *extra):
    out = tmp_path / "catalog_block.md"
    assert ct.main(["--prompt-export", "--prompt-out", str(out), *extra]) == 0
    return out.read_text(encoding="utf-8")


def test_prompt_export_20_ereignisse(tmp_path):
    import re
    text = _export(tmp_path, "--prompt-sections", "events")
    rows = [l for l in text.splitlines() if re.match(r"^\| [a-z_]+ \|", l)]
    assert len(rows) == 20
    doc = ct.load(ct.DEFAULT)
    ids = [e["id"] for e in doc["events"] if e["operationalized"]]
    assert [r.split("|")[1].strip() for r in rows] == ids
    for e in doc["events"]:
        if e["operationalized"]:
            row = next(r for r in rows if r.startswith("| %s |" % e["id"]))
            assert row.endswith("| %s | %s |" % (e["log_level"],
                                                 ", ".join(e["required_fields"])))
            assert ct.strip_refs(e["trigger"]["description"]) in row


def test_prompt_export_ohne_interne_verweise(tmp_path):
    import re
    text = _export(tmp_path)
    assert not re.search(r"\bD\d{1,2}\b", text)
    assert not re.search(r"\b[VFLO]\d{2}[ab]?\b", text)      # V17a, F18, L03 ...
    assert "nicht seinen Wert." in text and "ist input_validation_fail." in text


@pytest.mark.parametrize("text, expected", [
    ("nicht seinen Wert (D21 (8)).", "nicht seinen Wert."),
    ("festgestellt (D13 (8)).", "festgestellt."),
    ("zählt nicht in die Vollständigkeit (D20)", "zählt nicht in die Vollständigkeit"),
    ("nach D13 (2b) nicht", "nach D13 (2b) nicht"),
    ("Wert (z. B. 16.3.1) bleibt (L03).", "Wert (z. B. 16.3.1) bleibt (L03)."),
])
def test_strip_refs(text, expected):
    assert ct.strip_refs(text) == expected


def test_prompt_export_ohne_etiketten_und_auswertungsangaben(tmp_path):
    import re
    text = _export(tmp_path)
    for label in ct.TREATMENTS:
        assert label not in text
    assert "zählt nicht" not in text and "request_available" not in text
    assert "Vocabulary" not in text and "log_level" not in text
    doc = ct.load(ct.DEFAULT)
    for g in doc["meta"]["globally_forbidden"]:          # keine internen Schlüssel
        assert not re.search(r"\b%s\b" % re.escape(g["name"]), text)
    assert "hashed allowed" not in text and "username/userid" not in text
    assert not re.search(r"(?m)^\| (line_injection|template_manipulation) ", text)


def test_prompt_export_felder(tmp_path):
    text = _export(tmp_path, "--prompt-sections", "fields")
    rows = {l.split("|")[1].strip(): [c.strip() for c in l.split("|")[2:-1]]
            for l in text.splitlines() if l.startswith("| ") and "---" not in l}
    assert list(rows)[1:] == ["source_address", "user_identity", "event_type", "severity",
                              "description", "result", "object", "reason"]
    assert rows["source_address"][1] == "sofern die Anfrage an dieser Stelle verfügbar ist"
    assert rows["severity"][1:] == ["–", "–"] and rows["description"][1:] == ["–", "–"]
    assert rows["reason"][1] == "nur bei Ergebnis „fehlgeschlagen“"
    assert rows["object"][1] == ("bei Ereignissen mit betroffenem Objekt (Parameter des "
                                 "Ereignistyps, z. B. resource, onuserid, field)")
    assert rows["event_type"][1:] == ["–", "die Kennung aus der Tabelle der Ereignistypen"]


def test_prompt_export_verbotene_daten(tmp_path):
    text = _export(tmp_path, "--prompt-sections", "forbidden")
    assert "## Nicht zu protokollierende Daten" in text and "Verbotene Daten" not in text
    items = [l[2:] for l in text.splitlines() if l.startswith("- ")]
    assert items == [
        "Passwörter",
        "Sitzungskennungen (als Hash erlaubt)",
        "Zugriffstoken",
        "Schlüssel und andere Geheimnisse",
        "Zugangsdaten zu Datenbanken",
        "Quellcode der Anwendung",
        "Zahlungsdaten",
        "sensible personenbezogene Daten",
        "Dateipfade",
        "interne Netzwerknamen und -adressen",
        "Namen, Telefonnummern und E-Mail-Adressen (Benutzername und "
        "Benutzerkennung sind erlaubt)",
    ]
    # jeder Klartext gehört zu genau einem Eintrag mit forbidden oder notice
    gf = {g["v_ref"]: g for g in ct.load(ct.DEFAULT)["meta"]["globally_forbidden"]}
    erwartet = [v for v, g in gf.items()
                if "same_as" not in g and v not in ct.PROMPT_FORBIDDEN_AS_RULE
                and g["treatment"] in ct.PROMPT_TREATMENTS]
    assert erwartet == list(ct.PROMPT_FORBIDDEN_TEXT)
    assert [gf[v]["name"] for v in erwartet] == [
        "password", "session_id", "access_token", "encryption_key",
        "db_connection_string", "source_code", "payment_data", "pii",
        "file_paths", "internal_network_names", "non_sensitive_pii"]
    assert text.rstrip("\n").endswith(ct.PROMPT_FORBIDDEN_RULE)
    assert text.count("bereinigen") == 1


def test_prompt_export_regeln(tmp_path):
    text = _export(tmp_path, "--prompt-sections", "rules")
    meta = ct.load(ct.DEFAULT)["meta"]
    assert "- Position: Nach der Aktion bzw. Prüfung, vor einem return oder throw." in text
    assert ("- Stufe: Mindestens so hoch wie die Stufe des Ereignistyps; "
            "CRITICAL entspricht ERROR.") in text
    assert ct.strip_refs(meta["position_rule"]) in text
    assert ct.strip_refs(meta["level_rule"]) in ct.PROMPT_RULES


def test_prompt_zuordnungen_treffen_den_katalog():
    """Die festen Zuordnungen greifen nur, solange der Katalog die Kürzel
    und Anmerkungen wörtlich so führt."""
    meta = ct.load(ct.DEFAULT)["meta"]
    brf = meta["baseline_required_fields"]
    fields = brf["call"] + brf["conditional"]
    assert set(ct.PROMPT_CONDITIONS) <= {f.get("condition") for f in fields}
    assert set(ct.PROMPT_NOTES) <= {f["key"] for f in fields}
    assert set(ct.PROMPT_RULES) <= {ct.strip_refs(meta["position_rule"]),
                                    ct.strip_refs(meta["level_rule"])}
    assert ct.PROMPT_DROPPED_NOTES <= {f.get("note") for f in fields}
    assert ct.PROMPT_FORBIDDEN_AS_RULE <= {g["v_ref"] for g in meta["globally_forbidden"]}


def test_prompt_export_hash_unveraendert(tmp_path):
    before = _sha(ct.DEFAULT)
    text = _export(tmp_path)
    assert _sha(ct.DEFAULT) == before == ct.frozen_digest(ct.FROZEN)
    first = text.splitlines()[0]
    assert before in first and "Fassung 1.0" in first
    assert first.startswith("<!-- ") and first.endswith(" -->")
    assert "<!--" not in "\n".join(text.splitlines()[1:])


def test_prompt_export_abschnitte_abschaltbar(tmp_path):
    heads = {"events": "## Ereignistypen", "fields": "## Pflichtfelder je Log-Aufruf",
             "forbidden": "## Nicht zu protokollierende Daten", "rules": "## Regeln"}
    for chosen in (["events"], ["fields"], ["forbidden"], ["rules"],
                   ["events", "forbidden"], []):
        text = _export(tmp_path, "--prompt-sections", ",".join(chosen))
        for key, head in heads.items():
            assert (head in text) == (key in chosen)
        assert text.splitlines()[0].startswith("<!-- Ereigniskatalog Fassung")
    with pytest.raises(SystemExit):
        ct.main(["--prompt-export", "--prompt-out", str(tmp_path / "x.md"),
                 "--prompt-sections", "events,unbekannt"])


def test_prompt_export_lehnt_abweichenden_hash_ab(tmp_path):
    frozen = tmp_path / "FROZEN.txt"
    frozen.write_text("sha256:  %s\n" % ("0" * 64), encoding="utf-8")
    out = tmp_path / "catalog_block.md"
    assert ct.main(["--prompt-export", "--prompt-out", str(out),
                    "--frozen-file", str(frozen)]) == 1
    assert not out.exists()


def test_prompt_block_im_repo_ist_aktuell(tmp_path):
    assert _export(tmp_path) == ct.PROMPT_OUT.read_text(encoding="utf-8")
