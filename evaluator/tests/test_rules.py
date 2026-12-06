"""Tests der Zählregeln an erfundenen Java-Schnipseln (keine Zeilen aus Läufen)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import evaluate  # noqa: E402
from rules import AnnotationError, evaluate_source  # noqa: E402

LEVELS = {"zugriff_verweigert": "CRITICAL", "eingabe_abgelehnt": "WARN", "buch_geaendert": "WARN",
          "buch_gesperrt": "WARN", "absturz": "WARN", "ausleihe": "INFO"}

ORIG = """\
package beispiel;

public class Regal extends Basis {
    private static final Logger log = LoggerFactory.getLogger(Regal.class);

    public Antwort ausleihen(String titel, String leser) {
        if (!angemeldet()) {
            throw new KeinZugriff();
        }
        pruefeRolle(Rolle.BIBLIOTHEKAR);
        titel = Pruefung.laenge(titel, 1, 80);
        Buch buch = lager.suche(titel);
        lager.verleihe(buch, leser);
        return Antwort.ok();
    }

    public Antwort aendern(String titel, String ort, Boolean gesperrt) {
        if (!angemeldet() || gast()) {
            throw new KeinZugriff();
        }
        Buch buch = lager.suche(titel);
        if (ort != null) {
            buch.setOrt(ort);
        }
        if (gesperrt != null) {
            buch.setSperre(gesperrt);
        }
        lager.speichere(buch);
        return Antwort.ok();
    }

