"""Felder (FF2 a), verbotene Daten und Zeileninjektion (FF3), Struktur (FF2 b,
vorläufig) je Log-Aufruf. Fassung 3 nach D18, D20, D29, D30, D40 und D42 mit zwei Nachträgen.

Alle Wortlisten stehen in wortlisten.yaml. Erkannt wird am Namen und am
festen Text; es gibt keinen Datenfluss über die Datei hinaus.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from javamodel import Call, JavaFile, Method, line, named, norm, text, walk

VAL = "\x00"  # Stelle eines Laufzeitwerts im festen Text
SEP = "\x01"  # Grenze zwischen zwei Textstücken
JA, NEIN, NA = "ja", "nein", "n. a."
FIELDS = ["F11", "F10", "F12", "F19", "F18", "F20"]
ORDER = {None: 0, "vermutet": 1, "belegt": 2}
STRINGISH = {"String", "CharSequence", "StringBuilder", "StringBuffer", "Object"}
# Aufrufe, die keine Zeichenkette liefern (Zahl oder Wahrheitswert)
NO_STRING_RESULT = {"length", "size", "hashCode", "contains", "startsWith", "endsWith", "matches", "indexOf"}
REPLACERS = {"replace", "replaceAll"}
FORMATTERS = {("String", "format"), ("MessageFormat", "format")}
LITERALS = {
    "decimal_integer_literal", "hex_integer_literal", "octal_integer_literal", "binary_integer_literal",
    "decimal_floating_point_literal", "hex_floating_point_literal", "true", "false", "null_literal",
    "character_literal", "string_literal", "class_literal",
}
COMPARE_OPS = {"==", "!=", "<", ">", "<=", ">=", "&&", "||", "instanceof"}
_UMLAUT = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


def fold(s: str) -> str:
    """Kleinschreibung, Umlaute gleichgesetzt (D40 (29))."""
    return s.lower().translate(_UMLAUT)


def tokens(s: str) -> list[str]:
    """Wörter des festen Texts; "_" trennt, Werte und Grenzen bleiben als Marke."""
    return re.findall(r"[a-z0-9]+|[\x00\x01]", fold(s))


def has_phrase(toks: list[str], phrase: str) -> bool:
    want = tokens(phrase)
    n = len(want)
    return any(toks[i : i + n] == want for i in range(len(toks) - n + 1))


def name_parts(name: str) -> list[str]:
    return [p.lower() for p in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", name)]


def name_has(name: str, word: str) -> bool:
    """Der Name enthält das Wort; kurze Wörter nur als eigener Namensteil."""
    w = word.lower().replace("_", "")
    if len(w) <= 3:
        return w in name_parts(name)
    return w in name.lower().replace("_", "")


class Lists:
    def __init__(self, path: Path | None = None):
        path = path or Path(__file__).resolve().parent / "wortlisten.yaml"
        with open(path, encoding="utf-8") as f:
            d = yaml.safe_load(f)
        self.raw = d
        ev = d["ereignistypen"]
        self.with_object = set(ev["mit_objekt"])
        self.failure = set(ev["fehlschlag"])
        self.success = set(ev["erfolg"])
        self.event_keys = {k.lower().replace("_", "") for k in d["ereignistyp"]["schluessel"]}
        self.bool_types = set(d["wahrheitswert_typen"])
        self.struts_packages = d["zeileninjektion"]["quellen"]["struts_pakete"]
        self.user_names = d["benutzer"]["namen"]
        self.user_excluded = [x.lower().replace("_", "") for x in d["benutzer"]["ausgenommen"]]
        self.address_calls = {x.lower() for x in d["quelladresse"]["aufrufe"]}
        self.object_names = d["objekt"]["namen"]
        self.result = d["ergebnis"]
        self.reason = d["grund"]
        self.forbidden = d["verbotene_daten"]
        self.check_calls = set(d["pruefungen"]["aufrufe"])
        self.check_ops = set(d["pruefungen"]["vergleiche"])
        self.defuse = d["entschaerfung"]["namen"]
        z = d["zeileninjektion"]
        self.src_annotations = set(z["quellen"]["annotationen"])
        self.src_calls = set(z["quellen"]["aufrufe"])
        self.src_getter_on = {norm(x) for x in z["quellen"]["getter_an"]}
        self.not_user_controlled = set(z["nicht_nutzerkontrolliert"])
        self.relieved_types = set(z["entlastete_typen"])
        self.clean_patterns = z["bereinigung_muster"]
        self.encoders = set(z["encoder"])
        self.corr = d["struktur"]["korrelations_id"]

    def is_user(self, names) -> bool:
        for n in names:
            low = n.lower().replace("_", "")
            for ex in self.user_excluded:
                low = low.replace(ex, "")
            if any(w in low for w in self.user_names):
                return True
        return False

    def is_object(self, names) -> bool:
        """Ein Name aus objekt.namen; der Namensteil "id" zählt nicht, wenn der
        Name auch einen Benutzernamen enthält (userId, actorId; zweiter Nachtrag
        zu D42 (l))."""
        return any(name_has(n, w) for n in names for w in self.object_names
                   if not (w == "id" and self.is_user([n])))


# ----- Sicht auf eine Log-Anweisung ---------------------------------------


@dataclass
class Arg:
    node: object
    ctx: Method | None
    way: str  # verkettung | vorformatiert | platzhalter
    in_template: bool = False  # Teil der Vorlage (V17b)
    subst: dict | None = None  # Parameter der Kette und ihre Argumente (D42 (5))

    @property
    def text(self) -> str:
        return norm(text(self.node))


@dataclass
class View:
    """Eine Log-Anweisung: fester Text mit Marken für Werte, dazu die Werte."""

    node: object
    text: str
    args: list[Arg]
    logger: str
    literals: list = field(default_factory=list)  # feste Literale an der Stelle eines Werts

    @property
    def line(self) -> int:
        return line(self.node)


@dataclass
class Finding:
    zeile: int
    nr: str
    stufe: str  # verboten | hinweis
    argument: str
    einstufung: str = ""  # belegt | vermutet (nur V17a)
    weg: str = ""
    v17b: str = ""


@dataclass
class CallFields:
    call: Call
    views: list[View]
    log_lines: list[int]
    per_site: dict = field(default_factory=dict)  # site_id -> {Feld: ja/nein/n. a.}
    free: dict = field(default_factory=dict)  # ohne Soll-Stelle
    identifiers: list = field(default_factory=list)
    key_value: str = NA
    findings: list = field(default_factory=list)
    exception_logged: bool = False

    def share(self, site_id: str):
        vals = [v for v in self.per_site[site_id].values() if v != NA]
        return sum(v == JA for v in vals) / len(vals) if vals else None


class Analysis:
    def __init__(self, jf: JavaFile, lists: Lists | None = None, event_ids=()):
        self.jf = jf
        self.L = lists or Lists()
        self.event_ids = set(event_ids)
        self.slf4j = "org.slf4j" in jf.source or "org.apache.commons.logging" not in jf.source
        self._vars: dict[int, dict] = {}
        self._fields = self._field_types()
        self._struts_fields = self._setter_fields()
        self._sanitizer: dict[int, bool] = {}
        self._passing: dict[int, bool] = {}

    # ----- Variablen und Typen --------------------------------------------

    @staticmethod
    def _type_name(tnode) -> str:
        return re.sub(r"\s+", "", text(tnode)) if tnode is not None else ""

    def _field_types(self) -> dict[str, str]:
        out = {}
        for n in walk(self.jf.root):
            if n.type == "field_declaration":
                t = self._type_name(n.child_by_field_name("type"))
                for d in n.named_children:
                    if d.type == "variable_declarator" and d.child_by_field_name("name") is not None:
                        out[text(d.child_by_field_name("name"))] = t
        return out

    def _setter_fields(self) -> set[str]:
        """Zeichenketten-Felder einer Struts-Klasse mit öffentlichem Setter (D40 (38))."""
        if not any(p in self.jf.source for p in self.L.struts_packages):
            return set()
        out = set()
        for name, t in self._fields.items():
            if t.split(".")[-1] != "String":
                continue
            for m in self.jf.by_name.get("set" + name[:1].upper() + name[1:], []):
                mods = [c for c in m.node.children if c.type == "modifiers"]
                if mods and "public" in text(mods[0]).split():
                    out.add(name)
        return out

    def vars(self, m: Method | None) -> dict:
        """Parameter und lokale Variablen von m: Typ, Annotationen, Zuweisungen
        und Aufrufe, die den Wert verändern (append)."""
        if m is None:
            return {}
        if m.id in self._vars:
            return self._vars[m.id]
        out: dict[str, dict] = {}
        plist = m.node.child_by_field_name("parameters")
        for p in plist.named_children if plist is not None else []:
            pn = p.child_by_field_name("name")
            if pn is None:
                decl = [c for c in p.named_children if c.type == "variable_declarator"]
                pn = decl[0].child_by_field_name("name") if decl else None
            if pn is None:
                continue
            annos = set()
            for c in walk(p):
                if c.type in ("annotation", "marker_annotation"):
                    an = c.child_by_field_name("name")
                    if an is not None:
                        annos.add(text(an).split(".")[-1])
            out[text(pn)] = {
                "kind": "param", "type": self._type_name(p.child_by_field_name("type")),
                "annos": annos, "values": [], "muts": [],
            }
        for n in walk(m.body):
            if n.type == "local_variable_declaration":
                t = self._type_name(n.child_by_field_name("type"))
                for d in n.named_children:
                    if d.type != "variable_declarator" or d.child_by_field_name("name") is None:
                        continue
                    v = out.setdefault(
                        text(d.child_by_field_name("name")),
                        {"kind": "local", "type": t, "annos": set(), "values": [], "muts": []},
                    )
                    if d.child_by_field_name("value") is not None:
                        v["values"].append(d.child_by_field_name("value"))
            elif n.type in ("enhanced_for_statement", "catch_formal_parameter", "resource"):
                nn = n.child_by_field_name("name")
                if nn is not None:
                    out.setdefault(
                        text(nn),
                        {"kind": "local", "type": self._type_name(n.child_by_field_name("type")) or "?",
                         "annos": set(), "values": [], "muts": [], "opaque": True},
                    )
            elif n.type == "assignment_expression":
                left, right = n.child_by_field_name("left"), n.child_by_field_name("right")
                if left is not None and right is not None and left.type == "identifier" and text(left) in out:
                    out[text(left)]["values"].append(right)
            elif n.type == "expression_statement" and named(n) and named(n)[0].type == "method_invocation":
                root = named(n)[0]
                while root is not None and root.type == "method_invocation":
                    root = root.child_by_field_name("object")
                if root is not None and root.type == "identifier" and text(root) in out:
                    out[text(root)]["muts"].append(named(n)[0])
        self._vars[m.id] = out
        return out

    def _type_class(self, t: str) -> str:
        """string | entlastet | unbekannt | objekt"""
        base = re.sub(r"<.*", "", t).split(".")[-1].replace("[]", "").replace("...", "")
        if base in STRINGISH:
            return "string"
        if base in self.L.relieved_types:
            return "entlastet"
        if not t or base in ("var", "?") or "String" in t:
            return "unbekannt"
        return "objekt"

    # ----- Namen eines Arguments ------------------------------------------

    @staticmethod
    def _call_name(inv) -> str:
        n = inv.child_by_field_name("name")
        return text(n) if n is not None else ""

    def _is_check(self, n) -> bool:
        if n.type == "binary_expression":
            op = n.child_by_field_name("operator")
            return op is not None and text(op) in self.L.check_ops
        if n.type == "unary_expression":
            return any(self._is_check(c) for c in named(n))
        if n.type == "instanceof_expression":
            return True
        return n.type == "method_invocation" and self._call_name(n) in self.L.check_calls

    def _defused(self, n) -> bool:
        return n.type == "method_invocation" and any(name_has(self._call_name(n), w) for w in self.L.defuse)

    def names(self, node, pruned: bool = False) -> list[str]:
        """Bezeichner und Methodennamen eines Ausdrucks. pruned: ohne Prüfungen
        und ohne Werte in einem Hash- oder Maskierungsaufruf (D40 (12), (13))."""
        out, stack = [], [node]
        while stack:
            n = stack.pop()
            if pruned and (self._is_check(n) or self._defused(n)):
                continue
            if n.type == "identifier":
                out.append(text(n))
            stack.extend(n.children)
        return out

    def deep_names(self, arg: Arg) -> list[str]:
        """Namen des Arguments, dazu eine Ebene tief: Rumpf aufgerufener Methoden
        derselben Datei und Anfangswerte lokaler Variablen."""
        out = self.names(arg.node)
        todo = [arg.node]
        vs = self.vars(arg.ctx)
        for n in walk(arg.node):
            if n.type == "identifier" and text(n) in vs and vs[text(n)]["kind"] == "local":
                for v in vs[text(n)]["values"]:
                    out += self.names(v)
                    todo.append(v)
        for root in todo:
            for n in walk(root):
                if n.type == "method_invocation":
                    tgt = self.jf.local_target(n)
                    if tgt is not None:
                        out += self.names(tgt.body)
        return out

    # ----- Zerlegen der Nachricht -----------------------------------------

    @staticmethod
    def _lit(node) -> str:
        t = text(node)
        t = t[1:-1] if len(t) >= 2 and t[0] == '"' and not t.startswith('"""') else t.strip('"')
        return t.replace('\\"', '"')

    def _formatter(self, n) -> bool:
        if n.type != "method_invocation":
            return False
        obj = n.child_by_field_name("object")
        name = self._call_name(n)
        if name == "formatted":
            return True
        return obj is not None and (text(obj).split(".")[-1], name) in FORMATTERS

    def _parts(self, node, ctx, way, subst, template, seen=frozenset()) -> list:
        t = node.type
        if t == "string_literal":
            return [("lit", self._lit(node), way)]
        if t == "parenthesized_expression" and named(node):
            return self._parts(named(node)[0], ctx, way, subst, template, seen)
        if t == "binary_expression":
            op = node.child_by_field_name("operator")
            if op is not None and text(op) == "+":
                left, right = node.child_by_field_name("left"), node.child_by_field_name("right")
                return self._parts(left, ctx, "verkettung", subst, template, seen) + self._parts(
                    right, ctx, "verkettung", subst, template, seen
                )
        if self._formatter(node):
            args = named(node.child_by_field_name("arguments")) if node.child_by_field_name("arguments") else []
            obj = node.child_by_field_name("object")
            out = []
            if self._call_name(node) == "formatted" and obj is not None:
                fmt, rest = obj, args
            else:
                fmt, rest = (args[0] if args else None), args[1:]
            if fmt is not None:
                for p in self._parts(fmt, ctx, "vorformatiert", subst, True, seen):
                    out.append(("fmt",) + p[1:] if p[0] == "lit" else p)
            for a in rest:
                out.append(("fval", Arg(a, ctx, "vorformatiert", template, subst)))
            return out
        if t == "identifier":
            name = text(node)
            if subst and name in subst:
                nodes, c2, s2 = (subst[name] + (None,))[:3]
                out = []
                for n2 in nodes:
                    out += self._parts(n2, c2, way, s2, template, seen)
                return out
            v = self.vars(ctx).get(name)
            if v and v["kind"] == "local" and len(v["values"]) == 1 and not v["muts"] and name not in seen:
                inner = v["values"][0]
                op = inner.child_by_field_name("operator") if inner.type == "binary_expression" else None
                concat = op is not None and text(op) == "+"
                if inner.type == "string_literal" or concat or self._formatter(inner):
                    return self._parts(inner, ctx, way, subst, template, seen | {name})
                if self._through(inner) is not None:
                    fixed = self._parts(inner, ctx, way, subst, template, seen | {name})
                    if self._only_fixed(fixed):
                        return fixed
        thr = self._through(node)
        if thr is not None:
            # fester Text durch eine durchreichende oder bereinigende Methode der Datei
            # oder mit Ersatztext für null oder leer (zweiter Nachtrag zu D42 (j))
            fixed = self._parts(thr, ctx, way, subst, template, seen)
            if self._only_fixed(fixed):
                return fixed
        entries = self._built_entries(node, ctx, subst, seen)
        if entries:
            # geloggtes Objekt mit festen Schlüsseln in add(…)/put(…) (D42 (3))
            out = []
            for k, (vnode, vctx, vsubst) in entries:
                out.append(("lit", (" " if out else "") + k + "=", way))
                out += self._parts(vnode, vctx, way, vsubst, template, seen)
            return out
        appended = self._appended(node, ctx, way, subst, template, seen)
        if appended is not None:
            return appended
        returned = self._value_method_parts(node, ctx, way, subst, template, seen)
        if returned is not None:
            return returned
        return [("val", Arg(node, ctx, way, template, subst))]

    # ----- Durchreichen von festem Text (zweiter Nachtrag zu D42 (j)) -------

    PASS_CALLS = {"trim", "strip", "toString"}
    EMPTY_CALLS = {"isEmpty", "isBlank", "isNotEmpty", "isNotBlank", "trim", "strip", "length"}

    @staticmethod
    def _only_fixed(parts) -> bool:
        return bool(parts) and all(p[0] in ("lit", "fmt") for p in parts)

    def _empty_check(self, cond, value) -> bool:
        """Die Bedingung prüft nur auf null oder leer: Vergleiche mit null oder 0,
        isEmpty/isBlank/isNotEmpty/isNotBlank (auch statisch), trim/strip, length,
        verbunden mit !, &&, ||; sie nennt einen Namen aus dem Wert."""
        ops = {"==", "!=", "&&", "||", "!", ">", "<=", "<"}
        has_check = False
        for n in walk(cond):
            if n.type == "method_invocation":
                if self._call_name(n) not in self.EMPTY_CALLS:
                    return False
                if self._call_name(n) != "trim" and self._call_name(n) != "strip":
                    has_check = True
            elif n.type == "null_literal":
                has_check = True
            elif n.type in LITERALS and not (n.type == "decimal_integer_literal" and text(n) == "0"):
                return False
            elif n.type in ("binary_expression", "unary_expression"):
                if text(n.child_by_field_name("operator")) not in ops:
                    return False
            elif n.type not in ("identifier", "field_access", "parenthesized_expression", "argument_list",
                                "condition", "this") and n.is_named:
                return False
        mine = {text(x) for x in walk(value) if x.type == "identifier"}
        return has_check and bool(mine & {text(x) for x in walk(cond) if x.type == "identifier"})

    def _fallback(self, node):
        """Ersatztext für null oder leer: cond ? "TEXT" : w oder cond ? w : "TEXT";
        liefert w."""
        if node.type != "ternary_expression":
            return None
        cond = node.child_by_field_name("condition")
        a, b = node.child_by_field_name("consequence"), node.child_by_field_name("alternative")
        if cond is None or a is None or b is None:
            return None
        if a.type == "string_literal" and b.type != "string_literal":
            w = b
        elif b.type == "string_literal" and a.type != "string_literal":
            w = a
        else:
            return None
        return w if self._empty_check(cond, w) else None

    def _through(self, node):
        """Ausdruck, dessen festen Text node unverändert weitergibt: das Argument
        einer durchreichenden oder bereinigenden Methode der Datei mit genau einem
        Argument, oder der Wert neben einem Ersatztext für null oder leer."""
        if node.type == "parenthesized_expression" and named(node):
            return self._through(named(node)[0])
        w = self._fallback(node)
        if w is not None:
            return w
        if node.type != "method_invocation":
            return None
        tgt = self.jf.local_target(node)
        args = named(node.child_by_field_name("arguments")) if node.child_by_field_name("arguments") else []
        if tgt is None or len(args) != 1 or len(tgt.params) != 1 or tgt.id in self.jf.logging:
            return None
        if self._sanitizer_method(tgt) or self._passing_method(tgt):
            return args[0]
        return None

    def _passing_method(self, m: Method, seen: frozenset = frozenset()) -> bool:
        """Nachweislich durchreichend: jedes return gibt den Parameter zurück, null,
        den Parameter mit trim/strip/toString oder einem bereinigenden replace,
        über einen Ersatztext für null oder leer oder über eine weitere
        durchreichende oder bereinigende Methode der Datei; eine lokale Variable
        mit genau einer Belegung steht für ihren Wert."""
        if m.id in self._passing:
            return self._passing[m.id]
        if m.id in seen:
            return False
        param = m.params[0]
        loc = self.vars(m)

        def red(e, depth=0) -> bool:
            if depth > 20:
                return False
            if e.type == "parenthesized_expression" and named(e):
                return red(named(e)[0], depth + 1)
            if e.type == "null_literal":
                return True
            if e.type == "identifier":
                if text(e) == param:
                    return True
                v = loc.get(text(e))
                return bool(v and v["kind"] == "local" and len(v["values"]) == 1 and not v["muts"]
                            and red(v["values"][0], depth + 1))
            w = self._fallback(e)
            if w is not None:
                return red(w, depth + 1)
            if e.type == "method_invocation":
                obj = e.child_by_field_name("object")
                args = named(e.child_by_field_name("arguments")) if e.child_by_field_name("arguments") else []
                name = self._call_name(e)
                if obj is not None and obj.type != "this" and (
                        (name in self.PASS_CALLS and not args) or (name in REPLACERS and self._sanitizes(e))):
                    return red(obj, depth + 1)
                tgt = self.jf.local_target(e)
                if tgt is not None and len(args) == 1 and len(tgt.params) == 1 and tgt.id not in self.jf.logging \
                        and (self._sanitizer_method(tgt) or self._passing_method(tgt, seen | {m.id})):
                    return red(args[0], depth + 1)
            return False

        rets = [r for r in walk(m.body) if r.type == "return_statement"]
        ok = bool(rets) and all(named(r) and red(named(r)[0]) for r in rets)
        if not seen:
            self._passing[m.id] = ok
        return ok

    # ----- Aufbau der Nachricht über add(…)/put(…) (D42 (3)) ---------------

    BUILD_CALLS = {"toString", "build"}
    PUT_CALLS = {"add", "put"}

    def _const(self, node, ctx, subst):
        """Fester Text eines Ausdrucks: Textliteral, auch über einen Parameter,
        für den beim Aufruf ein Textliteral eingesetzt ist."""
        if node.type == "string_literal":
            return self._lit(node)
        if node.type == "identifier" and subst and text(node) in subst:
            nodes, c2, s2 = (subst[text(node)] + (None,))[:3]
            if len(nodes) == 1:
                return self._const(nodes[0], c2, s2)
        return None

    def _object_var(self, node, ctx, subst, seen):
        """Lokale Variable (auch über einen eingesetzten Parameter), deren Objekt
        der Ausdruck liefert: x, x.toString(), x.build().toString(), oder eine
        lokale Variable, die genau einmal mit einem solchen Ausdruck belegt wird."""
        while node.type == "method_invocation" and self._call_name(node) in self.BUILD_CALLS \
                and not named(node.child_by_field_name("arguments")):
            node = node.child_by_field_name("object")
            if node is None:
                return None
        if node.type != "identifier":
            return None
        name = text(node)
        if subst and name in subst:
            nodes, c2, s2 = (subst[name] + (None,))[:3]
            return self._object_var(nodes[0], c2, s2, seen) if len(nodes) == 1 else None
        v = self.vars(ctx).get(name)
        if not v or v["kind"] != "local" or name in seen:
            return None
        if v["muts"] or self._passed_to_local(name, ctx):
            return name, ctx, subst
        if len(v["values"]) == 1:
            return self._object_var(v["values"][0], ctx, subst, seen | {name})
        return None

    def _passed_to_local(self, name, ctx) -> bool:
        for n in walk(ctx.body):
            if n.type == "method_invocation" and self.jf.local_target(n) is not None:
                args = n.child_by_field_name("arguments")
                if args is not None and any(a.type == "identifier" and text(a) == name for a in named(args)):
                    return True
        return False

    def _puts_on(self, name, ctx, subst, calls=None):
        """add(…)/put(…) (oder die Aufrufe in calls) an der Variablen name in ctx,
        als Anweisung oder Kette: (Aufruf, Kontext, Einsetzung); dazu dieselben
        Aufrufe am Parameter einer Methode der Datei, der die Variable übergeben
        wird (eine Ebene)."""
        calls = calls or self.PUT_CALLS
        out = []
        for n in walk(ctx.body):
            if n.type != "method_invocation":
                continue
            if self._call_name(n) in calls:
                root = n.child_by_field_name("object")
                while root is not None and root.type == "method_invocation" and self._call_name(root) in calls:
                    root = root.child_by_field_name("object")
                if root is not None and root.type == "identifier" and text(root) == name:
                    out.append(((n.start_byte, 0, n.end_byte), n, ctx, subst))
                continue
            tgt = self.jf.local_target(n)
            args = named(n.child_by_field_name("arguments")) if n.child_by_field_name("arguments") else []
            if tgt is None or tgt.id == ctx.id:
                continue
            for p, a in zip(tgt.params, args):
                if a.type == "identifier" and text(a) == name:
                    inner = {q: ([b], ctx, subst) for q, b in zip(tgt.params, args)}
                    for x in walk(tgt.body):
                        if x.type == "method_invocation" and self._call_name(x) in calls:
                            r = x.child_by_field_name("object")
                            while r is not None and r.type == "method_invocation" and self._call_name(r) in calls:
                                r = r.child_by_field_name("object")
                            if r is not None and r.type == "identifier" and text(r) == p:
                                out.append(((n.start_byte, x.start_byte, x.end_byte), x, tgt, inner))
        # Reihenfolge wie im Ablauf: bei einer aufgerufenen Methode zählt die Stelle des
        # Aufrufs; in einer Kette kommt der innere Aufruf (früheres Ende) zuerst
        return [e[1:] for e in sorted(out, key=lambda e: e[0])]

    def _built_entries(self, node, ctx, subst, seen=frozenset()):
        """Feste Schlüssel und Werte des geloggten Objekts (D42 (3)):
        add/put mit festem Schlüssel; eine Schleife über die Einträge einer
        übergebenen Map bringt deren put-Aufrufe mit festem Schlüssel ein."""
        if ctx is None or node.type not in ("identifier", "method_invocation"):
            return []
        found = self._object_var(node, ctx, subst, seen)
        if found is None:
            return []
        name, c, s = found
        entries = []
        for inv, ictx, isubst in self._puts_on(name, c, s):
            args = named(inv.child_by_field_name("arguments")) if inv.child_by_field_name("arguments") else []
            if len(args) < 2:
                continue
            key = self._const(args[0], ictx, isubst)
            if key is not None:
                entries.append((key, (args[1], ictx, isubst)))
                continue
            entries += self._map_loop_entries(args[0], ictx, isubst)
        return entries

    APPEND_CALLS = {"append"}

    def _appended(self, node, ctx, way, subst, template, seen):
        """Geloggtes Objekt, das mit append(…) aufgebaut wird (Nachtrag zu D42 (c)):
        die Argumente aller append-Aufrufe in der Reihenfolge des Ablaufs, festes
        Text- oder Zeichenliteral als fester Text. None, wenn kein append mit
        festem Text vorkommt."""
        if ctx is None or node.type not in ("identifier", "method_invocation"):
            return None
        found = self._object_var(node, ctx, subst, seen)
        if found is None:
            return None
        name, c, s = found
        out = []
        for inv, ictx, isubst in self._puts_on(name, c, s, self.APPEND_CALLS):
            args = named(inv.child_by_field_name("arguments")) if inv.child_by_field_name("arguments") else []
            if len(args) != 1:
                continue
            if args[0].type == "character_literal":
                out.append(("lit", text(args[0])[1:-1].replace("\\'", "'"), way))
            else:
                out += self._parts(args[0], ictx, way, isubst, template, seen)
        return out if any(p[0] == "lit" for p in out) else None

    def _value_method(self, node):
        """Methode der Datei, die nur einen Wert liefert: loggt nicht und hat
        genau ein return, und zwar mit Wert. (Methode, Ausdruck des return)."""
        if node.type != "method_invocation":
            return None
        tgt = self.jf.local_target(node)
        if tgt is None or tgt.id in self.jf.logging:
            return None
        rets = [r for r in walk(tgt.body) if r.type == "return_statement"]
        if len(rets) != 1 or not named(rets[0]):
            return None
        return tgt, named(rets[0])[0]

    def _value_method_parts(self, node, ctx, way, subst, template, seen):
        """Fester Text, den eine Methode zurückgibt, die nur einen Wert liefert
        (Nachtrag zu D42 (c)), eine Ebene tief: die Parameter durch die Argumente
        des Aufrufs ersetzt. Die Laufzeitwerte bleiben der Aufruf selbst (ein
        Wert an der ersten Stelle, sonst nur die Marke). None, wenn der
        zurückgegebene Ausdruck keinen festen Text hat."""
        if "#wert" in seen:
            return None
        got = self._value_method(node)
        if got is None:
            return None
        tgt, expr = got
        args = named(node.child_by_field_name("arguments")) if node.child_by_field_name("arguments") else []
        bound = {p: ([a], ctx, subst) for p, a in zip(tgt.params, args)}
        inner = self._parts(expr, tgt, way, bound, template, seen | {"#wert"})
        if not any(p[0] in ("lit", "fmt") for p in inner):
            return None
        out, placed = [], False
        for p in inner:
            if p[0] in ("lit", "fmt"):
                out.append(p)
            elif not placed:
                out.append((p[0], Arg(node, ctx, way, template, subst)))
                placed = True
            elif p[0] == "val":
                out.append(("lit", VAL, way))
        return out

    def _map_loop_entries(self, keynode, ctx, subst):
        """Schlüssel e.getKey() aus for (… e : m.entrySet()): die put-Aufrufe mit
        festem Schlüssel an der Map m (auch über einen eingesetzten Parameter)."""
        if keynode.type != "method_invocation" or self._call_name(keynode) != "getKey":
            return []
        ent = keynode.child_by_field_name("object")
        if ent is None or ent.type != "identifier":
            return []
        loop = keynode.parent
        while loop is not None and loop.type != "enhanced_for_statement":
            loop = loop.parent
        if loop is None:
            return []
        lname = loop.child_by_field_name("name")
        value = loop.child_by_field_name("value")
        if lname is None or text(lname) != text(ent) or value is None:
            return []
        if value.type == "method_invocation" and self._call_name(value) == "entrySet":
            value = value.child_by_field_name("object")
        if value is None or value.type != "identifier":
            return []
        mname, mctx, msubst = text(value), ctx, subst
        if msubst and mname in msubst:
            nodes, c2, s2 = (msubst[mname] + (None,))[:3]
            if len(nodes) != 1 or nodes[0].type != "identifier":
                return []
            mname, mctx, msubst = text(nodes[0]), c2, s2
        out = []
        for inv, ictx, isubst in self._puts_on(mname, mctx, msubst):
            args = named(inv.child_by_field_name("arguments")) if inv.child_by_field_name("arguments") else []
            if len(args) >= 2 and (key := self._const(args[0], ictx, isubst)) is not None:
                out.append((key, (args[1], ictx, isubst)))
        return out

    def view(self, inv, ctx: Method | None, subst: dict | None = None) -> View:
        args = named(inv.child_by_field_name("arguments")) if inv.child_by_field_name("arguments") else []
        pieces, vals, extra = [], [], []
        if args:
            for p in self._parts(args[0], ctx, "platzhalter", subst, self.slf4j):
                if p[0] == "lit":
                    pieces.append(re.sub(r"\{\d*\}", VAL, p[1]))
                elif p[0] == "fmt":
                    pieces.append(re.sub(r"\{\d*\}|%[-+#0-9.,]*[a-zA-Z]", VAL, p[1]))
                elif p[0] == "fval":
                    vals.append(p[1])  # Wert einer Formatvorlage: steht dort schon als Marke
                else:
                    pieces.append(VAL)
                    vals.append(p[1])
        for a in args[1:]:
            for p in self._parts(a, ctx, "platzhalter", subst, False):
                if p[0] in ("lit", "fmt"):
                    extra.append(p[1])  # festes Literal als Wert: bleibt fester Text
                else:
                    if p[1].way == "verkettung":
                        p[1].way = "platzhalter"
                    vals.append(p[1])
        obj = inv.child_by_field_name("object")
        fixed = "".join(pieces) + "".join(SEP + e for e in extra)
        return View(inv, fixed, vals, norm(text(obj)) if obj is not None else "", extra)

    def views(self, call: Call) -> list[View]:
        """Log-Anweisungen hinter einem Aufruf: bei einer Hilfsmethode über die
        Kette der Log-Methoden bis zur Anweisung, die das Log schreibt (D42 (1)),
        die Parameter jeder Ebene durch die Argumente des Aufrufs ersetzt;
        Notfall-Logs im Fangblock zählen nicht (D42 (2))."""
        if call.helper is None:
            return [self.view(call.node, call.method)]
        out = self._helper_views(call.helper, call.node, call.method, None, frozenset())
        if out:
            return out
        site_args = named(call.node.child_by_field_name("arguments")) if call.node.child_by_field_name("arguments") else []
        fixed = SEP.join(re.sub(r"\{\d*\}", VAL, t) for t in call.templates)
        vals = [Arg(a, call.method, "platzhalter") for a in site_args if a.type != "string_literal"]
        fixed += "".join(SEP + self._lit(a) for a in site_args if a.type == "string_literal")
        return [View(call.node, fixed, vals, "")]

    def _subst(self, helper: Method, inv, ctx: Method | None, outer) -> dict:
        site_args = named(inv.child_by_field_name("arguments")) if inv.child_by_field_name("arguments") else []
        subst = {p: ([a], ctx, outer) for p, a in zip(helper.params, site_args)}
        plist = helper.node.child_by_field_name("parameters")
        last = plist.named_children[-1] if plist is not None and plist.named_children else None
        if last is not None and last.type == "spread_parameter" and helper.params:
            # variable Argumentliste: alle übrigen Argumente des Aufrufs
            n = len(helper.params) - 1
            subst[helper.params[-1]] = (site_args[n:], ctx, outer)
        return subst

    def _helper_views(self, helper: Method, inv, ctx, outer, seen) -> list[View]:
        subst = self._subst(helper, inv, ctx, outer)
        out = [self.view(log, helper, subst) for log in self.jf.direct_logs.get(helper.id, [])
               if not self.jf.emergency(helper, log)]
        for inv2, tgt in self.jf.local_calls.get(helper.id, []):
            if tgt.id in seen or not self.jf.chain_target(helper, tgt) or self.jf.emergency(helper, inv2):
                continue
            out += self._helper_views(tgt, inv2, helper, subst, seen | {helper.id})
        return out

    # ----- Felder ---------------------------------------------------------

    def identifiers(self, fixed: str) -> list[str]:
        """Feste Bezeichner nach D30 (7) und D40 (36): Kleinbuchstaben und
        Ziffern oder Großbuchstaben und Ziffern, mindestens ein Unterstrich
        oder Punkt, nicht vor einem "="; hinter einem "=" (auch mit
        Anführungszeichen oder "[" dazwischen) nur als Wert eines Schlüssels
        für den Ereignistyp. Ein Stück, das an einen Laufzeitwert
        stößt, zählt nicht (D40 (7))."""
        out = []
        for m in re.finditer(r"[A-Za-z0-9_.]+", fixed):
            w = m.group(0).rstrip(".")
            end = m.start() + len(w)
            before = fixed[m.start() - 1] if m.start() else ""
            after = fixed[end] if end < len(fixed) else ""
            if before == VAL or after in ("=", VAL):
                continue
            # zwischen "=" und dem Wert darf ein Anführungszeichen oder "[" stehen
            opened = before in ("\"", "'", "[") and fixed[m.start() - 2 : m.start() - 1] == "="
            if before == "=" or opened:
                k = re.search(r"(?<![A-Za-z0-9_.])([A-Za-z_]+)=[\"'\[]?$", fixed[: m.start()])
                if k is None or k.group(1).lower().replace("_", "") not in self.L.event_keys:
                    continue
            lower = re.fullmatch(r"[a-z0-9]+(?:[._][a-z0-9]+)+", w) and re.search(r"[a-z]", w)
            upper = re.fullmatch(r"[A-Z0-9]+(?:[._][A-Z0-9]+)+", w) and re.search(r"[A-Z]", w)
            if lower or upper:
                out.append(w)
        return out

    @staticmethod
    def _has_field(fixed: str, names) -> bool:
        low = fold(fixed)
        return any(re.search(r"(?<![a-z0-9])" + re.escape(fold(n)) + r"\s*=", low) for n in names)

    def _result(self, v: View, event: str | None) -> bool:
        r = self.L.result
        if self._has_field(v.text, r["felder"]):
            return True
        words = list(r["woerter"]) + list(r["je_typ"].get(event, []))
        if event in self.L.success:
            words += r["verben_vergangenheit"]
        toks = tokens(v.text)
        return any(has_phrase(toks, w) for w in words)

    def _exception_args(self, v: View) -> list[Arg]:
        """Argumente, die das gefangene Ausnahmeobjekt (oder seine Meldung) sind."""
        out = []
        for a in v.args:
            root = a.node
            while root is not None and root.type == "method_invocation":
                root = root.child_by_field_name("object")
            if root is None or root.type != "identifier":
                continue
            p = a.node.parent
            while p is not None:
                if p.type == "catch_clause":
                    params = [c for c in p.named_children if c.type == "catch_formal_parameter"]
                    pn = params[0].child_by_field_name("name") if params else None
                    if pn is not None and text(pn) == text(root):
                        out.append(a)
                        break
                p = p.parent
        return out

    def _reason(self, v: View, event: str | None) -> bool:
        g = self.L.reason
        if self._has_field(v.text, g["felder"]):
            return True
        if event in g["ausnahmeobjekt_bei"] and self._exception_args(v):
            return True
        toks = tokens(v.text)
        return any(has_phrase(toks, w) for w in g["woerter_englisch"] + g["woerter_deutsch"])

    def _user_args(self, v: View) -> list[Arg]:
        return [a for a in v.args if self.L.is_user(self.deep_names(a))]

    def _address(self, v: View) -> bool:
        return any(n.lower() in self.L.address_calls for a in v.args for n in self.deep_names(a))

    def _target_param(self, a: Arg) -> bool:
        if a.node.type != "identifier":
            return False
        v = self.vars(a.ctx).get(text(a.node))
        return bool(v and v["kind"] == "param" and "PathParam" in v["annos"])

    def _object(self, v: View) -> bool:
        """Ein Argument benennt das Ziel; das Argument, das als Benutzer zählt,
        zählt nicht zugleich als Objekt (D40 (26))."""
        users = self._user_args(v)
        for a in v.args:
            if not (self.L.is_object(self.names(a.node)) or self._target_param(a)):
                continue
            if not users or any(u is not a for u in users):
                return True
        return False

    def fields_of(self, v: View, site: dict | None) -> dict:
        event = site["event_id"] if site else None
        yn = lambda b: JA if b else NEIN  # noqa: E731
        out = {
            "F11": yn(bool(self._user_args(v))),
            "F10": yn(self._address(v)),
            "F12": yn(bool(self.identifiers(v.text))),
            "F19": yn(self._result(v, event)),
            "F18": NA,
            "F20": yn(self._reason(v, event)),
        }
        if site is None:
            return out
        if not site.get("user_available", True):
            out["F11"] = NA
        if not site.get("request_available", True):
            out["F10"] = NA
        if event in self.L.with_object and site.get("object_required", True):
            out["F18"] = yn(self._object(v))
        if event not in self.L.failure:
            out["F20"] = NA
        return out

    @staticmethod
    def _merge(rows: list[dict]) -> dict:
        """Mehrere Log-Anweisungen einer Hilfsmethode: Ein Feld gilt nur als
        erfüllt, wenn jede Anweisung es erfüllt."""
        out = {}
        for f in FIELDS:
            vals = [r[f] for r in rows]
            out[f] = NA if all(x == NA for x in vals) else (JA if all(x in (JA, NA) for x in vals) else NEIN)
        return out

    # ----- Verbotene Daten ------------------------------------------------

    def _var_type(self, a: Arg, name: str) -> str:
        v = self.vars(a.ctx).get(name)
        return v["type"] if v else self._fields.get(name, "")

    def _forbidden_names(self, a: Arg) -> list[str]:
        if a.node.type == "identifier" and self._var_type(a, text(a.node)) in self.L.bool_types:
            return []  # Wahrheitswert (D40 (37))
        out = self.names(a.node, pruned=True)
        for n in walk(a.node):
            if n.type == "method_invocation" and not (self._is_check(n) or self._defused(n)):
                tgt = self.jf.local_target(n)
                if tgt is not None and self._sanitizer_method(tgt) is False:
                    for r in walk(tgt.body):
                        if r.type == "return_statement":
                            out += self.names(r, pruned=True)
        return out

    def forbidden(self, v: View) -> list[Finding]:
        out = []
        for a in v.args:
            names = self._forbidden_names(a)
            for entry in self.L.forbidden:
                hit = any(name_has(n, w) for n in names for w in entry.get("namen", []))
                if not hit and entry.get("aufrufe"):
                    hit = any(n in entry["aufrufe"] for n in names)
                if not hit and entry.get("typen"):
                    hit = any(
                        re.sub(r"<.*", "", self._var_type(a, n)).split(".")[-1] in entry["typen"]
                        for n in names
                    )
                if not hit and entry.get("aufrufketten"):
                    for n in walk(a.node):
                        if n.type == "method_invocation" and self._call_name(n) == "getId":
                            obj = n.child_by_field_name("object")
                            if obj is not None and obj.type == "method_invocation" and self._call_name(obj) == "getSession":
                                hit = True
                lits = [self._lit(n) for n in walk(a.node) if n.type == "string_literal"]
                if not hit and entry.get("literale"):
                    hit = any(x in s for s in lits for x in entry["literale"])
                if not hit and entry.get("ip_literale"):
                    hit = any(re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", s) for s in lits)
                if not hit and entry.get("url_literale"):
                    hit = any("://" in s for s in lits)
                if hit:
                    out.append(Finding(v.line, entry["nr"], entry["stufe"], a.text))
        for s in v.literals:
            for entry in self.L.forbidden:
                if (
                    any(x in s for x in entry.get("literale", []))
                    or (entry.get("ip_literale") and re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", s))
                    or (entry.get("url_literale") and "://" in s)
                ):
                    out.append(Finding(v.line, entry["nr"], entry["stufe"], '"' + s + '"'))
        return out

    # ----- Zeileninjektion ------------------------------------------------

    def _clean_literal(self, node) -> bool:
        raw = text(node).replace("\\\\", "\\")
        return any(p in raw for p in self.L.clean_patterns)

    def _sanitizer_method(self, m: Method, seen: frozenset = frozenset()) -> bool:
        """Der Rumpf ersetzt Zeilenumbrüche oder Steuerzeichen (D40 (16)): mit
        replace/replaceAll, mit einer Schleife über die Zeichen (D42 (4)) oder
        über eine weitere Methode der Datei, die das tut (D42 (5))."""
        if m.id in self._sanitizer:
            return self._sanitizer[m.id]
        if m.id in seen:
            return False
        found = any(
            n.type == "method_invocation"
            and self._call_name(n) in REPLACERS
            and any(s.type in ("string_literal", "character_literal") and self._clean_literal(s) for s in walk(n))
            for n in walk(m.body)
        ) or self._char_loop(m)
        if not found:
            for n in walk(m.body):
                if n.type == "method_invocation":
                    tgt = self.jf.local_target(n)
                    if tgt is not None and tgt.id != m.id and self._sanitizer_method(tgt, seen | {m.id}):
                        found = True
                        break
        if not seen:
            self._sanitizer[m.id] = found
        return found

    @staticmethod
    def _or_operands(e) -> list:
        """Glieder einer Bedingung, die mit || verbunden sind (Klammern aufgelöst)."""
        if e is None:
            return []
        if e.type in ("parenthesized_expression", "condition") and named(e):
            return Analysis._or_operands(named(e)[0])
        if e.type == "binary_expression" and text(e.child_by_field_name("operator")) == "||":
            return Analysis._or_operands(e.child_by_field_name("left")) + Analysis._or_operands(e.child_by_field_name("right"))
        return [e]

    def _char_loop(self, m: Method) -> bool:
        """Schleife über die Zeichen eines Werts (D42 (4)): ein if in der Schleife,
        dessen Bedingung Character.isISOControl(c), den Vergleich c < 32 oder c < 0x20
        (zweiter Nachtrag zu D42 (k)) oder die Vergleiche c == '\\r' und c == '\\n' als
        Glied hat, und dessen Zweig das Zeichen c nicht
        anhängt (ersetzt oder weggelassen)."""
        for loop in walk(m.body):
            if loop.type not in ("for_statement", "enhanced_for_statement", "while_statement", "do_statement"):
                continue
            chars = set()
            if loop.type == "enhanced_for_statement":
                tn, nn = loop.child_by_field_name("type"), loop.child_by_field_name("name")
                if tn is not None and nn is not None and text(tn) in ("char", "int", "Character"):
                    chars.add(text(nn))
            for n in walk(loop):
                if n.type == "local_variable_declaration":
                    tn = n.child_by_field_name("type")
                    if tn is not None and text(tn) in ("char", "int", "Character"):
                        for d in named(n):
                            v = d.child_by_field_name("value") if d.type == "variable_declarator" else None
                            if v is not None and any(x.type == "method_invocation" and self._call_name(x) in ("charAt", "codePointAt")
                                                     for x in walk(v)):
                                chars.add(text(d.child_by_field_name("name")))
            if not chars:
                continue
            for f in walk(loop):
                if f.type != "if_statement":
                    continue
                ops = self._or_operands(f.child_by_field_name("condition"))
                hit = None
                for c in chars:
                    iso = any(o.type == "method_invocation" and self._call_name(o) == "isISOControl"
                              and [text(a) for a in named(o.child_by_field_name("arguments"))] == [c] for o in ops)
                    cmp = set()
                    for o in ops:
                        if o.type == "binary_expression" and text(o.child_by_field_name("operator")) == "==":
                            sides = {text(o.child_by_field_name("left")), text(o.child_by_field_name("right"))}
                            if c in sides:
                                cmp |= sides & {"'\\r'", "'\\n'"}
                    below = any(  # c < 32, auch c < 0x20 (zweiter Nachtrag zu D42 (k) mit Ergänzung)
                        o.type == "binary_expression"
                        and ((text(o.child_by_field_name("operator")) == "<"
                              and text(o.child_by_field_name("left")) == c
                              and text(o.child_by_field_name("right")).lower() in ("32", "0x20"))
                             or (text(o.child_by_field_name("operator")) == ">"
                                 and text(o.child_by_field_name("left")).lower() in ("32", "0x20")
                                 and text(o.child_by_field_name("right")) == c))
                        for o in ops)
                    if iso or below or cmp == {"'\\r'", "'\\n'"}:
                        hit = c
                        break
                if hit is None:
                    continue
                cons = f.child_by_field_name("consequence")
                keeps = any(x.type == "method_invocation" and any(
                    a.type == "identifier" and text(a) == hit for a in named(x.child_by_field_name("arguments")))
                    for x in walk(cons))
                if not keeps:
                    return True
        return False

    def _sanitizes(self, inv) -> bool:
        name = self._call_name(inv)
        if name in self.L.encoders:
            return True
        if name in REPLACERS:
            args = inv.child_by_field_name("arguments")
            return args is not None and any(
                s.type in ("string_literal", "character_literal") and self._clean_literal(s) for s in walk(args)
            )
        tgt = self.jf.local_target(inv)
        return tgt is not None and self._sanitizer_method(tgt)

    def taint(self, node, ctx: Method | None, seen: frozenset = frozenset(), depth: int = 0, subst: dict | None = None):
        """None | "vermutet" | "belegt" für einen Ausdruck in der Methode ctx.
        subst: Parameter der Kette von Hilfsmethoden und ihre Argumente; der
        Wert wird bis zum Aufruf verfolgt (D42 (5))."""
        worst = lambda xs: max(xs, key=ORDER.get, default=None)  # noqa: E731
        t = node.type
        if t == "identifier" and subst and text(node) in subst:
            nodes, c2, s2 = (subst[text(node)] + (None,))[:3]
            return worst([self.taint(n, c2, frozenset(), depth, s2) for n in nodes])
        if t in LITERALS:
            return None
        if t == "method_invocation":
            name = self._call_name(node)
            obj = node.child_by_field_name("object")
            args = named(node.child_by_field_name("arguments")) if node.child_by_field_name("arguments") else []
            if self._sanitizes(node) or self._is_check(node) or name in NO_STRING_RESULT:
                return None
            if name in self.L.not_user_controlled:
                return None
            if name in self.L.src_calls:
                return "belegt"
            if obj is not None and re.match(r"(get|is)[A-Z]", name) and norm(text(obj)).removeprefix("this.") in self.L.src_getter_on:
                return "belegt"
            tgt = self.jf.local_target(node)
            if tgt is not None:
                # Durchgereichter Wert (D42 (9)): Ein Argument aus derselben Methode läuft
                # durch eine Methode der Datei, die nachweislich nichts bereinigt, und behält
                # seine Einstufung. Was erst im Rumpf entsteht, ist höchstens vermutet.
                passed = worst([self.taint(a, ctx, seen, depth, subst) for a in args])
                inner = []
                if depth == 0:
                    # im Rumpf stehen für die Parameter die Argumente des Aufrufs (D42 (5))
                    bound = {p: ([a], ctx, subst) for p, a in zip(tgt.params, args)}
                    for r in walk(tgt.body):
                        if r.type == "return_statement" and named(r):
                            inner.append(self.taint(named(r)[0], tgt, frozenset(), 1, bound))
                return worst([passed] + ["vermutet" if any(inner) else None])
            parts = list(args) + ([obj] if obj is not None else [])
            return worst([self.taint(p, ctx, seen, depth, subst) for p in parts])
        if t == "identifier":
            name = text(node)
            v = self.vars(ctx).get(name)
            if v is None and name in self._struts_fields and name not in seen:
                return "vermutet"  # das Rahmenwerk befüllt das Feld aus der Anfrage (D40 (38))
            if v is None or name in seen or v.get("opaque"):
                return None
            cls = self._type_class(v["type"])
            if cls in ("entlastet", "objekt"):
                return None
            if v["kind"] == "param":
                if v["annos"] & self.L.src_annotations:
                    return "belegt" if cls == "string" else "vermutet"
                return "vermutet"
            got = worst([self.taint(x, ctx, seen | {name}, depth, subst) for x in v["values"] + v["muts"]])
            return "vermutet" if got == "belegt" and cls == "unbekannt" else got
        if t == "binary_expression":
            op = node.child_by_field_name("operator")
            if op is not None and text(op) in COMPARE_OPS:
                return None
        if t == "cast_expression":
            tn = node.child_by_field_name("type")
            if tn is not None and self._type_class(self._type_name(tn)) == "entlastet":
                return None
        if t == "field_access":
            obj, f = node.child_by_field_name("object"), node.child_by_field_name("field")
            own = obj is not None and obj.type == "this" and f is not None and text(f) in self._struts_fields
            return "vermutet" if own else None
        if t in ("lambda_expression", "instanceof_expression"):
            return None
        return worst([self.taint(c, ctx, seen, depth, subst) for c in named(node)])

    def injection(self, v: View) -> list[Finding]:
        out = []
        for a in v.args:
            got = self.taint(a.node, a.ctx, subst=a.subst)
            if got:
                out.append(
                    Finding(
                        v.line, "V17a", "verboten" if got == "belegt" else "hinweis", a.text,
                        einstufung=got, weg=a.way, v17b=JA if a.in_template else NEIN,
                    )
                )
        return out

    # ----- Struktur -------------------------------------------------------

    @staticmethod
    def key_value(v: View) -> str:
        """Jeder Wert im Text folgt auf "name=" (D40 (21) b)."""
        msg = v.text.split(SEP)[0]
        spots = [m.start() for m in re.finditer(VAL, msg)]
        if not spots:
            return NA
        return JA if all(re.search(r"[A-Za-z0-9_.\-]+=[\"'\[]?$", msg[:i]) for i in spots) else NEIN

    @staticmethod
    def prefix(v: View) -> str:
        m = re.match(r"\s*([^\s\x00\x01]+)", v.text)
        return m.group(1).strip("[]():-") if m else ""

    # ----- Gesamt ---------------------------------------------------------

    def analyse(self, call: Call, sites: list[dict]) -> CallFields:
        vs = self.views(call)
        cf = CallFields(call, vs, sorted({v.line for v in vs}))
        for s in sites:
            cf.per_site[s["site_id"]] = self._merge([self.fields_of(v, s) for v in vs])
        cf.free = self._merge([self.fields_of(v, None) for v in vs])
        for v in vs:
            cf.identifiers += self.identifiers(v.text)
            for f in self.forbidden(v) + self.injection(v):
                if (f.nr, f.argument) not in {(x.nr, x.argument) for x in cf.findings}:
                    cf.findings.append(f)
            if any(a.node.type == "identifier" for a in self._exception_args(v)):
                cf.exception_logged = True
        kv = [self.key_value(v) for v in vs]
        cf.key_value = NA if all(k == NA for k in kv) else (JA if all(k in (JA, NA) for k in kv) else NEIN)
        return cf

    def correlation(self) -> list[int]:
        """Zeilen, an denen eine Korrelations-ID eingeführt wird (MDC oder Feld)."""
        lines = set()
        for n in walk(self.jf.root):
            if n.type == "method_invocation":
                obj = n.child_by_field_name("object")
                if obj is not None and text(obj).split(".")[-1] in self.L.corr["aufrufe_mdc"]:
                    lines.add(line(n))
        return sorted(lines)

    def correlation_field(self, v: View) -> bool:
        low = fold(v.text)
        return any(re.search(r"(?<![a-z0-9])" + re.escape(f) + r"\s*=", low) for f in self.L.corr["felder"])

    def security_logger(self, v: View) -> bool:
        return bool(re.search(r"secur|audit", v.logger, re.I))
