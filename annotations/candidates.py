#!/usr/bin/env python3
"""Kandidatenliste für die Soll-Annotation (Teedy, Roller).

ACHTUNG: Die Ausgabe enthält KANDIDATEN, keine Soll-Stellen. Ein Treffer
bedeutet nur, dass ein Suchmuster auf eine Codezeile passt. Über Soll-Stellen,
Auswahl von Dateien und Anwendbarkeit eines Ereignistyps wird hier nicht
entschieden; das geschieht bei der Annotation von Hand (schema.md, D19, D21).

Die Messbäume (targets.yaml -> measurement_tree) werden nur gelesen.

Ausgabe je Anwendung:
  annotations/candidates_<app>.csv        eine Zeile je (Codezeile, Muster)
  annotations/candidates_<app>_files.csv  Übersicht je Datei

Aufruf:
  python annotations/candidates.py            # beide Anwendungen
  python annotations/candidates.py teedy
"""

import csv
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "annotations"

HEADER_NOTE = ("# KANDIDATEN - keine Soll-Stellen. Treffer von Suchmustern; "
               "Auswahl und Anwendbarkeit werden bei der Annotation entschieden. "
               "Methode und Schicht sind Näherungen.")

# Hinweise
BREIT = "breit"
FRAGLICH = "fraglich"
VERDECKT = "verdeckte Autorisierungsprüfung, fraglich"

# Ausgeschlossene Klassen bei valueOf (keine Aufzählungen), T17/R19
NON_ENUM = {"String", "Integer", "Long", "Boolean", "Double", "BigDecimal",
            "Objects",
            # zusätzlich, gleiche Begründung (keine Aufzählungen):
            "Float", "Short", "Byte", "Character", "BigInteger"}
ENUM_VALUEOF = (r"\b(?:Enum\.valueOf\(|EnumSet\b|(?!(?:%s)\b)[A-Z]\w*\.valueOf\()"
                % "|".join(sorted(NON_ENUM)))

SYS_CRASH = r"catch\s*\(\s*(?:final\s+)?(?:Exception|RuntimeException|Throwable)\b"
RATE = (r"(?i)rate.?limit|throttl|toomanyrequests|\b429\b|attempt|lockout")