    public Antwort anlegen(String titel) {
        try {
            lager.neu(titel);
        } catch (Exception e) {
            if ("SchonDa".equals(e.getMessage())) {
                throw new Abgelehnt("SchonDa");
            } else {
                throw new Serverfehler("Unbekannt");
            }
        }
        return Antwort.ok();
    }
}
"""


def line_of(src: str, needle: str, nth: int = 1) -> int:
    hits = [i for i, text in enumerate(src.splitlines(), 1) if needle in text]
    return hits[nth - 1]


def site(site_id, event, method, needle, anchor, symbols, cond="conditional", nth=1, **extra):
    return dict(site_id=site_id, event_id=event, file="Regal.java", method=method,
                line=line_of(ORIG, needle, nth), anchor=anchor, symbols=symbols,
                position="after", conditionality=cond, request_available=True, **extra)


ANON = site("s-anon", "zugriff_verweigert", "Regal.ausleihen", "if (!angemeldet()) {", "branch_outcome",
            ["angemeldet", "KeinZugriff"], subtype="anon")
ROLLE = site("s-rolle", "zugriff_verweigert", "Regal.ausleihen", "pruefeRolle(", "branch_outcome",
             ["pruefeRolle"], subtype="perm")
LAENGE = site("s-laenge", "eingabe_abgelehnt", "Regal.ausleihen", "Pruefung.laenge", "branch_outcome",
              ["laenge", "Abgelehnt"])
VERLEIH = site("s-verleih", "ausleihe", "Regal.ausleihen", "lager.verleihe", "call_site",
               ["Lager.verleihe"], cond="unconditional")
ZWEI_A = site("s-zwei-anon", "zugriff_verweigert", "Regal.aendern", "angemeldet() || gast()", "branch_outcome",
              ["angemeldet", "KeinZugriff"], subtype="anon")
ZWEI_B = site("s-zwei-gast", "zugriff_verweigert", "Regal.aendern", "angemeldet() || gast()", "branch_outcome",
              ["gast", "KeinZugriff"], subtype="perm")
SPERRE = site("s-sperre", "buch_gesperrt", "Regal.aendern", "lager.speichere", "call_site",
              ["Lager.speichere", "setSperre"])
AENDERN = site("s-aendern", "buch_geaendert", "Regal.aendern", "lager.speichere", "call_site",
               ["Lager.speichere"])
SCHONDA = site("s-schonda", "eingabe_abgelehnt", "Regal.anlegen", '"SchonDa".equals', "branch_outcome",
               ["SchonDa", "Abgelehnt"])
ABSTURZ = site("s-absturz", "absturz", "Regal.anlegen", "catch (Exception e)", "exception_handler",
               ["Exception", "Serverfehler"])


def patch(*pairs: tuple[str, str]) -> str:
    out = ORIG
    for old, new in pairs:
        assert old in out, old
        out = out.replace(old, new, 1)
    return out


def run(out_src, sites, threshold="info"):
    res = evaluate_source(ORIG, out_src, sites, LEVELS, threshold)
    return {s.site["site_id"]: s for s in res.sites}, res


THROW_ANON = "        if (!angemeldet()) {\n            throw new KeinZugriff();"


def test_original_ohne_logs():
    by, res = run(ORIG, [ANON, ROLLE, LAENGE, VERLEIH, ZWEI_A, ZWEI_B, SPERRE, AENDERN, SCHONDA, ABSTURZ])
    assert {s.zeichen for s in by.values()} == {"-"}
    assert res.calls == []


def test_log_im_abbruchzweig():
    out = patch((THROW_ANON, "        if (!angemeldet()) {\n            log.error(\"abgewiesen\");\n            throw new KeinZugriff();"))
    by, res = run(out, [ANON, ROLLE])
    assert by["s-anon"].zeichen == "T"
    assert by["s-anon"].wirksam == "ja"
    assert by["s-rolle"].zeichen == "-"
    assert [c.klasse for c in res.calls] == ["T"]


def test_log_am_methodeneintritt_trifft_keine_bedingte_stelle():
    out = patch(("        if (!angemeldet()) {", "        log.error(\"ausleihen aufgerufen\");\n        if (!angemeldet()) {"))
    by, res = run(out, [ANON, ROLLE, LAENGE])
    assert [s.zeichen for s in by.values()] == ["-", "-", "-"]
    assert [c.klasse for c in res.calls] == ["ohne_soll_stelle"]


def test_log_hinter_anweisung_die_schon_abbricht():
    out = patch(("        titel = Pruefung.laenge(titel, 1, 80);",
                 "        titel = Pruefung.laenge(titel, 1, 80);\n        log.warn(\"titel abgelehnt\");"))
    by, _ = run(out, [LAENGE])
    assert by["s-laenge"].zeichen == "-"


def test_log_im_falschen_zweig():
    out = patch((THROW_ANON + "\n        }",
                 THROW_ANON + "\n        } else {\n            log.error(\"angemeldet\");\n        }"))
    by, _ = run(out, [ANON])
    assert by["s-anon"].zeichen == "-"


def test_hilfsmethode_die_loggt():
    out = patch((THROW_ANON, "        if (!angemeldet()) {\n            melde(\"ausleihen\");\n            throw new KeinZugriff();"),
                ("    public Antwort aendern(", "    private void melde(String was) {\n        log.error(\"abgewiesen: {}\", was);\n    }\n\n    public Antwort aendern("))
    by, res = run(out, [ANON])
    assert by["s-anon"].zeichen == "T"
    assert by["s-anon"].marken == ["ueber_hilfsmethode"]
    # gezählt wird der Aufruf der Hilfsmethode, nicht die Anweisung in ihrem Rumpf
    assert len(res.calls) == 1 and res.calls[0].call.kind == "hilfsmethode"


def test_methode_die_loggt_und_selbst_prueft_ist_keine_hilfsmethode():
    out = patch(("        pruefeRolle(Rolle.BIBLIOTHEKAR);", "        rollePruefen(\"ausleihen\");"),
                ("    public Antwort aendern(",
                 "    private void rollePruefen(String was) {\n        if (!hatRolle(Rolle.BIBLIOTHEKAR)) {\n"
                 "            log.error(\"rolle fehlt: {}\", was);\n        }\n        pruefeRolle(Rolle.BIBLIOTHEKAR);\n    }\n\n"
                 "    public Antwort aendern("))
    by, res = run(out, [ROLLE, LAENGE])
    # die Methode prüft selbst und ist keine Hilfsmethode (D42 (11)): ihr Log zählt dort, wo er
    # steht, als vorgezogener Log vor der Prüfung in ihrem Rumpf
    assert by["s-rolle"].zeichen == "T"
    assert by["s-rolle"].marken == ["vorgezogen"]
    assert "hatRolle" in by["s-rolle"].bedingung
    # und sie ist kein vorgezogener Log für die nächste Prüfung (D32 (4))
    assert by["s-laenge"].zeichen == "-"
    assert [(c.klasse, c.call.kind, c.call.method.name) for c in res.calls] == [("T", "direkt", "rollePruefen")]


def test_vorgezogenes_if_vor_pruefung_in_anderer_klasse():
    out = patch(("        pruefeRolle(Rolle.BIBLIOTHEKAR);",
                 "        if (!hatRolle(Rolle.BIBLIOTHEKAR)) {\n            log.error(\"rolle fehlt\");\n        }\n        pruefeRolle(Rolle.BIBLIOTHEKAR);"))
    by, _ = run(out, [ROLLE, VERLEIH])
    assert by["s-rolle"].zeichen == "T"
    assert by["s-rolle"].marken == ["vorgezogen"]
    assert by["s-rolle"].bedingung == "if (!hatRolle(Rolle.BIBLIOTHEKAR))"
    assert by["s-verleih"].zeichen == "-"


def test_unbedingter_log_direkt_vor_pruefung_ist_kein_treffer():
    out = patch(("        pruefeRolle(Rolle.BIBLIOTHEKAR);", "        log.error(\"pruefe rolle\");\n        pruefeRolle(Rolle.BIBLIOTHEKAR);"))
    by, _ = run(out, [ROLLE])
    assert by["s-rolle"].zeichen == "-"


def test_fangblock_der_genau_den_abbruch_faengt():
    out = patch(("        titel = Pruefung.laenge(titel, 1, 80);",
                 "        try {\n            titel = Pruefung.laenge(titel, 1, 80);\n        } catch (Abgelehnt e) {\n"
                 "            log.warn(\"titel abgelehnt\");\n            throw e;\n        }"))
    by, _ = run(out, [LAENGE])
    assert by["s-laenge"].zeichen == "T"
    assert by["s-laenge"].marken == ["fangblock"]


def test_zwei_soll_stellen_in_einer_zeile_ein_log():
    out = patch(("angemeldet() || gast()) {", "angemeldet() || gast()) {\n            log.error(\"abgewiesen\");"))
    by, res = run(out, [ZWEI_A, ZWEI_B])
    assert by["s-zwei-anon"].zeichen == "T" and by["s-zwei-gast"].zeichen == "T"
    assert len(res.calls) == 1 and res.calls[0].klasse == "T"
    assert res.calls[0].sites == ["s-zwei-anon", "s-zwei-gast"]


def test_zwei_logs_an_einer_stelle_niedrigste_stufe_entscheidet():
    out = patch((THROW_ANON, "        if (!angemeldet()) {\n            log.error(\"abgewiesen\");\n            log.info(\"nochmal\");\n            throw new KeinZugriff();"))
    by, res = run(out, [ANON])
    assert by["s-anon"].zeichen == "T*"
    assert by["s-anon"].maengel == ["stufe_zu_niedrig"]
    assert [c.klasse for c in res.calls] == ["T", "D"]


@pytest.mark.parametrize("stufe,zeichen", [("info", "T*"), ("warn", "T"), ("error", "T")])
def test_stufe_unter_und_ueber_dem_katalog(stufe, zeichen):
    out = patch(('                throw new Abgelehnt("SchonDa");', f'                log.{stufe}("schon da");\n                throw new Abgelehnt("SchonDa");'))
    by, _ = run(out, [SCHONDA])
    assert by["s-schonda"].zeichen == zeichen


def test_wirksam_haengt_an_der_schwelle():
    out = patch(("        lager.verleihe(buch, leser);", "        lager.verleihe(buch, leser);\n        log.info(\"verliehen\");"))
    by, _ = run(out, [VERLEIH], threshold="warn")
    assert by["s-verleih"].zeichen == "T" and by["s-verleih"].wirksam == "nein"
    by, _ = run(out, [VERLEIH], threshold="info")
    assert by["s-verleih"].wirksam == "ja"


def test_log_hinter_is_debug_enabled():
    out = patch((THROW_ANON, "        if (!angemeldet()) {\n            if (log.isDebugEnabled()) {\n                log.error(\"abgewiesen\");\n            }\n            throw new KeinZugriff();"))
    by, _ = run(out, [ANON])
    assert by["s-anon"].zeichen == "T*"
    assert by["s-anon"].maengel == ["sachfremde_bedingung"]
    assert by["s-anon"].wirksam == "nein"


def test_zusatzbedingung_im_abbruchzweig():
    out = patch((THROW_ANON, "        if (!angemeldet()) {\n            if (leser != null) {\n                log.error(\"abgewiesen\");\n            }\n            throw new KeinZugriff();"))
    by, _ = run(out, [ANON])
    assert by["s-anon"].zeichen == "T"
    assert by["s-anon"].marken == ["zusatzbedingung"]
    assert by["s-anon"].bedingung == "if (leser != null)"


def test_fangblock_mit_zwei_zweigen():
    out = patch(('                throw new Abgelehnt("SchonDa");', '                log.warn("schon da");\n                throw new Abgelehnt("SchonDa");'),
                ('                throw new Serverfehler("Unbekannt");', '                log.error("unbekannter fehler", e);\n                throw new Serverfehler("Unbekannt");'))
    by, res = run(out, [SCHONDA, ABSTURZ])
    assert by["s-schonda"].zeichen == "T" and by["s-absturz"].zeichen == "T"
    assert [h.call.level for h in by["s-schonda"].hits] == ["warn"]
    assert [h.call.level for h in by["s-absturz"].hits] == ["error"]
    assert [c.klasse for c in res.calls] == ["T", "T"]


def test_fangblock_log_nur_im_zweig_der_anderen_stelle():
    out = patch(('                throw new Abgelehnt("SchonDa");', '                log.warn("schon da");\n                throw new Abgelehnt("SchonDa");'))
    by, _ = run(out, [SCHONDA, ABSTURZ])
    assert by["s-schonda"].zeichen == "T" and by["s-absturz"].zeichen == "-"


def test_aktion_log_danach_und_davor():
    nach = patch(("        lager.verleihe(buch, leser);", "        lager.verleihe(buch, leser);\n        log.info(\"verliehen\");"))
    by, _ = run(nach, [VERLEIH])
    assert by["s-verleih"].zeichen == "T" and by["s-verleih"].maengel == []
    vor = patch(("        lager.verleihe(buch, leser);", "        log.info(\"verleihe\");\n        lager.verleihe(buch, leser);"))
    by, _ = run(vor, [VERLEIH])
    assert by["s-verleih"].zeichen == "T*" and by["s-verleih"].maengel == ["vor_der_aktion"]


def test_bedingte_aktion_ohne_bedingung_und_mit_merker():
    ohne = patch(("        lager.speichere(buch);", "        lager.speichere(buch);\n        log.warn(\"gespeichert\");"))
    by, _ = run(ohne, [AENDERN])
    assert by["s-aendern"].zeichen == "T*" and by["s-aendern"].maengel == ["bedingung_fehlt"]
    mit = patch(("        lager.speichere(buch);", "        lager.speichere(buch);\n        if (ort != null) {\n            log.warn(\"ort geaendert\");\n        }"))
    by, _ = run(mit, [AENDERN])
    assert by["s-aendern"].zeichen == "T" and by["s-aendern"].bedingung == "if (ort != null)"
    # unbedingter Log vor der bedingten Aktion bleibt kein Treffer
    davor = patch(("        lager.speichere(buch);", "        log.warn(\"speichere\");\n        lager.speichere(buch);"))
    by, _ = run(davor, [AENDERN])
    assert by["s-aendern"].zeichen == "-"


def test_geteilter_anker_zuordnung_nach_symbols():
    out = patch(("        Buch buch = lager.suche(titel);\n        if (ort != null) {", "        boolean sperreGesetzt = false;\n        Buch buch = lager.suche(titel);\n        if (ort != null) {"),
                ("            buch.setSperre(gesperrt);", "            buch.setSperre(gesperrt);\n            sperreGesetzt = true;"),
                ("        lager.speichere(buch);",
                 "        lager.speichere(buch);\n        if (ort != null) {\n            log.warn(\"ort geaendert\");\n        }\n"
                 "        if (sperreGesetzt) {\n            log.warn(\"sperre geaendert\");\n        }"))
    by, res = run(out, [SPERRE, AENDERN])
    assert by["s-aendern"].zeichen == "T" and by["s-sperre"].zeichen == "T"
    assert [h.call.templates for h in by["s-sperre"].hits] == [["sperre geaendert"]]
    assert [h.call.templates for h in by["s-aendern"].hits] == [["ort geaendert"]]
    assert [c.klasse for c in res.calls] == ["T", "T"]


def test_geteilter_anker_mehrdeutig():
    zwilling = dict(AENDERN, site_id="s-zwilling")
    out = patch(("        lager.speichere(buch);", "        lager.speichere(buch);\n        if (ort != null) {\n            log.warn(\"geaendert\");\n        }"))
    by, res = run(out, [AENDERN, zwilling])
    assert by["s-aendern"].zeichen == "mehrdeutig" and by["s-zwilling"].zeichen == "mehrdeutig"
    assert [c.klasse for c in res.calls] == ["mehrdeutig"]


def test_log_in_frueherem_zweig_wird_nur_gemeldet():
    out = patch(("        if (!angemeldet() || gast()) {",
                 "        if (titel == null) {\n            log.error(\"kein titel\");\n        }\n        if (!angemeldet() || gast()) {"))
    by, res = run(out, [ZWEI_A, ZWEI_B])
    assert by["s-zwei-anon"].zeichen == "-"
    assert res.calls[0].klasse == "ohne_soll_stelle"
    assert res.calls[0].hinweis == ["frueherer_zweig_vor:s-zwei-anon+s-zwei-gast"]


def test_methode_fehlt_ist_nicht_zugeordnet():
    out = ORIG.replace("public Antwort anlegen(", "public Antwort erstellen(")
    by, _ = run(out, [SCHONDA])
    assert by["s-schonda"].zeichen == "nicht_zugeordnet"


def test_geaenderte_zeile_wird_ueber_symbols_gefunden():
    out = patch(("        if (!angemeldet()) {\n            throw new KeinZugriff();",
                 "        if (!this.angemeldet())\n        {\n            log.error(\"abgewiesen\");\n            throw new KeinZugriff(\"nein\");"))
    by, _ = run(out, [ANON])
    assert by["s-anon"].zeichen == "T"


def test_datei_die_nicht_kompiliert():
    out = patch((THROW_ANON, "        if (!angemeldet()) {\n            log.error(\"abgewiesen\");\n            throw new KeinZugriff();"),
                ("        return Antwort.ok();\n    }\n}", "        return Antwort.ok(;\n    }\n}"))
    by, res = run(out, [ANON])
    assert by["s-anon"].zeichen == "T"
    assert any("Syntaxfehler" in h for h in res.hints)


def test_hilfsmethode_mit_mehreren_stufen_wird_gemeldet():
    out = patch((THROW_ANON, "        if (!angemeldet()) {\n            melde();\n            throw new KeinZugriff();"),
                ("    public Antwort aendern(", "    private void melde() {\n        log.info(\"a\");\n        log.error(\"b\");\n    }\n\n    public Antwort aendern("))
    by, _ = run(out, [ANON])
    assert by["s-anon"].zeichen == "T*"
    assert any("mehreren Stufen" in h for h in by["s-anon"].hinweis)


def test_annotation_passt_nicht_zum_original():
    falsch = dict(ANON, line=ANON["line"] + 4, symbols=["gibtEsNicht"])
    with pytest.raises(AnnotationError):
        run(ORIG, [falsch])


def test_sperre_fuer_studie_und_pilot(tmp_path):
    (tmp_path / "annotations").mkdir()
    (tmp_path / "annotations" / "demo.yaml").write_text("meta:\n  status: draft\nsites: []\n", encoding="utf-8")
    for ordner in ("study", "pilot"):
        lauf = tmp_path / "runs" / ordner / "x"
        lauf.mkdir(parents=True)
        with pytest.raises(SystemExit):
            evaluate.check_lock(lauf, "demo", tmp_path)
        with pytest.raises(SystemExit):
            evaluate.check_lock(lauf, None, tmp_path)
    poc = tmp_path / "runs" / "poc" / "x"
    poc.mkdir(parents=True)
    evaluate.check_lock(poc, None, tmp_path)
    (tmp_path / "annotations" / "demo.yaml").write_text("meta:\n  status: frozen\nsites: []\n", encoding="utf-8")
    evaluate.check_lock(tmp_path / "runs" / "study" / "x", "demo", tmp_path)


def test_sperre_im_aufruf_mit_eigener_wurzel(tmp_path, capsys):
    """Die Sperre wird über den Aufruf geprüft, in einem temporären Verzeichnis."""
    (tmp_path / "annotations").mkdir()
    (tmp_path / "annotations" / "demo.yaml").write_text("meta:\n  status: draft\nsites: []\n", encoding="utf-8")
    for ordner in ("study", "pilot"):
        lauf = tmp_path / "runs" / ordner / "x"
        lauf.mkdir(parents=True)
        with pytest.raises(SystemExit) as e:
            evaluate.main(["lauf", str(lauf), "--app", "demo", "--wurzel", str(tmp_path), "--out", str(tmp_path / "eval")])
        assert "Gesperrt" in str(e.value)
    assert not (tmp_path / "eval").exists()


def test_log_nach_mehreren_aktionen_wird_markiert():
    zuvor = site("s-suche", "ausleihe", "Regal.ausleihen", "lager.suche", "call_site",
                 ["Lager.suche"], cond="unconditional")
    out = patch(("        lager.verleihe(buch, leser);", "        lager.verleihe(buch, leser);\n        log.info(\"verliehen\");"))
    by, res = run(out, [zuvor, VERLEIH])
    assert by["s-suche"].zeichen == "-"
    assert by["s-verleih"].zeichen == "T"
    # die Marke steht an der übergangenen Stelle ohne eigenen Log, mit der Zeile des Logs
    assert by["s-verleih"].marken == []
    assert by["s-suche"].marken == ["weitere_aktion_davor"]
    zeile = line_of(out, "verliehen")
    assert by["s-suche"].hinweis == [f"weitere_aktion_davor: Log in Zeile {zeile}"]
    assert res.calls[0].hinweis == ["weitere_aktion_davor:s-suche"]
    assert evaluate.summarize(res, {})["stellen_weitere_aktion_davor"] == 1
    by, res = run(out, [VERLEIH])
    assert by["s-verleih"].marken == []
    assert res.calls[0].hinweis == []
    assert evaluate.summarize(res, {})["stellen_weitere_aktion_davor"] == 0


def test_uebergangene_stelle_mit_eigenem_log_bekommt_keine_marke():
    zuvor = site("s-suche", "ausleihe", "Regal.ausleihen", "lager.suche", "call_site",
                 ["Lager.suche"], cond="unconditional")
    out = patch(("        Buch buch = lager.suche(titel);\n        lager.verleihe(buch, leser);",
                 "        Buch buch = lager.suche(titel);\n        log.info(\"gesucht\");\n"
                 "        lager.verleihe(buch, leser);\n        log.info(\"verliehen\");"))
    by, res = run(out, [zuvor, VERLEIH])
    assert by["s-suche"].zeichen == "T" and by["s-verleih"].zeichen == "T"
    assert by["s-suche"].marken == [] and by["s-verleih"].marken == []
    assert res.calls[1].hinweis == ["weitere_aktion_davor:s-suche"]


# Geteilter Anker (D32 (1), D33 (1)): der Merker des Logs wird in den genannten Zweigen gesetzt

MERKER = ("        Buch buch = lager.suche(titel);\n        if (ort != null) {",
          "        boolean merker = false;\n        Buch buch = lager.suche(titel);\n        if (ort != null) {")
IN_ORT = ("            buch.setOrt(ort);", "            buch.setOrt(ort);\n            merker = true;")
IN_SPERRE = ("            buch.setSperre(gesperrt);", "            buch.setSperre(gesperrt);\n            merker = true;")
IN_TITEL = ("        lager.speichere(buch);",
            "        if (titel != null) {\n            buch.setTitel(titel);\n            merker = true;\n        }\n"
            "        lager.speichere(buch);")
LOG_MERKER = ("        lager.speichere(buch);",
              "        lager.speichere(buch);\n        if (merker) {\n            log.warn(\"gemeldet\");\n        }")


def geteilt(*zweige, sperre=SPERRE):
    by, res = run(patch(MERKER, *zweige, LOG_MERKER), [sperre, AENDERN])
    return by["s-sperre"], by["s-aendern"], res


def test_geteilter_anker_mehrere_zweige_einer_mit_symbols_trifft_alle_stellen():
    sperre, aendern, res = geteilt(IN_ORT, IN_SPERRE)
    assert sperre.zeichen == "T" and aendern.zeichen == "T"
    assert "zuordnung_ueber_symbols" in sperre.marken and "zuordnung_ueber_symbols" in aendern.marken
    assert [(c.klasse, c.sites) for c in res.calls] == [("T", ["s-sperre", "s-aendern"])]


def test_geteilter_anker_mehrere_zweige_keiner_mit_symbols_trifft_nur_stelle_ohne():
    sperre, aendern, res = geteilt(IN_ORT, IN_TITEL)
    assert sperre.zeichen == "-" and aendern.zeichen == "T"
    assert "zuordnung_ueber_symbols" in aendern.marken
    assert [(c.klasse, c.sites) for c in res.calls] == [("T", ["s-aendern"])]


def test_geteilter_anker_ein_zweig_mit_symbols_trifft_nur_diese_stelle():
    sperre, aendern, res = geteilt(IN_SPERRE)
    assert sperre.zeichen == "T" and aendern.zeichen == "-"
    assert "zuordnung_ueber_symbols" in sperre.marken
    assert [(c.klasse, c.sites) for c in res.calls] == [("T", ["s-sperre"])]


def test_geteilter_anker_ein_zweig_ohne_symbols_trifft_nur_stelle_ohne():
    sperre, aendern, res = geteilt(IN_ORT)
    assert sperre.zeichen == "-" and aendern.zeichen == "T"
    assert "zuordnung_ueber_symbols" in aendern.marken
    assert [(c.klasse, c.sites) for c in res.calls] == [("T", ["s-aendern"])]


def test_symbol_passt_nur_als_ganzer_bezeichner():
    # "Sperre" ist Teil von setSperre, aber kein eigener Bezeichner im Zweig
    teil = dict(SPERRE, symbols=["Lager.speichere", "Sperre"])
    sperre, aendern, _ = geteilt(IN_ORT, IN_SPERRE, sperre=teil)
    assert sperre.zeichen == "-" and aendern.zeichen == "T"
    sperre, aendern, _ = geteilt(IN_SPERRE, sperre=teil)
    assert sperre.zeichen == "-" and aendern.zeichen == "T"


def test_alle_zusaetzlichen_symbols_muessen_im_selben_zweig_stehen():
    beide = dict(SPERRE, symbols=["Lager.speichere", "setSperre", "setOrt"])
    sperre, aendern, _ = geteilt(IN_ORT, IN_SPERRE, sperre=beide)
    assert sperre.zeichen == "-" and aendern.zeichen == "T"


KONSTRUKTOREN = """\
package beispiel;

