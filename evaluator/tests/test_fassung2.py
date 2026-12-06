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


# ----- (1), (2), (3) Felder über die Kette, Notfall-Log, Aufbau mit add/put ---

KETTE = """\
package beispiel;

import org.slf4j.Logger;

public class Regal extends Basis {
    private static final Logger log = LoggerFactory.getLogger(Regal.class);

    public Antwort ausleihen(String titel) {
        if (!angemeldet()) {
            meldeVerweigert("regal.ausleihen", "nicht angemeldet");
            throw new KeinZugriff();
        }
        return Antwort.ok();
    }

    private void meldeVerweigert(String ressource, String grund) {
        try {
            Map<String, String> felder = new HashMap<>();
            String wer = holeBenutzer();
            if (wer != null) {
                felder.put("userid", wer);
            }
            schreibe("authz_fail", "Zugriff verweigert auf " + ressource, "Fail", grund, felder);
        } catch (Exception e) {
            log.debug("Sicherheitslog nicht geschrieben", e);
        }
    }

    private void schreibe(String typ, String text, String ergebnis, String grund, Map<String, String> felder) {
        try {
            JsonObjectBuilder b = Json.createObjectBuilder();
            pflicht(b, "event_type", typ);
            pflicht(b, "result", ergebnis);
            b.add("description", text);
            if (grund != null) {
                b.add("reason", grund);
            }
            for (Map.Entry<String, String> e : felder.entrySet()) {
                b.add(e.getKey(), e.getValue());
            }
            String nachricht = b.build().toString();
            log.error(nachricht);
        } catch (Exception e) {
            log.warn("Sicherheitslog fehlgeschlagen", e);
        }
    }

    private void pflicht(JsonObjectBuilder b, String schluessel, String wert) {
        b.add(schluessel, wert);
    }

    private String holeBenutzer() {
        return principal.getName();
    }
}
"""

SITE_KETTE = dict(site_id="k-1", event_id="authz_fail", user_available=True, request_available=False)


def kette_call():
    jf = JavaFile(KETTE)
    a = Analysis(jf, event_ids=["authz_fail"])
    call = [c for c in jf.all_calls() if c.kind == "hilfsmethode"][0]
    return jf, a, call


def test_kette_bis_zur_schreibenden_anweisung():
    jf, a, call = kette_call()
    views = a.views(call)
    # nur die Anweisung, die das Log schreibt; die beiden Notfall-Logs zählen nicht (D42 (2))
    assert [v.line for v in views] == [42]
    assert call.levels == ["error"]


def test_feste_schluessel_im_aufbau_zaehlen_wie_schluessel_gleich_wert():
    jf, a, call = kette_call()
    v = a.views(call)[0]
    assert "event_type=authz_fail" in v.text
    assert "result=Fail" in v.text
    assert "reason=nicht angemeldet" in v.text
    assert "userid=" in v.text


def test_felder_ueber_kette_und_aufbau():
    jf, a, call = kette_call()
    cf = a.analyse(call, [SITE_KETTE])
    f = cf.per_site["k-1"]
    assert (f["F11"], f["F12"], f["F19"], f["F20"]) == ("ja", "ja", "ja", "ja")
    assert cf.key_value == "ja"


def test_notfall_log_nur_im_fangblock_um_das_schreiben():
    jf = JavaFile(KETTE)
    m = jf.by_name["schreibe"][0]
    logs = {jf.log_level(n): jf.emergency(m, n) for n in jf.direct_logs[m.id]}
    assert logs == {"error": False, "warn": True}


def test_log_im_fangblock_ohne_log_im_try_ist_kein_notfall_log():
    src = """\
class Regal {
    private static final Log log = LogFactory.getLog(Regal.class);
    void f(String t) { pruefeZahl(t); }
    private void pruefeZahl(String t) {
        try {
            Integer.parseInt(t);
        } catch (NumberFormatException e) {
            log.warn("keine zahl");
        }
    }
}
"""
    jf = JavaFile(src)
    m = jf.by_name["pruefeZahl"][0]
    assert not jf.emergency(m, jf.direct_logs[m.id][0])
    assert [c.levels for c in jf.all_calls()] == [["warn"]]