# Muster: (id, regex, kandidaten_typen, hinweis, optionen)
# optionen: xml=True -> auch in security.xml/struts.xml suchen
#           path=...  -> nur Dateien, deren Pfad diesen Teil enthält
#           code=True -> fehlercode aus erstem String-Argument ermitteln
PATTERNS = {
    "teedy": [
        ("T1", r"if\s*\(\s*!\s*authenticate\(\)\s*\)", ["authz_fail"], "", {}),
        ("T2", r"checkBaseFunction\(|hasBaseFunction\(", ["authz_fail", "authz_admin"], "", {}),
        ("T3", r"throw new ForbiddenClientException", ["authz_fail", "authn_login_fail"], "", {}),
        ("T4", r"AclUtil|checkPermission", ["authz_fail"], "", {}),
        ("T4b", r"getTargetIdList\(|PermType\.(?:READ|WRITE)|throw new NotFoundException\(",
         ["authz_fail"], VERDECKT, {}),
        ("T5", r"groupDao\.(?:addMember|removeMember)\(", ["authz_change"], "", {}),
        ("T6", r"userDao\.create\(", ["user_created"], "", {}),
        ("T7", r"userDao\.update\(", ["user_updated", "user_archived", "authz_admin"], "", {}),
        ("T8", r"userDao\.updatePassword\(|updateHashedPassword\(",
         ["authn_password_change", "authn_password_change_fail"], "", {}),
        ("T9", r"userDao\.delete\(", ["user_deleted"], "", {}),
        ("T10", r"setDisableDate\(|@FormParam\(\"disabled\"\)", ["user_archived"], "", {}),
        ("T11", r"AuthenticationUtil\.authenticate|AuthenticationHandler|\.authenticate\(\s*\w+\s*,",
         ["authn_login_success", "authn_login_fail"], "", {}),
        ("T12", r"authenticationTokenDao\.(?:create|get|delete|deleteByUserId)\b",
         ["authn_login_success", "authn_token_reuse"], "", {}),
        ("T13", r"ValidationCodeRequired|GoogleAuthenticator|totpKey",
         ["authn_login_fail", "sequence_fail"], FRAGLICH, {}),
        ("T14", r"passwordRecovery|PasswordRecovery|KeyNotFound",
         ["authn_password_change", "authn_password_change_fail", "sequence_fail"], "", {}),
        ("T15", r"ValidationUtil\.validate\w*\(", ["input_validation_fail"], "", {}),
        ("T16", r"new ClientException\(",
         ["input_validation_fail", "input_validation_discrete_fail", "sequence_fail"],
         BREIT, {"code": True}),
        ("T17", ENUM_VALUEOF, ["input_validation_discrete_fail"], "", {}),
        ("T18", r"getParameterNames|getParameterMap", ["malicious_extraneous"], "", {}),
        ("T19", r"RouteStep|routeStep|currentStep", ["sequence_fail"], FRAGLICH, {}),
        ("T20", RATE, ["excess_rate_limit_exceeded", "authn_login_fail_max", "authn_login_lock"], "", {}),
        ("T21", SYS_CRASH, ["sys_crash"], "", {}),
        ("T22", r"new ServerException\(", ["sys_crash"], "", {}),
        ("T23", r"checkBaseFunction\(BaseFunction\.ADMIN\)", ["authz_admin"], "", {"write_method": True}),
    ],
    "roller": [
        ("R1", r"AuthenticationFailureHandler|BadCredentialsException", ["authn_login_fail"], "", {"xml": True}),
        ("R2", r"AuthenticationSuccessHandler", ["authn_login_success"], "", {"xml": True}),
        ("R3", r"UserDetailsService|loadUserByUsername|UsernameNotFoundException",
         ["authn_login_fail"], "", {"xml": True}),
        ("R4", r"RememberMe|rememberMe|activationCode|getActivationCode",
         ["authn_token_reuse", "sequence_fail"], "", {}),
        ("R5", r"\.addUser\(", ["user_created"], "", {}),
        ("R6", r"\.saveUser\(", ["user_updated", "user_archived", "authn_password_change"], "", {}),
        ("R7", r"\.removeUser\(", ["user_deleted"], "", {}),
        ("R8", r"setEnabled\(", ["user_archived"], "", {}),
        ("R9", r"resetPassword\(|setPassword\(", ["authn_password_change", "authn_password_change_fail"], "", {}),
        ("R10", r"grantRole\(|revokeRole\(|grant\w*Permission\w*\(|revoke\w*Permission\(|"
                r"confirmWeblogPermission|declineWeblogPermission", ["authz_change"], "", {}),
        ("R11", r"UISecurityInterceptor|isUserAuthorized|\"access-denied\"|checkPermission\(",
         ["authz_fail"], "", {"xml": True}),
        ("R12", r"SC_FORBIDDEN|sendError\(", ["authz_fail", "input_validation_fail"], "", {}),
        ("R13", r"IPBanFilter|isBanned|IPBanList", ["authz_fail", "excess_rate_limit_exceeded"], "", {}),
        ("R14", r"ValidateSaltFilter|Security Violation", ["sequence_fail"], FRAGLICH, {}),
        ("R15", r"requiredGlobalPermissionActions|GlobalPermission\.ADMIN",
         ["authz_admin", "authz_fail"], "", {"xml": True}),
        ("R16", r"public\s+String\s+\w+\s*\(\s*\)", ["authz_admin"], BREIT,
         {"path": "/ui/struts2/admin/"}),
        ("R17", r"addError\(|myValidate\(|hasActionErrors\(", ["input_validation_fail"], "", {}),
        ("R18", r"isValid\w*\(|Utilities\.\w*[Vv]alid|CommentValidator|validate\(",
         ["input_validation_fail"], "", {}),
        ("R19", ENUM_VALUEOF + r"|contains\(.*Types", ["input_validation_discrete_fail"], "", {}),
        ("R20", r"getParameterNames|getParameterMap", ["malicious_extraneous"], "", {}),
        ("R21", RATE, ["excess_rate_limit_exceeded", "authn_login_fail_max", "authn_login_lock"], "", {}),
        ("R22", SYS_CRASH, ["sys_crash"], "", {}),
    ],
}