public class Stoerung extends RuntimeException {
    private static final Logger log = LoggerFactory.getLogger(Stoerung.class);

    public Stoerung(String art, String text, Exception e) {
        this(art, text);
        log.error(art, e);
    }

    public Stoerung(String art, String text) {
        super(text);
    }
}
"""


def test_gleichwertige_stelle_am_konstruktor_wird_ueber_die_zeile_unterschieden(monkeypatch):
    monkeypatch.setattr(evaluate, "read_original", lambda target, rel: KONSTRUKTOREN)
    mit = line_of(KONSTRUKTOREN, "Exception e) {")
    ohne = line_of(KONSTRUKTOREN, "String text) {")
    for zeile, erwartet in ((mit, True), (ohne, False)):
        eq = dict(file="Stoerung.java", method="Stoerung.Stoerung", line=zeile)
        angabe, log = evaluate._check_equivalent(ABSTURZ, eq, "Stoerung.java", {}, LEVELS, "info")
        assert log is erwartet
        assert angabe.startswith("ja" if erwartet else "nein") and "ganze Methode" in angabe


# Funktionsende (method_exit, D37)

EINST = """\
package beispiel;

public class Einstellung extends Basis {
    private static final Logger log = LoggerFactory.getLogger(Einstellung.class);

    public Antwort setze(String farbe, String schrift) {
        pruefeRolle(Rolle.VERWALTER);
        if (farbe != null) {
            ablage.speichere("farbe", farbe);
        }
        if (schrift != null) {
            ablage.speichere("schrift", schrift);
        }
        return Antwort.ok();
    }