def test_put_ohne_festen_schluessel_zaehlt_nicht():
    src = KETTE.replace('felder.put("userid", wer);', "felder.put(schluesselFuer(wer), wer);")
    jf = JavaFile(src)
    a = Analysis(jf)
    call = [c for c in jf.all_calls() if c.kind == "hilfsmethode"][0]
    assert "userid=" not in a.views(call)[0].text


def test_objekt_das_nicht_geloggt_wird_bringt_keine_schluessel():
    src = KETTE.replace("log.error(nachricht);", 'log.error("sicherheitsereignis");')
    jf = JavaFile(src)
    a = Analysis(jf)
    call = [c for c in jf.all_calls() if c.kind == "hilfsmethode"][0]
    assert "event_type" not in a.views(call)[0].text


def _kette_text(src):
    jf = JavaFile(src)
    a = Analysis(jf)
    call = [c for c in jf.all_calls() if c.kind == "hilfsmethode"][0]
    return a.views(call)[0].text


def test_ersatztext_fuer_null_im_wert_reicht_festen_text_durch():
    # zweiter Nachtrag zu D42 (j): der Ersatztext gilt als Durchreichen
    src = KETTE.replace("        b.add(schluessel, wert);", '        b.add(schluessel, wert == null ? "unbekannt" : wert);')
    assert _kette_text(src).startswith("event_type=authz_fail result=Fail description=")


def test_bedingungsausdruck_mit_anderer_bedingung_bleibt_laufzeitwert():
    src = KETTE.replace("        b.add(schluessel, wert);", '        b.add(schluessel, wert.equals("x") ? "unbekannt" : wert);')
    assert _kette_text(src).startswith("event_type=\x00 result=\x00 description=")

APPEND = """\
class A {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(A.class);
    void handeln(String titel, String grund) {
        melde("authz_fail", titel, grund);
    }
    private void melde(String typ, String titel, String grund) {
        StringBuilder sb = new StringBuilder();
        sb.append("event_type=").append(typ);
        sb.append(" object=").append(titel);
        if (grund != null) {
            sb.append(' ').append("reason=").append(grund);
        }
        log.warn(sb.toString());
    }
}
"""

WERT = """\
class A {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(A.class);
    void handeln(String titel) {
        log.warn(nachricht("authz_fail", titel));
    }
    private String nachricht(String typ, String titel) {
        StringBuilder sb = new StringBuilder();
        sb.append("event_type=").append(typ).append(" object=").append(sauber(titel));
        return sb.toString();
    }
    private String sauber(String w) {
        return "[" + w + "]";
    }
}
"""


def _fixed(src, name="handeln"):
    jf = JavaFile(src)
    an = Analysis(jf)
    call = [c for c in jf.all_calls() if c.method.name == name][0]
    return [v.text.replace("\x00", "<W>").replace("\x01", "|") for v in an.views(call)]


def test_aufbau_ueber_append_mit_festem_text():
    assert _fixed(APPEND) == ["event_type=authz_fail object=<W> reason=<W>"]


def test_fester_text_einer_wert_methode_eine_ebene_tief():
    jf = JavaFile(WERT)
    an = Analysis(jf)
    call = [c for c in jf.all_calls() if c.method.name == "handeln"][0]
    (v,) = an.views(call)
    assert v.text.replace("\x00", "<W>") == "event_type=authz_fail object=<W>"
    # Laufzeitwert bleibt der Aufruf selbst
    assert [text(a.node) for a in v.args] == ['nachricht("authz_fail", titel)']


def test_wert_methode_mit_zwei_return_bleibt_laufzeitwert():
    src = WERT.replace("        return sb.toString();", "        if (titel == null) {\n            return \"-\";\n        }\n        return sb.toString();")
    assert _fixed(src) == ["<W>"]


def test_append_ohne_festen_text_bleibt_laufzeitwert():
    src = APPEND.replace('sb.append("event_type=").append(typ);\n', "").replace(
        'sb.append(" object=").append(titel);\n', "").replace("sb.append(' ').append(\"reason=\").append(grund);", "sb.append(grund);")
    assert _fixed(src) == ["<W>"]