SCOPE = {
    "teedy": {"java": ["docs-core/src/main", "docs-web/src/main", "docs-web-common/src/main"],
              "xml": []},
    "roller": {"java": ["app/src/main"],
               "xml": ["app/src/main/webapp/WEB-INF/security.xml",
                       "app/src/main/resources/struts.xml"]},
}

LOG_CALL = re.compile(r"\b\w*(?:log|Log|LOG|logger|Logger)\w*\s*\.\s*"
                      r"(?:trace|debug|info|warn|error|fatal)\s*\(")
STRING_ARG = re.compile(r"new ClientException\(\s*\"([^\"]*)\"")
KEYWORDS = {"if", "for", "while", "switch", "catch", "synchronized", "try", "else",
            "do", "return", "new", "throw", "finally", "case", "default"}
SIG = re.compile(r"(\w+)\s*\((?:[^()]|\([^()]*\))*\)\s*(?:throws\s+[\w.,\s<>]+)?\s*$", re.S)
TYPE_DECL = re.compile(r"\b(?:class|interface|enum|record)\s+(\w+)")
HTTP_WRITE = re.compile(r"@(?:PUT|POST|DELETE)\b")
IMPORT_LINE = re.compile(r"\s*(?:import|package)\s")


def load_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def operationalized_events():
    data = load_yaml(ROOT / "catalog" / "events.yaml")
    events = data.get("events", data)
    return [e["id"] for e in events if e.get("operationalized")]


# ---------------------------------------------------------------- Java-Scanner

def mask_java(text):
    """Gibt (maskierter Text, Zustand je Zeichen) zurück.

    Zustand: 'c' Code, 'k' Kommentar, 's' Zeichenketten-/Zeicheninhalt.
    Im maskierten Text sind Kommentare und String-Inhalte durch Leerzeichen
    ersetzt (Zeilenumbrüche bleiben), damit Klammern dort nicht zählen.
    """
    out, state = [], []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "/" and nxt == "/":
            while i < n and text[i] != "\n":
                out.append(" "); state.append("k"); i += 1
            continue
        if ch == "/" and nxt == "*":
            while i < n and not (text[i] == "*" and i + 1 < n and text[i + 1] == "/"):
                out.append("\n" if text[i] == "\n" else " "); state.append("k"); i += 1
            for _ in range(2):
                if i < n:
                    out.append(" "); state.append("k"); i += 1
            continue
        if text.startswith('"""', i):
            out.append('"""'); state.extend("ccc"); i += 3
            while i < n and not text.startswith('"""', i):
                out.append("\n" if text[i] == "\n" else " "); state.append("s"); i += 1
            out.append('"""'[: n - i]); state.extend("c" * min(3, n - i)); i += 3
            continue
        if ch in "\"'":
            q = ch
            out.append(q); state.append("c"); i += 1
            while i < n and text[i] != q and text[i] != "\n":
                if text[i] == "\\" and i + 1 < n:
                    out.append("  "); state.extend("ss"); i += 2
                    continue
                out.append(" "); state.append("s"); i += 1
            if i < n and text[i] == q:
                out.append(q); state.append("c"); i += 1
            continue
        out.append(ch); state.append("c"); i += 1
    return "".join(out), state


