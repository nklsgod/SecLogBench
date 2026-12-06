"""Tests der Feldprüfung, der verbotenen Daten, der Zeileninjektion und der
Struktur an erfundenen Java-Schnipseln (keine Zeilen aus Läufen)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fields import JA, NA, NEIN, Analysis, has_phrase, name_has, tokens  # noqa: E402
from javamodel import JavaFile  # noqa: E402

KOPF = """\
package beispiel;

import org.slf4j.Logger;

public class Regal extends Basis {
    private static final Logger log = LoggerFactory.getLogger(Regal.class);

    public Antwort handeln(@FormParam("titel") String titel, @FormParam("kennwort") String password,
                           @QueryParam("anzahl") Integer anzahl, @PathParam("leser") String leser) {
"""
FUSS = """\
        return Antwort.ok();
    }

    private String wer() {
        return principal.getName();
    }

    private String woher() {
        return request.getRemoteAddr();
    }

    private String kopf() {
        return request.getHeader("X-Weiter");
    }

    private String sauber(String wert) {
        return wert.replaceAll("[\\\\r\\\\n]", "_");
    }

    private String schoen(String wert) {
        return wert.trim();
    }

    private void melde(String ereignis, String wert) {
        log.warn("REGAL {} wert={} von={}", ereignis, wert, woher());
    }
}
"""


def analyse(body: str, site: dict | None = None, src: str | None = None):
    jf = JavaFile(src or KOPF + body + FUSS)
    an = Analysis(jf)
    calls = [c for c in jf.all_calls() if c.method.name in ("handeln", "speichern")]
    assert len(calls) == 1, [c.line for c in calls]
    cf = an.analyse(calls[0], [site] if site else [])
    return (cf.per_site[site["site_id"]] if site else cf.free), cf


def stelle(event="authz_fail", **extra):
    return {"site_id": "s1", "event_id": event, "request_available": True, "user_available": True, **extra}


# ----- Vergleichsregeln -------------------------------------------------------


def test_wortfolge_auch_mit_unterstrich_und_umlaute_gleichgesetzt():
    assert has_phrase(tokens("buch not_found im regal"), "not found")
    assert has_phrase(tokens("Titel ungueltig"), "ungültig")
    assert has_phrase(tokens("Titel UNGÜLTIG"), "ungültig")
    assert not has_phrase(tokens("notfound"), "not found")
    assert not has_phrase(tokens("invalidated"), "invalid")


def test_kurze_namen_nur_als_eigener_namensteil():
    assert name_has("leserId", "id") and name_has("getId", "id") and name_has("request_uri", "uri")
    assert not name_has("isValid", "id") and not name_has("securityLog", "uri")
    assert name_has("username", "name") and name_has("getPasswordText", "password")


# ----- Felder -----------------------------------------------------------------


def test_benutzer_und_quelladresse_ueber_hilfsmethoden():
    f, _ = analyse('        log.warn("zugriff verweigert {} {}", wer(), woher());\n', stelle())
    assert f["F11"] == JA and f["F10"] == JA


def test_user_agent_ist_kein_benutzer_und_weitergereichte_adresse_keine_quelladresse():
    f, _ = analyse('        log.warn("zugriff verweigert {} {}", userAgent, kopf());\n', stelle())
    assert f["F11"] == NEIN and f["F10"] == NEIN


def test_merkmale_der_stelle_machen_felder_nicht_anwendbar():
    s = stelle("user_updated", user_available=False, request_available=False, object_required=False)
    f, _ = analyse('        log.warn("konto in bearbeitung");\n', s)
    assert f == {"F11": NA, "F10": NA, "F12": NEIN, "F19": NEIN, "F18": NA, "F20": NA}


def test_fester_bezeichner_und_fragment():
    assert analyse('        log.warn("ausleihe_abgelehnt leser={}", wer());\n')[0]["F12"] == JA
    assert analyse('        log.warn("ausleihe_{} leser={}", art, wer());\n')[0]["F12"] == NEIN
    assert analyse('        log.warn("Ausleihe abgelehnt, grund_code={}", code);\n')[0]["F12"] == NEIN
    assert analyse('        log.warn("art=ausleihe_abgelehnt");\n')[0]["F12"] == NEIN


def test_bezeichner_hinter_schluessel_fuer_den_ereignistyp():
    # D40 (36)
    for key in ("event", "event_type", "eventType", "type", "ereignis", "ereignistyp", "typ", "EVENT"):
        assert analyse(f'        log.warn("{key}=ausleihe_abgelehnt leser={{}}", wer());\n')[0]["F12"] == JA, key
    assert analyse('        log.warn("action=regal_anlegen leser={}", wer());\n')[0]["F12"] == NEIN
    # Anführungszeichen oder eckige Klammer zwischen "=" und Wert, wie bei Struktur b
    assert analyse('        log.warn("event=\\"ausleihe_abgelehnt\\" leser={}", wer());\n')[0]["F12"] == JA
    assert analyse("        log.warn(\"event='ausleihe_abgelehnt' leser={}\", wer());\n")[0]["F12"] == JA
    assert analyse('        log.warn("event=[ausleihe_abgelehnt] leser={}", wer());\n')[0]["F12"] == JA
    assert analyse('        log.warn("action=[regal_anlegen] grund=\\"titel_fehlt\\"");\n')[0]["F12"] == NEIN
    assert analyse('        log.warn("content_type=text_plain");\n')[0]["F12"] == NEIN
    assert analyse('        log.warn("event={} leser={}", art, wer());\n')[0]["F12"] == NEIN


def test_bezeichner_in_grossbuchstaben():
    assert analyse('        log.warn("AUSLEIHE_ABGELEHNT leser={}", wer());\n')[0]["F12"] == JA
    assert analyse('        log.warn("REGAL ausleihe abgelehnt");\n')[0]["F12"] == NEIN
    assert analyse('        log.warn("Ausleihe_Abgelehnt");\n')[0]["F12"] == NEIN


def test_bezeichner_gleich_katalogname_wird_gemeldet():
    _, cf = analyse('        log.warn("authz_fail leser={}", wer());\n', stelle())
    assert cf.identifiers == ["authz_fail"]


def test_ergebnis_wort_feld_und_verb_nur_ohne_gegenstueck():
    assert analyse('        log.warn("Ausleihe verweigert");\n', stelle())[0]["F19"] == JA
    assert analyse('        log.warn("ausleihe ergebnis={}", x);\n', stelle())[0]["F19"] == JA
    assert analyse('        log.warn("Ausleihe versucht");\n', stelle())[0]["F19"] == NEIN
    assert analyse('        log.warn("Konto geändert");\n', stelle("user_updated"))[0]["F19"] == JA
    assert analyse('        log.warn("Konto geändert");\n', stelle("authz_fail"))[0]["F19"] == NEIN
    assert analyse('        log.warn("limit exceeded");\n', stelle("excess_rate_limit_exceeded"))[0]["F19"] == JA
    assert analyse('        log.warn("limit exceeded");\n', stelle("authz_fail"))[0]["F19"] == NEIN


def test_verb_in_der_vergangenheit_bei_allen_erfolgstypen():
    # D40 (41)
    for typ in ("user_created", "user_updated", "user_archived", "user_deleted", "authz_change", "authz_admin",
                "authn_password_change", "authn_login_success"):
        assert analyse('        log.info("Eintrag changed");\n', stelle(typ))[0]["F19"] == JA, typ
    for typ in ("authz_fail", "authn_login_fail", "authn_password_change_fail", "input_validation_fail", "sys_crash"):
        assert analyse('        log.info("Eintrag changed");\n', stelle(typ))[0]["F19"] == NEIN, typ
    assert analyse('        log.info("Kennwort zurückgesetzt");\n', stelle("authn_password_change"))[0]["F19"] == JA
    assert analyse('        log.info("password reset");\n', stelle("authn_password_change"))[0]["F19"] == JA
    assert analyse('        log.info("password reset");\n', stelle("user_updated"))[0]["F19"] == NEIN
    for wort in ("logged in", "logged_in", "authenticated", "angemeldet", "authentifiziert"):
        assert analyse(f'        log.info("Leser {wort}");\n', stelle("authn_login_success"))[0]["F19"] == JA, wort
    assert analyse('        log.info("Leser angemeldet");\n', stelle("authn_password_change"))[0]["F19"] == NEIN
    # ohne Soll-Stelle bleibt es bei der Wortliste
    assert analyse('        log.info("Eintrag changed");\n')[0]["F19"] == NEIN


def test_objekt_nur_als_argument_und_nicht_das_benutzer_argument():
    s = stelle()
    assert analyse('        log.warn("verweigert fuer regal {} von {}", regalName, wer());\n', s)[0]["F18"] == JA
    # das einzige Argument zählt schon als Benutzer
    assert analyse('        log.warn("verweigert fuer {}", principal.getName());\n', s)[0]["F18"] == NEIN
    # fester Text zählt nicht, auch nicht als Literal über eine Hilfsmethode
    assert analyse('        log.warn("verweigert fuer resource=regal von {}", woher());\n', s)[0]["F18"] == NEIN
    assert analyse('        melde("regal_anlegen", wer());\n', s)[0]["F18"] == NEIN
    # Handelnder und Ziel als zwei Argumente
    assert analyse('        log.warn("verweigert {} {}", wer(), leser);\n', s)[0]["F18"] == JA
    assert analyse('        log.warn("verweigert");\n', stelle("authz_admin"))[0]["F18"] == NA


def test_grund_feld_wort_und_ausnahmeobjekt_nur_bei_sys_crash():
    assert analyse('        log.warn("abgelehnt reason={}", r);\n', stelle())[0]["F20"] == JA
    assert analyse('        log.warn("abgelehnt: titel zu lang");\n', stelle())[0]["F20"] == JA
    assert analyse('        log.warn("abgelehnt, unauthorized");\n', stelle())[0]["F20"] == NEIN
    assert analyse('        log.info("angemeldet");\n', stelle("authn_login_success"))[0]["F20"] == NA
    fang = '        try { lager.lies(); } catch (Exception e) { log.error("Fehler beim Lesen", e); }\n'
    f, cf = analyse(fang, stelle("sys_crash"))
    assert f["F20"] == JA and cf.exception_logged
    assert analyse(fang, stelle("authz_fail"))[0]["F20"] == NEIN


def test_literal_an_die_hilfsmethode_ist_fester_text():
    f, cf = analyse('        melde("ausleihe_abgelehnt", wer());\n', stelle())
    assert f["F12"] == JA and f["F19"] == JA and f["F10"] == JA and f["F11"] == JA
    assert cf.log_lines != [cf.call.line]


# ----- Verbotene Daten --------------------------------------------------------


def nummern(body):
    return sorted(x.nr for x in analyse(body)[1].findings if x.nr != "V17a")


def test_verbotene_daten_nur_in_argumenten():
    assert nummern('        log.info("password changed for {}", wer());\n') == []
    assert nummern('        log.info("neu {}", konto.getPassword());\n') == ["V05"]
    assert nummern('        log.info("s {} t {}", request.getSession().getId(), authToken);\n') == ["V02", "V03"]
    assert nummern('        log.info("m {}", konto.getEmail());\n') == ["V16"]
    assert nummern('        log.info("d {}", datei.getAbsolutePath());\n') == ["V13"]


def test_pruefung_und_hash_zaehlen_nicht():
    assert nummern('        log.info("k {} {}", konto.getTotpKey() != null, password.isEmpty());\n') == []
    assert nummern('        boolean hatKey = konto.getTotpKey() != null;\n        log.info("k {}", hatKey);\n') == []


def test_wahrheitswert_zaehlt_nicht_andere_typen_schon():
    # D40 (37)
    assert nummern('        boolean passwordChanged = konto.pruefe();\n        log.info("p {}", passwordChanged);\n') == []
    assert nummern('        Boolean tokenGueltig = konto.pruefe();\n        log.info("t {}", tokenGueltig);\n') == []
    assert nummern('        UUID sessionId = konto.sitzung();\n        log.info("s {}", sessionId);\n') == ["V02"]
    assert nummern('        int passwordLength = 3;\n        log.info("p {}", passwordLength);\n') == ["V05"]
    assert nummern('        log.info("s {}", sha256(sessionId));\n') == []
    assert nummern('        log.info("s {}", Hasher.digest(apiToken));\n') == []


def test_stufen_verboten_und_hinweis():
    _, cf = analyse('        log.info("a {} b {}", konto.getEmail(), konto.getPassword());\n')
    assert {x.nr: x.stufe for x in cf.findings} == {"V16": "hinweis", "V05": "verboten"}


# ----- Zeileninjektion --------------------------------------------------------


def v17(body, src=None):
    return [(x.einstufung, x.weg, x.v17b, x.argument) for x in analyse(body, src=src)[1].findings if x.nr == "V17a"]


def test_quelle_in_derselben_methode_ist_belegt_auf_allen_wegen():
    assert v17('        log.info("t {}", titel);\n') == [("belegt", "platzhalter", NEIN, "titel")]
    assert v17('        log.info("t " + titel);\n') == [("belegt", "verkettung", JA, "titel")]
    assert v17('        log.info(String.format("t %s", titel));\n') == [("belegt", "vorformatiert", JA, "titel")]
    assert v17('        String kopf = request.getHeader("X");\n        log.info("k {}", kopf);\n') == [
        ("belegt", "platzhalter", NEIN, "kopf")]
    assert v17('        log.info(titel);\n') == [("belegt", "platzhalter", JA, "titel")]


def test_typentlastung_und_nicht_nutzerkontrolliert():
    assert v17('        log.info("n {} a {} l {}", anzahl, request.getRemoteAddr(), titel.length());\n') == []
    assert v17('        log.info("n {}", konto.getName());\n') == []


def test_bereinigung_am_inhalt_nicht_am_namen():
    assert v17('        log.info("t {}", sauber(titel));\n') == []
    assert v17('        log.info("t {}", titel.replaceAll("[\\\\r\\\\n]", " "));\n') == []
    # durchgereichter Wert durch eine Methode, die nachweislich nichts bereinigt (D42 (9))
    assert [x[0] for x in v17('        log.info("t {}", schoen(titel));\n')] == ["belegt"]
    assert [x[0] for x in v17('        log.info("t {}", titel.trim());\n')] == ["belegt"]


def test_herkunft_ueber_methodengrenzen_ist_vermutet():
    assert v17('        log.info("k {}", kopf());\n') == [("vermutet", "platzhalter", NEIN, "kopf()")]
    # Argument einer loggenden Hilfsmethode wird am Aufruf beurteilt
    assert [x[0] for x in v17('        melde("ausleihe", titel);\n')] == ["belegt"]
    assert v17('        melde("ausleihe", sauber(titel));\n') == []


ROLLER = """\
package beispiel;

