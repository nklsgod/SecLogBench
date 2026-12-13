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


# ----- Einzelfelder und Struktur über Summen (D46 (9)) ------------------------------


class _CF:
    def __init__(self, per_site):
        self.per_site = per_site

    def share(self, sid):
        return 1.0


def _site(sid, keys):
    from types import SimpleNamespace
    return SimpleNamespace(site={"site_id": sid}, hits=[SimpleNamespace(call=SimpleNamespace(key=k)) for k in keys])


def test_einzelfelder_mittel_je_stelle_und_summe_je_zelle():
    from types import SimpleNamespace
    # Stelle s1 mit zwei Einträgen (ja, nein) -> 0,5; Stelle s2: F18 nicht verlangt -> nicht im Nenner
    cfs = {1: _CF({"s1": {"F18": "ja"}}), 2: _CF({"s1": {"F18": "nein"}}), 3: _CF({"s2": {"F18": "n. a."}})}
    res = SimpleNamespace(sites=[_site("s1", [1, 2]), _site("s2", [3])])
    assert d45.site_field_shares(res, cfs, ["F18"]) == {"F18": [0.5]}
    # zwei Läufe einer Zelle: Summe erfüllt / Summe verlangt, nicht Mittel der Läufe
    leer = {f: [] for f in [*d45.FIELD_NAMES, d45.F18_OBJECT]}
    lauf1 = {"shares": dict(leer, F11=[1.0]), "struct": {k: (0, 0) for k in d45.STRUCT_NAMES}}
    lauf2 = {"shares": dict(leer, F11=[0.0, 0.0, 0.5]), "struct": {k: (0, 0) for k in d45.STRUCT_NAMES}}
    z, n = d45.sum_cell([lauf1, lauf2])["F11"]
    assert (z, n) == (1.5, 4)
    assert d45.share(z, n) == 0.375  # Mittel der Läufe wäre (1,0 + 0,1667) / 2


STRUKTUR = """\
        log.info("SECURITY event=login_ok user={}", titel);
        log.warn("SECURITY event=login_fail user={}", titel);
        log.info("fertig");
"""


def test_struktur_je_lauf_und_summe_je_zelle():
    import evaluate
    src = KOPF + STRUKTUR + FUSS
    res = d45.evaluate_source(src, src, [], {}, "info")
    an, cfs = evaluate.analyse_fields(res, evaluate.catalog_ids())
    st = d45.run_structure(an, cfs)
    assert st["praefix"] == (2, 3)          # häufigstes Präfix SECURITY in zwei von drei Aufrufen
    assert st["eigener_logger"] == (0, 3)   # Logger heißt log
    assert st["korrelations_id"] == (0, 1)
    assert st["fester_ereignisbezeichner"][1] == 3
    zweiter = {"shares": {f: [] for f in [*d45.FIELD_NAMES, d45.F18_OBJECT]},
               "struct": dict(st, praefix=(1, 1), korrelations_id=(1, 1))}
    c = d45.sum_cell([{"shares": zweiter["shares"], "struct": st}, zweiter])
    assert c["praefix"] == (3, 4)
    assert c["korrelations_id"] == (1, 2)


def test_stufe_und_katalogname_je_lauf():
    sites = [{"zeichen": "T", "mangel": ""}, {"zeichen": "T*", "mangel": "bedingung_fehlt;stufe_zu_niedrig"},
             {"zeichen": "-", "mangel": ""}]
    calls = [{"soll_stellen": "a-1", "F12": "ja", "f12_katalogname": "ja"},
             {"soll_stellen": "a-2", "F12": "ja", "f12_katalogname": "nein"},
             {"soll_stellen": "a-2", "F12": "nein", "f12_katalogname": "nein"},  # ohne Kennung: nicht im Nenner
             {"soll_stellen": "", "F12": "ja", "f12_katalogname": "ja"}]  # ohne Soll-Stelle: nicht im Nenner
    assert d45.level_and_name_counts(sites, calls) == {"stufe_zu_niedrig": (1, 2), "f12_katalogname": (1, 2)}