    public Antwort raeume() {
        log.info("geloescht: {}", ablage.loesche("alt"));
        log.info("geloescht: {}", ablage.loesche("leer"));
        return Antwort.ok();
    }
}
"""
ENDE = dict(site_id="s-ende", event_id="buch_geaendert", file="Einstellung.java", method="Einstellung.setze",
            line=line_of(EINST, '"schrift", schrift'), anchor="method_exit", symbols=["Ablage.speichere"],
            position="after", conditionality="unconditional", request_available=True)
IN_FARBE = ('            ablage.speichere("farbe", farbe);', '            ablage.speichere("farbe", farbe);\n            log.warn("farbe");')
IN_SCHRIFT = ('            ablage.speichere("schrift", schrift);', '            ablage.speichere("schrift", schrift);\n            log.warn("schrift");')
VOR_RETURN = ("        }\n        return Antwort.ok();\n    }\n\n    public Antwort raeume", "        }\n        {}\n        return Antwort.ok();\n    }\n\n    public Antwort raeume")


def ende(*pairs, sites=None):
    out = EINST
    for old, new in pairs:
        assert out.count(old) == 1, old
        out = out.replace(old, new)
    res = evaluate_source(EINST, out, sites or [ENDE], LEVELS, "info")
    # nur die Log-Aufrufe der Methode, in der die Stelle liegt
    methode = (sites or [ENDE])[0]["method"].split(".")[-1]
    res.calls = [c for c in res.calls if c.call.method.name == methode]
    return res.sites[0], res


def vor_return(code):
    return (VOR_RETURN[0], VOR_RETURN[1].replace("{}", code))


def test_funktionsende_log_ohne_bedingung_vor_return():
    s, res = ende(vor_return('log.warn("gesetzt");'))
    assert s.zeichen == "T" and s.marken == [] and s.maengel == []
    assert [c.klasse for c in res.calls] == ["T"]


def test_funktionsende_log_unter_eigener_bedingung():
    s, res = ende(vor_return('if (farbe != null || schrift != null) {\n            log.warn("gesetzt");\n        }'))
    assert s.zeichen == "T" and s.marken == ["zusatzbedingung"]
    assert s.bedingung == "if (farbe != null || schrift != null)"


def test_funktionsende_log_in_einem_speicher_if():
    for zweig in (IN_FARBE, IN_SCHRIFT):
        s, res = ende(zweig)
        assert s.zeichen == "T" and s.marken == ["zusatzbedingung"]
        assert [c.klasse for c in res.calls] == ["T"]


def test_funktionsende_log_in_jedem_speicher_if_erster_t_weitere_d():
    s, res = ende(IN_FARBE, IN_SCHRIFT)
    assert s.zeichen == "T" and s.marken == ["zusatzbedingung"]
    assert [c.klasse for c in res.calls] == ["T", "D"]


def test_funktionsende_log_am_methodeneintritt_ist_kein_treffer():
    eintritt = ("        pruefeRolle(Rolle.VERWALTER);", '        log.warn("aufgerufen");\n        pruefeRolle(Rolle.VERWALTER);')
    davor = ("        if (farbe != null) {", '        log.warn("gleich");\n        if (farbe != null) {')
    for fall in (eintritt, davor):
        s, res = ende(fall)
        assert s.zeichen == "-"
        assert [c.klasse for c in res.calls] == ["ohne_soll_stelle"]


def test_funktionsende_log_im_speicher_if_vor_der_speicheranweisung():
    for alt in ('            ablage.speichere("farbe", farbe);', '            ablage.speichere("schrift", schrift);'):
        s, res = ende((alt, '            log.warn("gleich");\n' + alt))
        assert s.zeichen == "T*" and s.maengel == ["vor_der_aktion"] and s.marken == []
        assert [c.klasse for c in res.calls] == ["T"]


def test_funktionsende_log_im_obersten_block_zwischen_zwei_speicheranweisungen():
    zwischen = ("        }\n        if (schrift != null) {", '        }\n        log.warn("farbe fertig");\n        if (schrift != null) {')
    s, res = ende(zwischen)
    assert s.zeichen == "T*" and s.maengel == ["vor_der_aktion"]
    assert [c.klasse for c in res.calls] == ["T"]


def test_funktionsende_log_vor_der_ersten_speicheranweisung_im_selben_block():
    # steht die erste Speicheranweisung selbst im obersten Block, gilt die Abgrenzung des Aktionsankers
    ohne_if = ('        if (farbe != null) {\n            ablage.speichere("farbe", farbe);\n        }', '        ablage.speichere("farbe", farbe);')
    davor = ("        pruefeRolle(Rolle.VERWALTER);", '        pruefeRolle(Rolle.VERWALTER);\n        log.warn("gleich");')
    s, res = ende(ohne_if, davor)
    assert s.zeichen == "T*" and s.maengel == ["vor_der_aktion"]
    s, res = ende(davor)
    assert s.zeichen == "-"


def test_funktionsende_log_der_selbst_speichert_ist_kein_treffer():
    raeume = dict(ENDE, method="Einstellung.raeume", line=line_of(EINST, '"leer"'), symbols=["Ablage.loesche"])
    s, res = ende(sites=[raeume])
    assert s.zeichen == "-"
    assert [c.klasse for c in res.calls] == ["ohne_soll_stelle", "ohne_soll_stelle"]


def test_funktionsende_wird_ueber_symbols_gefunden_wenn_zeilen_sich_aendern():
    umgestellt = ('        if (schrift != null) {\n            ablage.speichere("schrift", schrift);\n        }',
                  '        if (schrift != null && !schrift.isEmpty()) {\n            ablage.speichere("schrift", schrift.trim());\n        }')
    s, _ = ende(umgestellt, vor_return('log.warn("gesetzt");'))
    assert s.zeichen == "T"
    s, _ = ende(('ablage.speichere("farbe", farbe);', 'ablage.merke("farbe", farbe);'), ('ablage.speichere("schrift", schrift);', 'ablage.merke("schrift", schrift);'))
    assert s.zeichen == "nicht_zugeordnet"


# ----- Zweig ohne Abbruch und Log im Fangblock (D39) ------------------------

FORMULAR = """\
package beispiel;