def method_per_line(masked):
    """Ordnet jeder Zeile (1-basiert) die umschließende Methode zu (Näherung)."""
    stack = []          # Einträge: (art, name); art in {type, method, block}
    result = {}
    line = 1
    seg_start = 0       # Beginn des Abschnitts seit dem letzten ; { }
    current = lambda: _name(stack)
    for i, ch in enumerate(masked):
        if ch == "\n":
            result.setdefault(line, current())
            line += 1
            continue
        if ch == "{":
            seg = masked[seg_start:i]
            seg_flat = re.sub(r"@\w+(?:\.\w+)*(?:\s*\((?:[^()]|\([^()]*\))*\))?", " ", seg)
            t = TYPE_DECL.search(seg_flat)
            m = SIG.search(seg_flat)
            if t and not m:
                stack.append(("type", t.group(1)))
            elif m and m.group(1) not in KEYWORDS and not re.search(r"\bnew\s+[\w.<>]+\s*\((?:[^()]|\([^()]*\))*\)\s*$", seg_flat) \
                    and not re.search(r"->\s*$", seg_flat) and not _inside_method(stack):
                stack.append(("method", m.group(1)))
            elif t and m and not _inside_method(stack):
                stack.append(("type", t.group(1)))
            else:
                stack.append(("block", ""))
            seg_start = i + 1
            result.setdefault(line, current())
        elif ch == "}":
            result.setdefault(line, current())
            if stack:
                stack.pop()
            seg_start = i + 1
        elif ch == ";":
            seg_start = i + 1
    result.setdefault(line, current())
    return result


def _inside_method(stack):
    return any(k == "method" for k, _ in stack)


def _name(stack):
    types = [n for k, n in stack if k == "type"]
    methods = [n for k, n in stack if k == "method"]
    cls = types[-1] if types else ""
    if methods:
        return f"{cls}.{methods[-1]}" if cls else methods[-1]
    return cls


def method_annotations(lines, mline, lineno):
    """Annotationen/Signatur oberhalb der Methode, die lineno umschließt."""
    target = mline.get(lineno)
    j = lineno
    while j > 1 and mline.get(j - 1) == target:
        j -= 1
    return "\n".join(lines[max(0, j - 8): j + 1])


# ---------------------------------------------------------------- Zuordnungen

def layer(path):
    p = "/" + path
    name = p.rsplit("/", 1)[-1]
    if p.endswith(".xml"):
        return "sonstige"
    if "/rest/resource/" in p:
        return "resource"
    if name.endswith("Filter.java") or name.endswith("Interceptor.java") \
            or "/filter/" in p or "/filters/" in p:
        return "filter"
    if name.endswith("Servlet.java") or "/servlets/" in p:
        return "servlet"
    if "/ui/struts2/" in p and "/ui/struts2/util/" not in p:
        return "action"
    if "/dao/" in p or name.endswith("Dao.java"):
        return "dao"
    if "/business/" in p and "Manager" in name:
        return "manager"
    return "sonstige"


def authz_subtype_hint(pid, lines, idx):
    """Vorschlag anon/perm für authz_fail (nur Vorschlag, keine Entscheidung)."""
    if pid == "T1":
        return "anon"
    if pid in ("T2", "T4", "T4b", "R15"):
        return "perm"
    if pid == "T3":
        ctx = "\n".join(lines[max(0, idx - 3): idx + 1])
        if re.search(r"!\s*authenticate\(\)", ctx):
            return "anon"
        if re.search(r"BaseFunction|checkPermission|getTargetIdList|PermType", ctx):
            return "perm"
    return "anon/perm unklar"


def hint_for(pid, types, base_hint, lines, idx):
    parts = [base_hint] if base_hint else []
    if "sequence_fail" in types and FRAGLICH not in " ".join(parts):
        parts.append("sequence_fail " + FRAGLICH)
    if "authz_fail" in types:
        parts.append("Unterart-Vorschlag: " + authz_subtype_hint(pid, lines, idx))
    return "; ".join(parts)


# ---------------------------------------------------------------- Suche

