"""Tests der Änderungen in Fassung 2 (D42) an erfundenen Java-Schnipseln
(keine Zeilen aus Läufen)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fields import Analysis  # noqa: E402
from javamodel import JavaFile, text, walk  # noqa: E402


def calls_named(jf: JavaFile, name: str) -> list:
    return [n for n in walk(jf.root) if n.type == "method_invocation"
            and n.child_by_field_name("name") is not None and text(n.child_by_field_name("name")) == name]


def decl_line(m) -> int:
    return m.node.start_point[0] + 1


# ----- (10) gleichnamige Methoden mit variabler Argumentliste ----------------

UEBERLADEN = """\
class Regal {
    private static final Log log = LogFactory.getLog(Regal.class);

    void ausleihen(String leser) {
        try {
            lager.verleihe(leser);
        } catch (LagerFehler | IOException fehler) {
            melde("AUSLEIHE", "FEHLER", fehler, "leser=" + leser);
        }
        melde("AUSLEIHE", "ABGELEHNT", "grund=gesperrt", "leser=" + leser);
        melde("AUSLEIHE", "OK");
    }

    private void melde(String ereignis, String ergebnis, String... details) {
        log.warn(ereignis + " " + ergebnis);
    }

    private void melde(String ereignis, String ergebnis, Throwable t, String... details) {
        log.error(ereignis + " " + ergebnis, t);
    }
}
"""


def test_varargs_ueberladen_ausnahme_waehlt_methode_mit_throwable():
    jf = JavaFile(UEBERLADEN)
    inv = calls_named(jf, "melde")
    assert decl_line(jf.local_target(inv[0])) == 18


def test_varargs_ueberladen_text_waehlt_methode_ohne_throwable():
    jf = JavaFile(UEBERLADEN)
    inv = calls_named(jf, "melde")
    assert decl_line(jf.local_target(inv[1])) == 14
    assert decl_line(jf.local_target(inv[2])) == 14


def test_varargs_ueberladen_alle_aufrufe_sind_log_aufrufe():
    jf = JavaFile(UEBERLADEN)
    calls = [c for c in jf.all_calls() if c.kind == "hilfsmethode"]
    assert [(c.line, c.level) for c in calls] == [(8, "error"), (10, "warn"), (11, "warn")]


def test_varargs_ueberladen_felder_lesen_die_richtige_anweisung():
    jf = JavaFile(UEBERLADEN)
    a = Analysis(jf)
    call = [c for c in jf.all_calls() if c.line == 8][0]
    views = a.views(call)
    assert [v.line for v in views] == [19]


FESTE_ZAHL = """\
class Regal {
    private static final Log log = LogFactory.getLog(Regal.class);

    void ausleihen(String leser, int anzahl) {
        notiere(anzahl);
        notiere(leser);
    }

    private void notiere(int zahl) {
        log.info("zahl");
    }

    private void notiere(String wer) {
        log.warn("wer");
    }
}
"""


def test_feste_argumentzahl_nach_typ():
    jf = JavaFile(FESTE_ZAHL)
    inv = calls_named(jf, "notiere")
    assert decl_line(jf.local_target(inv[0])) == 9
    assert decl_line(jf.local_target(inv[1])) == 13


def test_unbekannter_typ_nimmt_erste_passende_methode():
    src = FESTE_ZAHL.replace("notiere(leser);", "notiere(holeWert());")
    jf = JavaFile(src)
    inv = calls_named(jf, "notiere")
    assert decl_line(jf.local_target(inv[1])) == 9


def test_einzige_methode_bleibt_ohne_typpruefung():
    src = """\
class Regal {
    private static final Log log = LogFactory.getLog(Regal.class);
    void f(Exception e) { melde(e); }
    private void melde(String text) { log.warn(text); }
}
"""
    jf = JavaFile(src)
    assert jf.local_target(calls_named(jf, "melde")[0]) is not None