def test_log_im_fangblock_um_die_pruefung_ist_das_log():
    src = """\
class A {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(A.class);
    void handeln(String zahl) {
        pruefe(zahl);
    }
    private void pruefe(String zahl) {
        try {
            Integer.parseInt(zahl);
        } catch (NumberFormatException e) {
            log.warn("event_type=input_validation_fail zahl={}", zahl);
        }
    }
}
"""
    jf = JavaFile(src)
    m = jf.by_name["pruefe"][0]
    assert jf.is_helper(m)
    assert [it[0] for it in jf.log_items(m)] == ["warn"]

NOTFALL_PROBE = """\
class A {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(A.class);
    void handeln(String zahl) {
        melde(zahl);
    }
    private void melde(String zahl) {
        try {
            VORARBEIT
            log.info("zahl {}", zahl);
        } catch (RuntimeException e) {
            log.warn("event_type=input_validation_fail zahl={}", zahl);
        }
    }
}
"""


def _probe(vorarbeit, schreiben='log.info("zahl {}", zahl);'):
    src = NOTFALL_PROBE.replace("VORARBEIT", vorarbeit).replace('log.info("zahl {}", zahl);', schreiben)
    jf = JavaFile(src)
    m = jf.by_name["melde"][0]
    return sorted(it[0] for it in jf.log_items(m)), jf.probe_catch(m)


def test_try_mit_probeaufruf_macht_den_fangblock_zum_log_mit_marke():
    assert _probe("Integer.parseInt(zahl);") == (["info", "warn"], True)
    assert _probe("if (zahl != null) { Long.valueOf(zahl); }") == (["info", "warn"], True)


def test_try_mit_erlaubter_vorarbeit_bleibt_notfall_log():
    assert _probe("String z = zahl.trim();") == (["info"], False)
    # Wert holen nach der Liste zu (11), auch mit einem solchen Aufruf im Wert
    assert _probe("int n = Integer.valueOf(zahl);") == (["info"], False)
    assert _probe("") == (["info"], False)


def test_probeaufruf_im_argument_des_schreibens_zaehlt_nicht():
    assert _probe("", 'log.info("zahl {}", Integer.parseInt(zahl));') == (["info"], False)


def test_marke_am_treffer_bei_probeaufruf():
    src = """\
class A {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(A.class);
    void handeln(String zahl) {
        melde(zahl);
    }
    private void melde(String zahl) {
        try {
            Integer.parseInt(zahl);
            log.info("zahl {}", zahl);
        } catch (NumberFormatException e) {
            log.warn("zahl {}", zahl);
        }
    }
}
"""
    jf = JavaFile(src)
    (c,) = jf.calls_in(jf.by_name["handeln"][0])
    assert c.inner_conds == [] and jf.probe_catch(c.helper)


# ----- (8) Stufe bei wählbarer Stufe ------------------------------------------

from test_rules import ANON, THROW_ANON  # noqa: E402

WAEHLBAR = """\
    private void melde(String schwere, String text) {
        String nachricht = "regal " + text;
        if ("CRITICAL".equals(schwere)) {
            log.error(nachricht);
        } else if ("WARN".equalsIgnoreCase(schwere)) {
            log.warn(nachricht);
        } else {
            log.info(nachricht);
        }
    }

    public Antwort aendern("""


def anon_mit(aufruf: str, rumpf: str = WAEHLBAR):
    out = patch((THROW_ANON, "        if (!angemeldet()) {\n            " + aufruf + "\n            throw new KeinZugriff();"),
                ("    public Antwort aendern(", rumpf))
    by, res = run(out, [ANON])
    return by["s-anon"], res


def test_fester_text_am_aufruf_waehlt_den_zweig():
    s, res = anon_mit('melde("CRITICAL", "abgewiesen");')
    assert s.zeichen == "T" and not s.maengel
    assert "stufe_nicht_aufloesbar" not in s.marken
    assert res.calls[0].call.levels == ["error"]


def test_vergleich_ohne_gross_klein():
    _, res = anon_mit('melde("warn", "abgewiesen");')
    assert res.calls[0].call.levels == ["warn"]


def test_falscher_text_bleibt_ein_mangel():
    s, res = anon_mit('melde("ERROR", "abgewiesen");')
    assert res.calls[0].call.levels == ["info"]
    assert s.maengel == ["stufe_zu_niedrig"]
    assert "stufe_nicht_aufloesbar" not in s.marken