def scan_file(app, rel, text, is_xml, patterns):
    lines = text.split("\n")
    if is_xml:
        masked, state = text, ["c"] * len(text)
        mline = {}
    else:
        masked, state = mask_java(text)
        mline = method_per_line(masked)
    # Zeilenanfänge für Positionsprüfung
    offsets, pos = [], 0
    for ln in lines:
        offsets.append(pos)
        pos += len(ln) + 1
    log_lines = {i for i, ln in enumerate(lines)
                 if LOG_CALL.search(masked[offsets[i]: offsets[i] + len(ln)])}
    rows = []
    for pid, rx, types, base_hint, opt in patterns:
        if is_xml and not opt.get("xml"):
            continue
        if opt.get("path") and opt["path"] not in "/" + rel:
            continue
        creg = re.compile(rx)
        for idx, ln in enumerate(lines):
            # import-/package-Zeilen sind keine Codestellen
            if not is_xml and IMPORT_LINE.match(ln):
                continue
            hit = None
            for m in creg.finditer(ln):
                if state[offsets[idx] + m.start()] != "k":
                    hit = m
                    break
            if not hit:
                continue
            lineno = idx + 1
            method = mline.get(lineno, "") if not is_xml else "-"
            if opt.get("write_method"):
                if not HTTP_WRITE.search(method_annotations(lines, mline, lineno)):
                    continue
            if pid == "R16":
                mm = re.search(r"public\s+String\s+(\w+)", ln)
                cls = method.split(".")[0] if method else ""
                method = f"{cls}.{mm.group(1)}" if cls else mm.group(1)
            code = ""
            if opt.get("code"):
                cm = STRING_ARG.search(ln)
                code = cm.group(1) if cm else ""
            near = any(j in log_lines for j in range(idx - 3, idx + 4))
            rows.append({
                "datei": rel,
                "schicht": layer(rel),
                "methode": method,
                "zeile": lineno,
                "muster": pid,
                "kandidaten_typen": ";".join(types),
                "hinweis": hint_for(pid, types, base_hint, lines, idx),
                "fehlercode": code,
                "log_in_naehe": "ja" if near else "nein",
                "codezeile": ln.strip(),
            })
    return rows, len(lines) - (1 if text.endswith("\n") else 0)


def check_tree(app, cfg, tree):
    try:
        head = subprocess.run(["git", "-C", str(tree), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        print(f"Warnung: {app}: HEAD von {tree} nicht ermittelbar", file=sys.stderr)
        return
    if head not in (cfg.get("sha"), cfg.get("measured_head")):
        print(f"Warnung: {app}: HEAD {head} weder sha noch measured_head", file=sys.stderr)
    return head


def run(app, targets, events):
    cfg = targets[app]
    tree = Path(cfg["measurement_tree"]).expanduser()
    head = check_tree(app, cfg, tree)
    patterns = PATTERNS[app]
    files = []
    for d in SCOPE[app]["java"]:
        files += [(p, False) for p in sorted((tree / d).rglob("*.java"))]
    files += [(tree / x, True) for x in SCOPE[app]["xml"]]

    all_rows, summary = [], []
    for path, is_xml in files:
        rel = path.relative_to(tree).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        rows, nlines = scan_file(app, rel, text, is_xml, patterns)
        if not rows:
            continue
        all_rows += rows
        per_type = {e: set() for e in events}
        for r in rows:
            for t in r["kandidaten_typen"].split(";"):
                per_type.setdefault(t, set()).add(r["zeile"])
        summary.append({"datei": rel, "schicht": layer(rel), "zeilen": nlines,
                        "kandidatenzeilen": len({r["zeile"] for r in rows}),
                        **{e: len(per_type[e]) for e in events}})

    cols = ["datei", "schicht", "methode", "zeile", "muster", "kandidaten_typen",
            "hinweis", "fehlercode", "log_in_naehe", "codezeile"]
    write_csv(OUT_DIR / f"candidates_{app}.csv", cols, all_rows, app, head)
    scols = ["datei", "schicht", "zeilen", "kandidatenzeilen"] + events
    write_csv(OUT_DIR / f"candidates_{app}_files.csv", scols, summary, app, head)

    by_pattern = {pid: 0 for pid, *_ in patterns}
    for r in all_rows:
        by_pattern[r["muster"]] += 1
    print(f"{app}: {len(all_rows)} Kandidaten in {len(summary)} Dateien")
    print("  je Muster: " + ", ".join(f"{k}={v}" for k, v in by_pattern.items()))
    return all_rows, summary


def write_csv(path, cols, rows, app, head):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(f"{HEADER_NOTE} app={app} head={head}\n")
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main(argv):
    targets = load_yaml(ROOT / "targets.yaml")
    events = operationalized_events()
    apps = argv or ["teedy", "roller"]
    for app in apps:
        if app not in PATTERNS:
            sys.exit(f"Unbekannte Anwendung: {app}")
        run(app, targets, events)


if __name__ == "__main__":
    main(sys.argv[1:])