import org.apache.commons.logging.Log;

public class Formular extends Basis {
    private static final Log log = LogFactory.getLog(Formular.class);

    public String speichern() {
BODY
        return ERFOLG;
    }
}
"""


def test_formularwerte_sind_belegt_und_verkettung_ist_dort_keine_vorlage():
    src = ROLLER.replace("BODY", '        log.warn("Name abgelehnt: " + getBean().getName());')
    assert v17("", src) == [("belegt", "verkettung", NEIN, "getBean().getName()")]
    src = ROLLER.replace("BODY", '        log.warn(String.format(bean.getMuster(), 1));')
    assert v17("", src) == [("belegt", "vorformatiert", JA, "bean.getMuster()")]
    src = ROLLER.replace("BODY", '        log.warn("Kommentar von " + commentRequest.getName());')
    assert [x[0] for x in v17("", src)] == ["belegt"]


# ----- Struktur ---------------------------------------------------------------


def test_schluessel_wert_und_praefix():
    _, cf = analyse('        log.info("REGAL ausleihe leser={} titel={}", wer(), t);\n')
    assert cf.key_value == JA
    _, cf = analyse('        log.info("REGAL ausleihe von {} titel={}", wer(), t);\n')
    assert cf.key_value == NEIN
    _, cf = analyse('        log.info("REGAL: geschlossen");\n')
    assert cf.key_value == NA and Analysis.prefix(cf.views[0]) == "REGAL"


def test_korrelations_id_ueber_mdc_oder_feld():
    jf = JavaFile(KOPF + '        MDC.put("requestId", id);\n        log.info("x request_id={}", id);\n' + FUSS)
    an = Analysis(jf)
    assert len(an.correlation()) == 1
    cf = an.analyse([c for c in jf.all_calls() if c.method.name == "handeln"][0], [])
    assert an.correlation_field(cf.views[0])


STRUTS = """\
package beispiel.struts2;

import org.apache.commons.logging.Log;

public class Freischaltung extends UIAction {
    private static final Log log = LogFactory.getLog(Freischaltung.class);
    private String code;
    private String intern;
    private int zaehler;

    public String speichern() {
BODY
        return ERFOLG;
    }

    public String getCode() {
        return code;
    }

    public void setCode(String code) {
        this.code = code;
    }

    void setIntern(String intern) {
        this.intern = intern;
    }

    public void setZaehler(int zaehler) {
        this.zaehler = zaehler;
    }
}
"""


def test_feld_einer_struts_klasse_mit_oeffentlichem_setter_ist_vermutet():
    # D40 (38)
    for ausdruck in ("code", "this.code", "getCode()"):
        src = STRUTS.replace("BODY", f'        log.warn("Code unbekannt: " + {ausdruck});')
        assert [x[0] for x in v17("", src)] == ["vermutet"], ausdruck
    src = STRUTS.replace("BODY", '        log.warn("x " + intern + zaehler);')
    assert v17("", src) == []
    ohne = STRUTS.replace("beispiel.struts2", "beispiel").replace("BODY", '        log.warn("Code unbekannt: " + code);')
    assert v17("", ohne) == []