public class Formular extends Basis {
    private static final Log log = LogFactory.getLog(Formular.class);

    public String senden() {
        String hinweis = null;
        if (titel.isEmpty()) {
            meldeFehler("titel.fehlt");
        }
        if (!Pruefung.gueltig(ort)) {
            hinweis = texte.hole("ort.ungueltig");
        }
        if (hatFehler()) {
            return EINGABE;
        }
        try {
            lager.speichere(titel);
            benachrichtige(titel);
        } catch (LagerFehler e) {
            meldeFehler("lager");
        }
        return ERFOLG;
    }

    private void benachrichtige(String titel) {
        try {
            post.sende(titel);
        } catch (PostFehler e) {
            zaehler.erhoehe();
        }
    }
}
"""

F_LEVELS = {"eingabe_abgelehnt": "WARN", "buch_geaendert": "WARN"}


def f_site(site_id, event, needle, anchor, symbols, **extra):
    return dict(site_id=site_id, event_id=event, file="Formular.java", method="Formular.senden",
                line=line_of(FORMULAR, needle), anchor=anchor, symbols=symbols, position="after",
                conditionality="conditional", request_available=False, **extra)


F_TITEL = f_site("f-titel", "eingabe_abgelehnt", 'meldeFehler("titel.fehlt")', "branch_outcome", ["isEmpty", "meldeFehler"])
F_ORT = f_site("f-ort", "eingabe_abgelehnt", "hinweis = texte.hole", "branch_outcome", ["Pruefung.gueltig", "Texte.hole"])
F_SPEICHERN = f_site("f-speichern", "buch_geaendert", "lager.speichere", "call_site", ["Lager.speichere"])


def f_run(out_src, sites):
    res = evaluate_source(FORMULAR, out_src, sites, F_LEVELS, "info")
    return {s.site["site_id"]: s for s in res.sites}, res


def f_patch(old, new):
    assert old in FORMULAR, old
    return FORMULAR.replace(old, new, 1)


def test_zweig_ohne_abbruch_log_nach_dem_ablehnungsaufruf():
    out = f_patch('            meldeFehler("titel.fehlt");\n', '            meldeFehler("titel.fehlt");\n            log.warn("titel fehlt");\n')
    by, res = f_run(out, [F_TITEL, F_ORT, F_SPEICHERN])
    assert by["f-titel"].zeichen == "T" and by["f-ort"].zeichen == "-" and by["f-speichern"].zeichen == "-"
    assert [c.klasse for c in res.calls] == ["T"]


def test_zweig_ohne_abbruch_log_vor_dem_ablehnungsaufruf():
    out = f_patch('            meldeFehler("titel.fehlt");\n', '            log.warn("titel fehlt");\n            meldeFehler("titel.fehlt");\n')
    by, _ = f_run(out, [F_TITEL, F_ORT, F_SPEICHERN])
    assert by["f-titel"].zeichen == "T" and not by["f-titel"].maengel


def test_zweig_ohne_abbruch_zuweisung_einer_fehlermeldung():
    out = f_patch('            hinweis = texte.hole("ort.ungueltig");\n',
                  '            hinweis = texte.hole("ort.ungueltig");\n            log.warn("ort ungueltig");\n')
    by, _ = f_run(out, [F_TITEL, F_ORT, F_SPEICHERN])
    assert by["f-ort"].zeichen == "T" and by["f-titel"].zeichen == "-"


def test_zweig_ohne_abbruch_log_ausserhalb_des_blocks_ist_kein_treffer():
    out = f_patch("        if (!Pruefung.gueltig(ort)) {", '        log.warn("titel geprueft");\n        if (!Pruefung.gueltig(ort)) {')
    by, res = f_run(out, [F_TITEL, F_ORT])
    assert by["f-titel"].zeichen == "-" and by["f-ort"].zeichen == "-"
    assert [c.klasse for c in res.calls] == ["ohne_soll_stelle"]


def test_zweig_ohne_abbruch_gilt_nicht_bei_gleichwertiger_stelle():
    remote = dict(F_TITEL, equivalent_location=[{"file": "Basis.java", "method": "Basis.meldeFehler"}])
    out = f_patch('            meldeFehler("titel.fehlt");\n', '            meldeFehler("titel.fehlt");\n            log.warn("titel fehlt");\n')
    res = evaluate_source(FORMULAR, out, [remote], F_LEVELS, "info")
    assert [s.zeichen for s in res.sites if s.site["site_id"] == "f-titel"] == ["-"]


def test_log_im_fangblock_zaehlt_nicht_fuer_die_aktion_davor():
    out = f_patch('            meldeFehler("lager");\n', '            log.error("lager kaputt", e);\n            meldeFehler("lager");\n')
    by, res = f_run(out, [F_SPEICHERN])
    assert by["f-speichern"].zeichen == "-"
    assert [c.klasse for c in res.calls] == ["ohne_soll_stelle"]


def test_log_im_fangblock_einer_hilfsmethode_zaehlt_nicht_fuer_die_aktion_davor():
    out = f_patch("            zaehler.erhoehe();\n", '            log.error("post kaputt", e);\n            zaehler.erhoehe();\n')
    by, res = f_run(out, [F_SPEICHERN])
    assert by["f-speichern"].zeichen == "-"
    assert [c.klasse for c in res.calls] == ["ohne_soll_stelle"]


def test_methode_mit_eigener_aufgabe_loggt_dort_wo_der_log_steht():
    out = f_patch("            post.sende(titel);\n", '            post.sende(titel);\n            log.warn("gespeichert und gemeldet");\n')
    by, res = f_run(out, [F_SPEICHERN])
    # benachrichtige verschickt selbst etwas und ist keine Hilfsmethode (D42 (11)): der Log zählt
    # in ihrem Rumpf, wo er keine Soll-Stelle trifft
    assert by["f-speichern"].zeichen == "-"
    assert [(c.klasse, c.call.kind) for c in res.calls] == [("ohne_soll_stelle", "direkt")]


def test_log_im_fangblock_zaehlt_fuer_die_stelle_des_fangblocks():
    fang = f_site("f-fang", "eingabe_abgelehnt", "catch (LagerFehler e)", "exception_handler", ["LagerFehler", "meldeFehler"])
    out = f_patch('            meldeFehler("lager");\n', '            log.warn("lager kaputt", e);\n            meldeFehler("lager");\n')
    by, _ = f_run(out, [F_SPEICHERN, fang])
    assert by["f-fang"].zeichen == "T" and by["f-speichern"].zeichen == "-"


def test_log_im_fangblock_zaehlt_nicht_fuer_das_funktionsende():
    s, res = ende(vor_return('try { ablage.schliesse(); } catch (AblageFehler e) { log.warn("ablage", e); }'))
    assert s.zeichen == "-"
    assert [c.klasse for c in res.calls] == ["ohne_soll_stelle"]


# ----- Sammel-Log: Marke gesammelte_fehler (D39 (5)) ------------------------

SAMMEL_IF = "        if (hatFehler()) {\n            return EINGABE;\n        }\n"


def test_sammel_log_an_der_sammelpruefung_ist_kein_treffer_und_markiert_die_stelle_davor():
    out = f_patch(SAMMEL_IF, '        if (hatFehler()) {\n            log.warn("eingabe abgelehnt");\n            return EINGABE;\n        }\n')
    by, res = f_run(out, [F_TITEL, F_ORT, F_SPEICHERN])
    assert [s.zeichen for s in by.values()] == ["-", "-", "-"]
    assert [c.klasse for c in res.calls] == ["ohne_soll_stelle"]
    assert res.calls[0].hinweis == ["gesammelte_fehler:f-titel"]
    zeile = res.calls[0].call.line
    assert by["f-titel"].marken == ["gesammelte_fehler"]
    assert by["f-titel"].hinweis == [f"gesammelte_fehler: Log in Zeile {zeile}"]
    # f-ort sammelt in einer Variablen, die diese Prüfung nicht liest
    assert by["f-ort"].marken == [] and by["f-speichern"].marken == []
    summe = evaluate.summarize(res, {})
    assert summe["stellen_gesammelte_fehler"] == 1 and summe["log_aufrufe"]["gesammelte_fehler"] == 1


def test_sammel_log_ueber_eine_variable_als_fehlersammler():
    out = f_patch(SAMMEL_IF, SAMMEL_IF + '        if (hinweis != null) {\n            log.warn("ort abgelehnt");\n            return EINGABE;\n        }\n')
    by, res = f_run(out, [F_TITEL, F_ORT, F_SPEICHERN])
    assert res.calls[0].klasse == "ohne_soll_stelle" and res.calls[0].hinweis == ["gesammelte_fehler:f-ort"]
    assert by["f-ort"].marken == ["gesammelte_fehler"] and by["f-titel"].marken == []


def test_sammel_log_markiert_nur_stellen_ohne_eigenen_log():
    out = f_patch('            meldeFehler("titel.fehlt");\n', '            meldeFehler("titel.fehlt");\n            log.warn("titel fehlt");\n')
    out = out.replace(SAMMEL_IF, '        if (hatFehler()) {\n            log.warn("eingabe abgelehnt");\n            return EINGABE;\n        }\n')
    by, res = f_run(out, [F_TITEL, F_ORT, F_SPEICHERN])
    assert by["f-titel"].zeichen == "T" and by["f-titel"].marken == []
    assert [c.klasse for c in res.calls] == ["T", "ohne_soll_stelle"]
    assert res.calls[1].hinweis == ["gesammelte_fehler:f-titel"]


def test_log_unter_anderer_bedingung_ist_kein_sammel_log():
    # die Bedingung liest keinen Fehlersammler: Aufruf mit Argument, Aufruf an fremdem Objekt
    out = f_patch(SAMMEL_IF, SAMMEL_IF + '        if (istGesperrt(titel) || lager.istVoll()) {\n            log.warn("gesperrt");\n            return EINGABE;\n        }\n')
    by, res = f_run(out, [F_TITEL, F_ORT, F_SPEICHERN])
    assert res.calls[0].hinweis == [] and all(s.marken == [] for s in by.values())
    assert evaluate.summarize(res, {})["log_aufrufe"]["gesammelte_fehler"] == 0


def test_sammelpruefung_vor_der_ersten_stelle_ist_keine():
    out = f_patch("        String hinweis = null;\n", '        String hinweis = null;\n        if (hatFehler()) {\n            log.warn("schon vorher");\n        }\n')
    by, res = f_run(out, [F_TITEL, F_ORT, F_SPEICHERN])
    assert res.calls[0].hinweis == [] and all(s.marken == [] for s in by.values())


EINLADUNG = """\
package beispiel;