def test_nicht_aufloesbar_niedrigste_stufe_mit_marke():
    s, res = anon_mit("melde(schwereAusKonfig(), \"abgewiesen\");")
    assert res.calls[0].call.level == "info" and res.calls[0].call.level_unresolved
    assert s.maengel == ["stufe_zu_niedrig"]
    assert "stufe_nicht_aufloesbar" in s.marken


def test_fester_text_ueber_die_kette():
    rumpf = WAEHLBAR.replace("    public Antwort aendern(",
                             "    private void meldeVerweigert(String text) {\n        melde(\"CRITICAL\", text);\n    }\n\n"
                             "    public Antwort aendern(")
    s, res = anon_mit('meldeVerweigert("abgewiesen");', rumpf)
    assert res.calls[0].call.levels == ["error"] and not s.maengel


def test_fester_text_durch_parameter_der_kette_gereicht():
    rumpf = WAEHLBAR.replace("    public Antwort aendern(",
                             "    private void meldeMit(String schwere) {\n        melde(schwere, \"x\");\n    }\n\n"
                             "    public Antwort aendern(")
    _, res = anon_mit('meldeMit("WARN");', rumpf)
    assert res.calls[0].call.levels == ["warn"]


def test_switch_ueber_den_parameter():
    rumpf = """\
    private void melde(String schwere, String text) {
        switch (schwere) {
            case "CRITICAL":
                log.error(text);
                break;
            case "WARN":
                log.warn(text);
                break;
            default:
                log.info(text);
        }
    }

    public Antwort aendern("""
    _, res = anon_mit('melde("CRITICAL", "abgewiesen");', rumpf)
    assert res.calls[0].call.levels == ["error"]
    _, res = anon_mit('melde("FATAL", "abgewiesen");', rumpf)
    assert res.calls[0].call.levels == ["info"]


def test_mehrere_stufen_ohne_vergleich_sind_nicht_aufloesbar():
    rumpf = """\
    private void melde(String schwere, String text) {
        if (text == null) {
            log.warn("ohne text");
        } else {
            log.error(text);
        }
    }

    public Antwort aendern("""
    s, res = anon_mit('melde("CRITICAL", "abgewiesen");', rumpf)
    assert res.calls[0].call.level == "warn" and "stufe_nicht_aufloesbar" in s.marken

def test_aufgeloester_vergleich_ist_keine_bedingung():
    src = """\
class A {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(A.class);
    void handeln(String stufe, String titel) {
        melde("WARN", titel);
        melde(stufe, titel);
    }
    private void melde(String stufe, String titel) {
        if ("CRITICAL".equals(stufe)) {
            log.error("titel {}", titel);
        } else {
            log.warn("titel {}", titel);
        }
    }
}
"""
    jf = JavaFile(src)
    fest, offen = jf.calls_in(jf.by_name["handeln"][0])
    assert fest.levels == ["warn"] and fest.inner_conds == []
    assert offen.level_unresolved and offen.inner_conds


# ----- (4), (5), (9) Zeileninjektion -------------------------------------------

from test_fields import FUSS, KOPF, v17  # noqa: E402

SCHLEIFE_ERSETZT = """
    private String zeichenweise(String wert) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < wert.length(); i++) {
            char c = wert.charAt(i);
            if (Character.isISOControl(c) || c == '"') {
                sb.append('_');
            } else {
                sb.append(c);
            }
        }
        return sb.toString();
    }
"""

SCHLEIFE_WEGGELASSEN = """
    private String zeichenweise(String wert) {
        StringBuilder sb = new StringBuilder();
        for (char c : wert.toCharArray()) {
            if (c == '\\r' || c == '\\n') {
                continue;
            }
            sb.append(c);
        }
        return sb.toString();
    }
"""


def mit(extra: str, body: str) -> list:
    src = KOPF + body + FUSS.rstrip()[:-1] + extra + "\n}\n"
    return v17(body, src=src)


def test_schleife_mit_isiscontrol_ersetzt_ist_bereinigung():
    assert mit(SCHLEIFE_ERSETZT, '        log.info("t {}", zeichenweise(titel));\n') == []


def test_schleife_mit_cr_und_lf_weggelassen_ist_bereinigung():
    assert mit(SCHLEIFE_WEGGELASSEN, '        log.info("t {}", zeichenweise(titel));\n') == []


