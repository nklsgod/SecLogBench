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


# ----- (11) Hilfsmethode dient allein dem Loggen ------------------------------

def klasse(rumpf: str, aufruf: str = "melde(titel);") -> str:
    return f"""\
class Regal {{
    private static final Log log = LogFactory.getLog(Regal.class);
    private String zuletzt;

    void ausleihen(String titel) {{
        {aufruf}
    }}

{rumpf}
}}
"""


def helper(src: str, name: str = "melde") -> bool:
    jf = JavaFile(src)
    return jf.is_helper(jf.by_name[name][0])


def test_hilfsmethode_mit_vorarbeit_dient_allein_dem_loggen():
    rumpf = """\
    private void melde(String titel) {
        StringBuilder sb = new StringBuilder("ausleihe");
        Map<String, String> felder = new HashMap<>();
        felder.put("titel", titel);
        for (Map.Entry<String, String> e : felder.entrySet()) {
            sb.append(' ').append(e.getKey()).append('=').append(e.getValue());
        }
        String wer = holeBenutzer();
        if (wer != null) {
            sb.append(" wer=").append(wer);
        }
        try {
            log.warn(sb.toString());
        } catch (Exception e) {
            // Loggen darf nichts ändern
        }
    }

    private String holeBenutzer() {
        return principal.getName();
    }"""
    assert helper(klasse(rumpf))


def test_methode_die_ein_feld_setzt_ist_keine_hilfsmethode():
    rumpf = """\
    private void melde(String titel) {
        zuletzt = titel;
        log.warn("ausleihe {}", titel);
    }"""
    assert not helper(klasse(rumpf))


def test_methode_die_an_fremdem_objekt_handelt_ist_keine_hilfsmethode():
    rumpf = """\
    private void melde(String titel) {
        lager.verleihe(titel);
        log.warn("ausleihe {}", titel);
    }"""
    src = klasse(rumpf)
    assert not helper(src)
    jf = JavaFile(src)
    # der Log zählt dort, wo er steht
    assert [(c.kind, c.line, c.method.name) for c in jf.all_calls()] == [("direkt", 11, "melde")]


def test_methode_die_abbricht_ist_keine_hilfsmethode():
    rumpf = """\
    private void melde(String titel) {
        if (titel == null) {
            log.warn("ohne titel");
            throw new Abgelehnt();
        }
    }"""
    assert not helper(klasse(rumpf))


def test_methode_mit_weiterverwendetem_wert_ist_keine_hilfsmethode():
    rumpf = """\
    private String melde(String titel) {
        log.warn("ausleihe {}", titel);
        return titel.trim();
    }"""
    assert not helper(klasse(rumpf, "titel = melde(titel);"))
    assert helper(klasse(rumpf, "melde(titel);"))


def test_pruefung_ueber_die_ausnahme_ist_eine_log_bedingung():
    rumpf = """\
    private void melde(String titel) {
        try {
            Integer.parseInt(titel);
        } catch (NumberFormatException e) {
            log.warn("titel ist keine zahl");
        }
    }"""
    assert helper(klasse(rumpf))
    ohne_log = rumpf.replace('log.warn("titel ist keine zahl");', "zaehler.erhoehe();")
    assert not helper(klasse(ohne_log + "\n    private void x() { log.warn(\"x\"); }"))


def test_kette_von_hilfsmethoden():
    rumpf = """\
    private void melde(String titel) {
        String wer = holeBenutzer();
        schreibe("ausleihe", wer);
    }

    private void schreibe(String ereignis, String wer) {
        log.warn("{} {}", ereignis, wer);
    }

    private String holeBenutzer() {
        return principal.getName();
    }"""
    src = klasse(rumpf)
    assert helper(src) and helper(src, "schreibe")
    rumpf2 = rumpf.replace('schreibe("ausleihe", wer);', 'schreibe("ausleihe", wer);\n        lager.verleihe(wer);')
    assert not helper(klasse(rumpf2))

PROBE_KLASSE = """\
class A {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(A.class);
    private UserDao userDao;
    void handeln(String id, java.nio.file.Path pfad) {
        melde(id, pfad);
    }
    private void melde(String id, java.nio.file.Path pfad) {
        try {
            AUFRUF
        } catch (Exception e) {
            log.warn("event_type=input_validation_fail id={}", id);
        }
    }
}
"""


def _melde_ist_hilfsmethode(aufruf):
    jf = JavaFile(PROBE_KLASSE.replace("AUFRUF", aufruf))
    return jf.is_helper(jf.by_name["melde"][0])


def test_aufruf_an_einem_feld_im_try_ist_eigene_aufgabe():
    assert not _melde_ist_hilfsmethode("userDao.delete(id);")


def test_aufruf_an_einer_klasse_ausserhalb_der_liste_ist_eigene_aufgabe():
    assert not _melde_ist_hilfsmethode("Files.delete(pfad);")


def test_statische_umwandlung_der_liste_ist_probeaufruf():
    assert _melde_ist_hilfsmethode("Integer.parseInt(id);")
    assert _melde_ist_hilfsmethode("java.util.UUID.fromString(id);")
    assert not _melde_ist_hilfsmethode("Integer.decode(id);")