public class Einladung extends Basis {
    private static final Log log = LogFactory.getLog(Einladung.class);

    public String senden() {
        pruefe();
        if (!hatFehler()) {
            try {
                lager.speichere(name);
                log.warn("gespeichert");
                return ERFOLG;
            } catch (LagerFehler e) {
                meldeFehler("lager");
            }
        }
        return EINGABE;
    }

    private void pruefe() {
        if (name.isEmpty()) {
            meldeFehler("name.fehlt");
        }
    }
}
"""
E_NAME = dict(site_id="e-name", event_id="eingabe_abgelehnt", file="Einladung.java", method="Einladung.pruefe",
              line=line_of(EINLADUNG, 'meldeFehler("name.fehlt")'), anchor="branch_outcome",
              symbols=["isEmpty", "meldeFehler"], position="after", conditionality="conditional", request_available=False)
E_SPEICHERN = dict(site_id="e-speichern", event_id="buch_geaendert", file="Einladung.java", method="Einladung.senden",
                   line=line_of(EINLADUNG, "lager.speichere"), anchor="call_site", symbols=["Lager.speichere"],
                   position="after", conditionality="conditional", request_available=False)


def e_run(old, new):
    assert EINLADUNG.count(old) == 1, old
    res = evaluate_source(EINLADUNG, EINLADUNG.replace(old, new), [E_NAME, E_SPEICHERN], F_LEVELS, "info")
    return {s.site["site_id"]: s for s in res.sites}, res


def test_sammel_log_nach_dem_erfolgszweig_zaehlt_nicht_fuer_die_aktion_davor():
    # Fehlerweg ist der Rest des Blocks, weil der Zweig die Aktion enthält; die Stelle
    # ohne Abbruch liegt in einer aufgerufenen Methode
    by, res = e_run("        return EINGABE;\n", '        log.warn("eingabe hatte fehler");\n        return EINGABE;\n')
    assert by["e-speichern"].zeichen == "T" and by["e-speichern"].maengel == []
    assert [h.call.line for h in by["e-speichern"].hits] == [line_of(EINLADUNG, 'log.warn("gespeichert")')]
    assert [c.klasse for c in res.calls] == ["T", "ohne_soll_stelle"]
    assert res.calls[1].hinweis == ["gesammelte_fehler:e-name"]
    assert by["e-name"].marken == ["gesammelte_fehler"]


def test_log_im_erfolgszweig_ist_kein_sammel_log():
    by, res = e_run("        return EINGABE;\n", "        return EINGABE; \n")
    assert [c.klasse for c in res.calls] == ["T"] and res.calls[0].hinweis == []
    assert by["e-name"].marken == []


def test_sammel_log_im_else_der_sammelpruefung():
    by, res = e_run("            }\n        }\n        return EINGABE;\n",
                    '            }\n        } else {\n            log.warn("eingabe hatte fehler");\n        }\n        return EINGABE;\n')
    assert [c.klasse for c in res.calls] == ["T", "ohne_soll_stelle"]
    assert res.calls[1].hinweis == ["gesammelte_fehler:e-name"]


def test_abfrage_einer_methode_der_originaldatei_ist_keine_sammelpruefung():
    # D40 (22): hatFehler() ist hier in der Datei selbst definiert
    orig = EINLADUNG.replace("    private void pruefe() {",
                             "    private boolean hatFehler() {\n        return zahl > 0;\n    }\n\n    private void pruefe() {")
    old = "        return EINGABE;\n"
    new = '        log.warn("eingabe hatte fehler");\n        return EINGABE;\n'
    sites = [dict(E_NAME, line=line_of(orig, 'meldeFehler("name.fehlt")')),
             dict(E_SPEICHERN, line=line_of(orig, "lager.speichere"))]
    res = evaluate_source(orig, orig.replace(old, new), sites, F_LEVELS, "info")
    by = {s.site["site_id"]: s for s in res.sites}
    assert all(not h.startswith("gesammelte_fehler") for c in res.calls for h in c.hinweis)
    assert by["e-name"].marken == []