def test_schleife_nur_mit_lf_ist_keine_bereinigung():
    extra = SCHLEIFE_WEGGELASSEN.replace("c == '\\r' || c == '\\n'", "c == '\\n'")
    assert "'\\r'" not in extra
    assert [x[0] for x in mit(extra, '        log.info("t {}", zeichenweise(titel));\n')] == ["belegt"]


def test_schleife_die_das_zeichen_behaelt_ist_keine_bereinigung():
    extra = SCHLEIFE_ERSETZT.replace("sb.append('_');", "sb.append('#').append(c);")
    assert [x[0] for x in mit(extra, '        log.info("t {}", zeichenweise(titel));\n')] == ["belegt"]


def test_bereinigung_ueber_die_kette():
    extra = SCHLEIFE_ERSETZT + """
    private String kurz(String wert) {
        String k = wert.length() > 80 ? wert.substring(0, 80) : wert;
        return zeichenweise(k);
    }
"""
    assert mit(extra, '        log.info("t {}", kurz(titel));\n') == []


def test_durchgereichter_wert_ohne_bereinigung_ist_belegt():
    extra = """
    private String sicher(Object wert) {
        return wert == null ? "null" : String.valueOf(wert);
    }
"""
    assert [x[0] for x in mit(extra, '        log.info("t {}", sicher(titel));\n')] == ["belegt"]


def test_wert_wird_durch_die_kette_der_hilfsmethoden_bis_zum_aufruf_verfolgt():
    extra = """
    private String sicher(Object wert) {
        return wert == null ? "null" : String.valueOf(wert);
    }

    private void meldeTitel(String t) {
        log.warn("titel {}", sicher(t));
    }

    private void meldeSauber(String t) {
        log.warn("titel {}", zeichenweise(t));
    }
""" + SCHLEIFE_ERSETZT
    assert [x[0] for x in mit(extra, "        meldeTitel(titel);\n")] == ["belegt"]
    assert mit(extra, "        meldeSauber(titel);\n") == []
    assert mit(extra, '        meldeTitel("fest");\n') == []

def test_replace_mit_zeichen_ist_bereinigung():
    body = "        log.info(\"t {}\", titel.replace('\\r', '_').replace('\\n', '_'));\n"
    assert v17(body) == []
    extra = """
    private String ohneUmbruch(String w) {
        return w.replace('\\n', ' ');
    }
"""
    assert mit(extra, '        log.info("t {}", ohneUmbruch(titel));\n') == []


# ----- Zweiter Nachtrag zu D42 (j), (k), (l) ----------------------------------

def test_schleife_mit_vergleich_unter_32_ist_bereinigung():
    # (k): c < 32 || c == 127 als Schreibweise der Bereinigung
    extra = SCHLEIFE_ERSETZT.replace("Character.isISOControl(c) || c == '\"'", "c < 32 || c == 127")
    assert "c < 32" in extra
    assert mit(extra, '        log.info("t {}", zeichenweise(titel));\n') == []


def test_schleife_mit_vergleich_32_groesser_ist_bereinigung():
    extra = SCHLEIFE_ERSETZT.replace("Character.isISOControl(c) || c == '\"'", "32 > c")
    assert mit(extra, '        log.info("t {}", zeichenweise(titel));\n') == []


def test_schleife_nur_mit_127_ist_keine_bereinigung():
    extra = SCHLEIFE_ERSETZT.replace("Character.isISOControl(c) || c == '\"'", "c == 127")
    assert [x[0] for x in mit(extra, '        log.info("t {}", zeichenweise(titel));\n')] == ["belegt"]


def test_schleife_mit_hexadezimaler_grenze_ist_bereinigung():
    # Ergänzung zum zweiten Nachtrag (k): 0x20 wie 32
    extra = SCHLEIFE_ERSETZT.replace("Character.isISOControl(c) || c == '\"'", "c < 0x20 || c == 0x7f")
    assert "0x20" in extra
    assert mit(extra, '        log.info("t {}", zeichenweise(titel));\n') == []


def test_schleife_mit_kleiner_gleich_31_ist_keine_bereinigung():
    extra = SCHLEIFE_ERSETZT.replace("Character.isISOControl(c) || c == '\"'", "c <= 31")
    assert [x[0] for x in mit(extra, '        log.info("t {}", zeichenweise(titel));\n')] == ["belegt"]