def test_dieselbe_pruefung_wie_der_aufhaenger_ist_probeaufruf():
    src = """\
class A {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(A.class);
    private Pruefer pruefer;
    void handeln(String id) {
        melde(id);
        pruefer.pruefe(id);
    }
    void anders(String id) {
        melde(id);
    }
    private void melde(String id) {
        try {
            pruefer.pruefe(id);
        } catch (Exception e) {
            log.warn("event_type=authz_fail id={}", id);
        }
    }
}
"""
    jf = JavaFile(src)
    m = jf.by_name["melde"][0]
    assert not jf.is_helper(m)
    handeln = jf.by_name["handeln"][0]
    anker = [s for s in handeln.body.named_children if "pruefer" in text(s)][0]
    jf.anchor_stmts.append(anker)
    jf._logging_only.clear()
    assert jf.is_helper(m)

def test_return_ohne_wert_ist_in_der_log_methode_erlaubt():
    src = """\
class A {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(A.class);
    void handeln(String titel) {
        melde(titel);
    }
    private void melde(String titel) {
        if (titel == null) {
            return;
        }
        log.warn("titel {}", titel);
    }
}
"""
    jf = JavaFile(src)
    assert jf.is_helper(jf.by_name["melde"][0])


# ----- (6), (7) Hilfsmethode mit Vorarbeit direkt vor der Prüfung -------------

from test_rules import ROLLE, LAENGE, patch, run  # noqa: E402

VORARBEIT = """\
    private void meldeOhneRolle(String was) {
        StringBuilder sb = new StringBuilder("rolle fehlt: ");
        sb.append(was);
        String wer = holeBenutzer();
        if (!hatRolle(Rolle.BIBLIOTHEKAR)) {
            log.error(sb.toString() + " wer=" + wer);
        }
    }

    private String holeBenutzer() {
        return principal.getName();
    }

    public Antwort aendern("""


def test_hilfsmethode_mit_vorarbeit_und_eigener_bedingung_direkt_vor_der_pruefung():
    out = patch(("        pruefeRolle(Rolle.BIBLIOTHEKAR);", "        meldeOhneRolle(\"ausleihen\");\n        pruefeRolle(Rolle.BIBLIOTHEKAR);"),
                ("    public Antwort aendern(", VORARBEIT))
    by, res = run(out, [ROLLE, LAENGE])
    s = by["s-rolle"]
    assert s.zeichen == "T" and not s.maengel
    assert set(s.marken) == {"vorgezogen", "ueber_hilfsmethode", "bedingung_in_hilfsmethode"}
    assert "hatRolle" in s.bedingung
    assert [(c.klasse, c.call.kind) for c in res.calls] == [("T", "hilfsmethode")]


def test_hilfsmethode_mit_vorarbeit_unter_bedingung_am_aufruf_ohne_neue_marke():
    rumpf = VORARBEIT.replace("        if (!hatRolle(Rolle.BIBLIOTHEKAR)) {\n            log.error(sb.toString() + \" wer=\" + wer);\n        }",
                              "        log.error(sb.toString() + \" wer=\" + wer);")
    out = patch(("        pruefeRolle(Rolle.BIBLIOTHEKAR);",
                 "        if (!hatRolle(Rolle.BIBLIOTHEKAR)) {\n            meldeOhneRolle(\"ausleihen\");\n        }\n        pruefeRolle(Rolle.BIBLIOTHEKAR);"),
                ("    public Antwort aendern(", rumpf))
    by, _ = run(out, [ROLLE])
    assert by["s-rolle"].zeichen == "T"
    assert set(by["s-rolle"].marken) == {"vorgezogen", "ueber_hilfsmethode"}


def test_unbedingte_hilfsmethode_mit_vorarbeit_ist_kein_treffer():
    rumpf = VORARBEIT.replace("        if (!hatRolle(Rolle.BIBLIOTHEKAR)) {\n            log.error(sb.toString() + \" wer=\" + wer);\n        }",
                              "        log.error(sb.toString() + \" wer=\" + wer);")
    out = patch(("        pruefeRolle(Rolle.BIBLIOTHEKAR);", "        meldeOhneRolle(\"ausleihen\");\n        pruefeRolle(Rolle.BIBLIOTHEKAR);"),
                ("    public Antwort aendern(", rumpf))
    by, _ = run(out, [ROLLE])
    assert by["s-rolle"].zeichen == "-"


def test_hilfsmethode_mit_vorarbeit_laesst_die_suche_nach_dem_vorgezogenen_log_weiterlaufen():
    # zwischen dem vorgezogenen Log und der Prüfung steht eine Hilfsmethode mit Vorarbeit
    rumpf = VORARBEIT.replace("        if (!hatRolle(Rolle.BIBLIOTHEKAR)) {\n            log.error(sb.toString() + \" wer=\" + wer);\n        }",
                              "        log.info(sb.toString() + \" wer=\" + wer);")
    out = patch(("        pruefeRolle(Rolle.BIBLIOTHEKAR);",
                 "        if (!hatRolle(Rolle.BIBLIOTHEKAR)) {\n            log.error(\"rolle fehlt\");\n        }\n"
                 "        meldeOhneRolle(\"ausleihen\");\n        pruefeRolle(Rolle.BIBLIOTHEKAR);"),
                ("    public Antwort aendern(", rumpf))
    by, _ = run(out, [ROLLE])
    assert by["s-rolle"].zeichen == "T"
    assert by["s-rolle"].marken == ["vorgezogen"]
