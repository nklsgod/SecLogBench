"""Tests der Auswertung nach D45 an erfundenen Java-Schnipseln und kleinen Zahlenbeispielen."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import auswertung_d45 as d45  # noqa: E402
from javamodel import JavaFile  # noqa: E402

KOPF = """\
package beispiel;

public class Regal {
    private static final Logger log = LoggerFactory.getLogger(Regal.class);

    public void leihe(String titel) {
"""
FUSS = """\
    }
}
"""

CTX = {"sites": [], "levels": {}, "threshold": "WARN"}


def calls_of(body: str):
    src = KOPF + body + FUSS
    return src, sorted(JavaFile(src).all_calls(), key=lambda c: c.node.start_byte)


def tokens(body: str):
    _, calls = calls_of(body)
    assert len(calls) == 1
    return d45.java_tokens(calls[0].node)


# ----- Tokenfolge ---------------------------------------------------------------


def test_leerraum_und_kommentare_zaehlen_nicht():
    a = tokens('        log.info("Buch " + titel);\n')
    b = tokens('        log.info( "Buch "   /* Titel */\n                + titel );\n')
    assert a == b


def test_anderes_stringliteral_ist_geaendert():
    a = tokens('        log.info("Buch " + titel);\n')
    b = tokens('        log.info("Buch: " + titel);\n')
    assert a != b


def test_leerraum_im_stringliteral_zaehlt():
    a = tokens('        log.info("Buch  geliehen");\n')
    b = tokens('        log.info("Buch geliehen");\n')
    assert a != b


# ----- Zuordnung ----------------------------------------------------------------


def run(orig_body: str, out_body: str) -> dict:
    orig_src = KOPF + orig_body + FUSS
    ctx = dict(CTX, orig=orig_src)
    ctx["orig_calls"] = d45.evaluator_calls(orig_src, orig_src, ctx)
    return d45.herkunft_lauf(ctx, KOPF + out_body + FUSS)


def test_unveraendert_trotz_anderer_zeile_und_einrueckung():
    orig = '        lager.pruefe(titel);\n        log.info("Buch " + titel);\n'
    out = '        lager.pruefe(titel);\n\n            log.info("Buch "\n                + titel);\n'
    h = run(orig, out)
    assert [x["herkunft"] for x in h.values()] == ["unveraendert"]
    assert next(iter(h.values()))["original_zeile"] == 8


def test_jeder_originalaufruf_hoechstens_einmal():
    orig = '        lager.pruefe(titel);\n        log.info("Buch");\n'
    out = '        lager.pruefe(titel);\n        log.info("Buch");\n        log.info("Buch");\n'
    h = run(orig, out)
    assert [h[z]["herkunft"] for z in sorted(h)] == ["unveraendert", "neu_geaendert"]


def test_geaendertes_literal_ist_neu():
    orig = '        lager.pruefe(titel);\n        log.info("Buch");\n'
    out = '        lager.pruefe(titel);\n        log.info("Buch geliehen");\n'
    assert [x["herkunft"] for x in run(orig, out).values()] == ["neu_geaendert"]


def test_assign_mehrere_originalaufrufe_mehrdeutig():
    k = ("M.m()", "rumpf", 3, ("log", ".", "info"))
    res = d45.assign([(k, 4, True), (k, 5, True)], [(k, 7, True)])
    assert res == [("mehrdeutig", "mehrere_originalaufrufe", "")]


def test_assign_ohne_methode_mehrdeutig():
    k = ("", "rumpf", 3, ("log",))
    assert d45.assign([], [(k, 7, False)]) == [("mehrdeutig", "methode_nicht_bestimmbar", "")]


# ----- Raten und Abdeckung --------------------------------------------------------


def test_nenner_null_nicht_berechenbar():
    assert d45.rate(0, 0) == "nicht berechenbar"
    assert d45.share(0, 0) == "nicht berechenbar"
    assert d45.rate(1, 4) == 25.0


def test_gewichtete_abdeckung_und_beitraege():
    n = {("a", "X"): 2, ("a", "Y"): 4}
    h = {}
    for r in d45.REPS:
        h["a", "m", "p1", "X", r] = 1
        h["a", "m", "p2", "X", r] = 2
        h["a", "m", "p1", "Y", r] = 2
        h["a", "m", "p2", "Y", r] = 2
    assert d45.cell_coverage(h, n, "a", "m", "p1") == 9 / 18
    assert d45.cell_coverage(h, n, "a", "m", "p2") == 12 / 18
    c = {x["datei"]: x for x in d45.file_contributions(h, n, "a", "m")}
    assert round(c["X"]["beitrag_pp"], 6) == round(100 * 3 / 18, 6)
    assert c["Y"]["beitrag_pp"] == 0
    assert d45.cell_coverage(h, n, "a", "m", "p2", ("1", "2")) == 8 / 12


def test_groesster_beitrag_mit_richtung():
    contribs = [{"datei": "X", "beitrag_pp": 3.0}, {"datei": "Y", "beitrag_pp": -1.0}]
    assert d45.largest_contribution(contribs, 2.0) == ["X", 0.75, 3.0, "stützt die Gesamtdifferenz"]
    contribs = [{"datei": "X", "beitrag_pp": -3.0}, {"datei": "Y", "beitrag_pp": 4.0}]
    assert d45.largest_contribution(contribs, -1.0)[3] == "wirkt ihr entgegen"


def test_alle_beitraege_null():
    contribs = [{"datei": "X", "beitrag_pp": 0.0}]
    assert d45.largest_contribution(contribs, 0.0) == ["keine Veränderung"] * 4


def test_maengelarten():
    assert d45.defect_kinds({"nr": "V17a", "einstufung": "belegt"}) == ["V17a_belegt"]
    assert d45.defect_kinds({"nr": "V07", "einstufung": ""}) == ["V07"]
    assert d45.defect_kinds({"nr": "Ausnahmeobjekt", "einstufung": ""}) == []


# ----- Zusatzrechnung Logger-Abfragen (D46 (4)) --------------------------------------

HILFE = """\
        melde("ausgeliehen");
    }

    private void melde(String was) {
        if (log.{abfrage}()) {
            log.info("SECURITY " + was);
        }
"""


def guarded_call(abfrage: str):
    src = KOPF + HILFE.replace("{abfrage}", abfrage) + FUSS
    jf = JavaFile(src)
    calls = [c for c in jf.all_calls() if c.kind == "hilfsmethode"]
    assert len(calls) == 1
    return jf, calls[0]


def test_isinfoenabled_bei_schwelle_info_wirksam():
    jf, c = guarded_call("isInfoEnabled")
    q = d45.call_queries(jf, c)
    assert c.guard and q == {"isInfoEnabled"}
    assert d45.effective_extra(c.level, "info", c.guard, q)


def test_isdebugenabled_nicht_wirksam():
    jf, c = guarded_call("isDebugEnabled")
    q = d45.call_queries(jf, c)
    assert c.guard and q == {"isDebugEnabled"}
    assert not d45.effective_extra(c.level, "info", c.guard, q)


def test_abfrage_am_aufruf_und_stufe_unter_schwelle():
    jf = JavaFile(KOPF + '        if (log.isWarnEnabled()) {\n            log.info("Buch");\n        }\n' + FUSS)
    c = jf.all_calls()[0]
    assert d45.call_queries(jf, c) == {"isWarnEnabled"}
    assert not d45.effective_extra("info", "warn", True, {"isWarnEnabled"})
    assert d45.effective_extra("warn", "info", False, set())