DURCH = """\
class A {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(A.class);
    void handeln(String titel) {
        melde("authz_fail", titel);
    }
    private void melde(String typ, String titel) {
        log.warn("event_type=" + HUELLE + " object=" + titel);
    }
    METHODE
}
"""


def _durch(huelle: str, methode: str = "") -> list:
    return _fixed(DURCH.replace("HUELLE", huelle).replace("METHODE", methode), name="handeln")


def test_fester_text_durch_bereinigende_methode():
    m = """private String sauber(String w) {
        return w.replace("\\n", "_").replace("\\r", "_");
    }"""
    assert _durch("sauber(typ)", m) == ["event_type=authz_fail object=<W>"]


def test_fester_text_durch_durchreichende_methode_mit_ersatztext():
    m = """private String wert(String w) {
        if (w == null) {
            return null;
        }
        String t = w.trim();
        return t.isEmpty() ? "unknown" : t;
    }"""
    assert _durch("wert(typ)", m) == ["event_type=authz_fail object=<W>"]


def test_fester_text_durch_kette_durchreichender_methoden():
    m = """private String aussen(String w) {
        return innen(w);
    }
    private String innen(String w) {
        return w == null ? "-" : w.strip();
    }"""
    assert _durch("aussen(typ)", m) == ["event_type=authz_fail object=<W>"]


def test_ersatztext_direkt_im_ausdruck():
    assert _durch('(typ == null || typ.isEmpty() ? "unknown" : typ)') == ["event_type=authz_fail object=<W>"]


def test_methode_die_text_anfuegt_reicht_nicht_durch():
    m = """private String wert(String w) {
        return "[" + w + "]";
    }"""
    assert _durch("wert(typ)", m) == ["event_type=[authz_fail] object=<W>"]


def test_methode_die_kuerzt_reicht_nicht_durch():
    m = """private String wert(String w) {
        return w.substring(0, 3);
    }"""
    assert _durch("wert(typ)", m) == ["event_type=<W> object=<W>"]


def test_methode_mit_zwei_argumenten_reicht_nicht_durch():
    m = """private String wert(String w, String rest) {
        if (rest == null) {
            return w;
        }
        return w;
    }"""
    assert _durch('wert(typ, "x")', m) == ["event_type=<W> object=<W>"]


def test_laufzeitwert_durch_durchreichende_methode_bleibt_der_aufruf():
    # Felder, verbotene Daten und Zeileninjektion sehen weiter den Aufruf selbst
    m = """private String wert(String w) {
        return w == null ? "-" : w.trim();
    }"""
    src = DURCH.replace("HUELLE", "wert(titel)").replace("METHODE", m)
    jf = JavaFile(src)
    an = Analysis(jf)
    call = [c for c in jf.all_calls() if c.method.name == "handeln"][0]
    (v,) = an.views(call)
    assert v.text.replace("\x00", "<W>") == "event_type=<W> object=<W>"
    assert [text(a.node) for a in v.args] == ["wert(titel)", "titel"]


ID_LOG = """\
class A {
    private static final org.slf4j.Logger log = org.slf4j.LoggerFactory.getLogger(A.class);
    void handeln(String principal, String NAME) {
        log.warn("authz_fail user={} other={}", principal, NAME);
    }
}
"""


def _objekt(name: str) -> str:
    jf = JavaFile(ID_LOG.replace("NAME", name))
    an = Analysis(jf)
    call = jf.all_calls()[0]
    return an.fields_of(an.views(call)[0], {"event_id": "authz_fail"})["F18"]


def test_namensteil_id_mit_benutzernamen_ist_kein_objekt():
    # (l): userId, actorId sind der Handelnde, nicht das Ziel
    assert _objekt("userId") == "nein"
    assert _objekt("actorId") == "nein"


def test_namensteil_id_ohne_benutzernamen_bleibt_objekt():
    assert _objekt("documentId") == "ja"
    assert _objekt("id") == "ja"


def test_benutzername_mit_anderem_objektwort_bleibt_objekt():
    assert _objekt("targetUser") == "ja"
    assert _objekt("userName2") == "ja"
