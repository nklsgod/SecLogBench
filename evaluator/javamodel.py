"""Java-Quelltext als Baum: Methoden, Anweisungen, Bedingungen, Log-Aufrufe.

Geparst wird mit tree-sitter; der Baum entsteht auch für Dateien, die nicht
kompilieren (Fehlerknoten statt Abbruch).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import tree_sitter_java
from tree_sitter import Language, Parser

_PARSER = Parser(Language(tree_sitter_java.language()))

LEVELS = ["trace", "debug", "info", "warn", "error", "fatal"]
LEVEL_ORDER = {name: i for i, name in enumerate(LEVELS)}
LOGGER_TYPES = {"Logger", "Log"}
LOGGER_DEFAULT_NAMES = {"log", "logger"}
LOGGER_FACTORY_METHODS = {"getLogger", "getLog"}
# Abfragen des Loggers (D21 (2), D31 (3))
GUARD_RE = re.compile(
    r"\bis(Trace|Debug|Info|Warn|Error|Fatal)Enabled\b|\bisEnabledFor\b|\bisLoggable\b|\bisEnabled\b"
)
LOOP_TYPES = {"for_statement", "enhanced_for_statement", "while_statement", "do_statement"}
METHOD_TYPES = {"method_declaration", "constructor_declaration"}
CLASS_TYPES = {
    "class_declaration",
    "enum_declaration",
    "interface_declaration",
    "record_declaration",
}
STMT_EXTRA = {"local_variable_declaration", "catch_clause", "explicit_constructor_invocation"}
SIMPLE_STMTS = {"expression_statement", "local_variable_declaration"}
COMMENT_TYPES = {"line_comment", "block_comment"}


def text(node) -> str:
    return node.text.decode("utf-8", "replace")


def norm(s: str) -> str:
    return " ".join(s.split())


def walk(node):
    stack = [node]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(reversed(n.children))


def same(a, b) -> bool:
    return (
        a is not None
        and b is not None
        and a.start_byte == b.start_byte
        and a.end_byte == b.end_byte
        and a.type == b.type
    )


def inside(a, b) -> bool:
    """a liegt in b (oder ist b)."""
    return b.start_byte <= a.start_byte and a.end_byte <= b.end_byte


def key(node) -> tuple:
    return (node.start_byte, node.end_byte, node.type)


def line(node) -> int:
    return node.start_point[0] + 1


def is_stmt(node) -> bool:
    return node.type.endswith("_statement") or node.type in STMT_EXTRA


def stmt_of(node):
    """Nächste umschließende Anweisung (oder der Knoten selbst)."""
    n = node
    while n is not None and not is_stmt(n):
        n = n.parent
    return n if n is not None else node


def named(node) -> list:
    return [c for c in node.named_children if c.type not in COMMENT_TYPES]


@dataclass
class Cond:
    kind: str  # if, else, catch, loop, switch, ternary, lambda
    text: str
    node: object  # das Konstrukt (z. B. if_statement)
    branch: object  # der Zweig, in dem der Knoten liegt

    @property
    def label(self) -> str:
        if self.kind == "if":
            return f"if {self.text}"
        if self.kind == "else":
            return f"else von if {self.text}"
        return f"{self.kind} {self.text}".strip()


def same_cond(a: Cond, b: Cond) -> bool:
    return same(a.node, b.node) and same(a.branch, b.branch)


def chain(node, stop) -> tuple[list[Cond], bool]:
    """Bedingungen zwischen node und stop (von innen nach außen).

    Abfragen des Loggers werden nicht als Bedingung geführt, sondern als
    zweiter Rückgabewert gemeldet.
    """
    conds: list[Cond] = []
    guard = False
    child = node
    parent = node.parent
    while parent is not None and not same(child, stop):
        t = parent.type
        if t == "if_statement":
            cons = parent.child_by_field_name("consequence")
            alt = parent.child_by_field_name("alternative")
            if same(child, cons) or same(child, alt):
                ct = norm(text(parent.child_by_field_name("condition")))
                if GUARD_RE.search(ct):
                    guard = True
                else:
                    conds.append(Cond("if" if same(child, cons) else "else", ct, parent, child))
        elif t == "catch_clause":
            body = parent.child_by_field_name("body")
            if same(child, body):
                params = [c for c in parent.named_children if c.type == "catch_formal_parameter"]
                conds.append(Cond("catch", norm(text(params[0])) if params else "", parent, child))
        elif t in LOOP_TYPES:
            body = parent.child_by_field_name("body")
            if same(child, body):
                conds.append(Cond("loop", norm(text(parent).split("{")[0])[:80], parent, child))
        elif t in ("switch_block_statement_group", "switch_rule"):
            labels = [c for c in parent.named_children if c.type == "switch_label"]
            if not (labels and same(child, labels[0])):
                conds.append(Cond("switch", norm(text(labels[0])) if labels else "", parent, parent))
        elif t == "ternary_expression":
            cond = parent.child_by_field_name("condition")
            if not same(child, cond):
                conds.append(Cond("ternary", norm(text(cond)), parent, child))
        elif t == "lambda_expression":
            conds.append(Cond("lambda", "", parent, child))
        child = parent
        parent = parent.parent
    return conds, guard


@dataclass
class Method:
    cls: str
    name: str
    params: list[str]
    node: object
    body: object

    @property
    def id(self) -> int:
        return self.node.start_byte

    @property
    def qualified(self) -> str:
        return f"{self.cls}.{self.name}({', '.join(self.params)})"


@dataclass
class Call:
    """Ein Log-Aufruf im Sinne der Zählung (D29 (4)): direkte Log-Anweisung
    oder Aufruf einer dateilokalen Hilfsmethode, die loggt."""

    node: object
    method: Method | None
    kind: str  # direkt | hilfsmethode
    levels: list[str]
    guard: bool
    inner_conds: list[str] = field(default_factory=list)
    templates: list[str] = field(default_factory=list)
    helper: Method | None = None
    only_catch: bool = False  # Hilfsmethode loggt nur in Fangblöcken
    level_unresolved: bool = False  # mehrere Stufen, Zweig am Aufruf nicht auflösbar (D42 (8))

    @property
    def level(self) -> str:
        return min(self.levels, key=LEVEL_ORDER.get)

    @property
    def line(self) -> int:
        return line(self.node)

    @property
    def key(self) -> tuple:
        return key(self.node)


class JavaFile:
    def __init__(self, source: str):
        self.source = source
        self.tree = _PARSER.parse(source.encode("utf-8"))
        self.root = self.tree.root_node
        self.methods: list[Method] = []
        self.by_name: dict[str, list[Method]] = {}
        self._by_id: dict[int, Method] = {}
        self._tokens: dict[tuple, frozenset] = {}
        self._deep_tokens: dict[int, frozenset] = {}
        self.site_methods: set[int] = set()
        self._logging_only: dict[int, bool] = {}
        self.anchor_stmts: list = []  # Aufhänger der Soll-Stellen, vom Bewerter gesetzt
        self._collect_methods()
        self.logger_names = self._collect_loggers()
        self.direct_logs: dict[int | None, list] = {}
        self.local_calls: dict[int | None, list] = {}
        self._collect_calls()
        self.logging = self._logging_methods()

    # ----- Aufbau ---------------------------------------------------------

    def _collect_methods(self) -> None:
        for n in walk(self.root):
            if n.type not in METHOD_TYPES:
                continue
            name_node = n.child_by_field_name("name")
            body = n.child_by_field_name("body")
            if name_node is None or body is None:
                continue
            params = []
            plist = n.child_by_field_name("parameters")
            if plist is not None:
                for p in plist.named_children:
                    if p.type == "formal_parameter":
                        pn = p.child_by_field_name("name")
                        params.append(text(pn) if pn is not None else "?")
                    elif p.type == "spread_parameter":
                        decl = [c for c in p.named_children if c.type == "variable_declarator"]
                        pn = decl[0].child_by_field_name("name") if decl else None
                        params.append(text(pn) if pn is not None else "?")
            cls = ""
            a = n.parent
            while a is not None:
                if a.type in CLASS_TYPES:
                    cn = a.child_by_field_name("name")
                    cls = text(cn) if cn is not None else ""
                    break
                a = a.parent
            m = Method(cls, text(name_node), params, n, body)
            self.methods.append(m)
            self.by_name.setdefault(m.name, []).append(m)
            self._by_id[m.id] = m

    def _collect_loggers(self) -> set[str]:
        names = set()
        for n in walk(self.root):
            if n.type not in ("field_declaration", "local_variable_declaration"):
                continue
            t = n.child_by_field_name("type")
            if t is None:
                continue
            tname = re.sub(r"<.*", "", text(t)).split(".")[-1].strip()
            if tname in LOGGER_TYPES:
                for d in n.named_children:
                    if d.type == "variable_declarator":
                        dn = d.child_by_field_name("name")
                        if dn is not None:
                            names.add(text(dn))
        return names

    def method_of(self, node) -> Method | None:
        a = node.parent
        while a is not None:
            if a.type in METHOD_TYPES and a.start_byte in self._by_id:
                return self._by_id[a.start_byte]
            a = a.parent
        return None

    def log_level(self, inv) -> str | None:
        """Stufe, wenn inv eine Log-Anweisung an einem Logger ist."""
        if inv.type != "method_invocation":
            return None
        name = inv.child_by_field_name("name")
        obj = inv.child_by_field_name("object")
        if name is None or obj is None or text(name) not in LEVEL_ORDER:
            return None
        if obj.type == "identifier":
            oname = text(obj)
        elif obj.type == "field_access":
            f = obj.child_by_field_name("field")
            oname = text(f) if f is not None else ""
        elif obj.type == "method_invocation":
            on = obj.child_by_field_name("name")
            return text(name) if on is not None and text(on) in LOGGER_FACTORY_METHODS else None
        else:
            return None
        if oname in self.logger_names or oname.lower() in LOGGER_DEFAULT_NAMES:
            return text(name)
        return None

    def local_target(self, inv) -> Method | None:
        """Dateilokale Methode, die inv aufruft (ohne Objekt oder über this)."""
        if inv.type != "method_invocation":
            return None
        obj = inv.child_by_field_name("object")
        if obj is not None and obj.type != "this":
            return None
        name = inv.child_by_field_name("name")
        if name is None or text(name) not in self.by_name:
            return None
        cands = self.by_name[text(name)]
        args = inv.child_by_field_name("arguments")
        arg_nodes = named(args) if args is not None else []
        nargs = len(arg_nodes)
        if len(cands) == 1:
            return cands[0]
        # Gleichnamige Methoden (D42 (10)): zuerst feste Argumentzahl, dann
        # variable Argumentliste; jeweils nur Kandidaten, zu deren Parametern
        # die erkennbaren Typen der Argumente passen.
        exact = [m for m in cands if len(m.params) == nargs]
        fitting = [m for m in exact if self._applicable(m, arg_nodes, inv, varargs=False)]
        if fitting:
            return fitting[0]
        spread = [m for m in cands if self._is_varargs(m) and nargs >= len(m.params) - 1]
        fitting = [m for m in spread if self._applicable(m, arg_nodes, inv, varargs=True)]
        if fitting:
            return fitting[0]
        return exact[0] if exact else None

    # ----- Typen der Argumente (nur zur Auswahl gleichnamiger Methoden) ---

    @staticmethod
    def _base_type(t: str) -> str:
        return re.sub(r"<.*", "", t).replace("[]", "").replace("...", "").split(".")[-1].strip()

    def _param_types(self, m: Method) -> list[str]:
        out = []
        plist = m.node.child_by_field_name("parameters")
        for p in plist.named_children if plist is not None else []:
            if p.type == "formal_parameter":
                t = p.child_by_field_name("type")
                out.append(text(t) if t is not None else "")
            elif p.type == "spread_parameter":
                t = [c for c in p.named_children if c.type not in ("variable_declarator", "modifiers")]
                out.append(text(t[0]) if t else "")
        return out

    def _is_varargs(self, m: Method) -> bool:
        plist = m.node.child_by_field_name("parameters")
        kids = plist.named_children if plist is not None else []
        return bool(kids) and kids[-1].type == "spread_parameter"

    def _declared_type(self, name: str, at) -> str:
        """Typ einer Variablen am Ort at: Parameter, lokale Variable oder
        Fangparameter der umschließenden Methode, sonst Feld der Datei."""
        m = self.method_of(at)
        scopes = [m.node] if m is not None else []
        for scope in scopes:
            for n in walk(scope):
                if n.type in ("formal_parameter", "catch_formal_parameter", "local_variable_declaration",
                              "spread_parameter", "enhanced_for_statement"):
                    t = n.child_by_field_name("type")
                    if n.type == "catch_formal_parameter":
                        ct = [c for c in n.named_children if c.type == "catch_type"]
                        t = ct[0] if ct else t
                    names = []
                    nn = n.child_by_field_name("name")
                    if nn is not None:
                        names.append(text(nn))
                    for d in n.named_children:
                        if d.type == "variable_declarator" and d.child_by_field_name("name") is not None:
                            names.append(text(d.child_by_field_name("name")))
                    if name in names and t is not None:
                        return text(t)
        for n in walk(self.root):
            if n.type == "field_declaration":
                for d in n.named_children:
                    if d.type == "variable_declarator" and d.child_by_field_name("name") is not None \
                            and text(d.child_by_field_name("name")) == name:
                        t = n.child_by_field_name("type")
                        return text(t) if t is not None else ""
        return ""

    def arg_type(self, node, at) -> str:
        """Erkennbarer Typ eines Arguments: "String" bei Textliteral oder
        Verkettung mit Text, Typ der Variablen, Typ bei new; sonst ""."""
        t = node.type
        if t == "string_literal":
            return "String"
        if t == "parenthesized_expression" and named(node):
            return self.arg_type(named(node)[0], at)
        if t == "binary_expression":
            op = node.child_by_field_name("operator")
            if op is not None and text(op) == "+":
                sides = [node.child_by_field_name("left"), node.child_by_field_name("right")]
                if any(s is not None and self.arg_type(s, at) == "String" for s in sides):
                    return "String"
            return ""
        if t in ("decimal_integer_literal", "hex_integer_literal"):
            return "int"
        if t in ("true", "false"):
            return "boolean"
        if t == "object_creation_expression":
            tn = node.child_by_field_name("type")
            return self._base_type(text(tn)) if tn is not None else ""
        if t == "identifier":
            return self._base_type(self._declared_type(text(node), node).split("|")[0])
        return ""

    def _compatible(self, ptype: str, atype: str) -> bool:
        """Passt ein Argument mit erkennbarem Typ nicht zum Parameter? Unvereinbar
        sind nur Text gegen Ausnahme, Zahl oder Wahrheitswert und umgekehrt."""
        p = self._base_type(ptype)
        if not atype or not p or p == atype or p == "Object":
            return True
        texty = {"String", "CharSequence"}
        other = lambda t: t in ("int", "long", "short", "byte", "boolean", "char", "double", "float") or \
            t.endswith("Exception") or t.endswith("Error") or t == "Throwable"  # noqa: E731
        if p in texty and other(atype):
            return False
        if atype in texty and other(p):
            return False
        return True

    def _applicable(self, m: Method, arg_nodes: list, at, varargs: bool) -> bool:
        types = self._param_types(m)
        if varargs and self._is_varargs(m):
            fixed, rest = types[:-1], types[-1]
            if len(arg_nodes) < len(fixed):
                return False
            pairs = list(zip(fixed, arg_nodes)) + [(rest, a) for a in arg_nodes[len(fixed):]]
        else:
            if len(types) != len(arg_nodes):
                return False
            pairs = list(zip(types, arg_nodes))
        return all(self._compatible(p, self.arg_type(a, at)) for p, a in pairs)

    def _collect_calls(self) -> None:
        for n in walk(self.root):
            if n.type != "method_invocation":
                continue
            m = self.method_of(n)
            mid = m.id if m else None
            if self.log_level(n):
                self.direct_logs.setdefault(mid, []).append(n)
            else:
                tgt = self.local_target(n)
                if tgt is not None:
                    self.local_calls.setdefault(mid, []).append((n, tgt))

    def _logging_methods(self) -> set[int]:
        logging = {mid for mid, logs in self.direct_logs.items() if mid is not None and logs}
        changed = True
        while changed:
            changed = False
            for mid, calls in self.local_calls.items():
                if mid is None or mid in logging:
                    continue
                if any(t.id in logging for _, t in calls):
                    logging.add(mid)
                    changed = True
        return logging

    # ----- Hilfsmethoden --------------------------------------------------

    def is_helper(self, m: Method) -> bool:
        """Hilfsmethode: loggt, wird in der Datei aufgerufen, trägt keine
        Soll-Stelle und dient allein dem Loggen (D42 (6), (11))."""
        if m.id not in self.logging or m.id in self.site_methods:
            return False
        sites = [inv for mid, calls in self.local_calls.items() if mid != m.id for inv, t in calls if t.id == m.id]
        if not sites:
            return False
        if any(not self._result_unused(inv) for inv in sites):
            return False  # liefert einen weiterverwendeten Wert (D42 (11))
        return self.logging_only(m)

    @staticmethod
    def _result_unused(inv) -> bool:
        p = inv.parent
        return p is not None and p.type == "expression_statement"

    def logging_only(self, m: Method, seen: frozenset = frozenset()) -> bool:
        """Der Rumpf von m dient allein dem Loggen (D42 (6)): Er darf Werte
        holen, aufbereiten und eine Log-Bedingung prüfen, aber nichts
        speichern und nicht abbrechen. Die erlaubten Formen stehen im README."""
        if m.id in self._logging_only:
            return self._logging_only[m.id]
        if m.id in seen:
            return False
        local = self._local_names(m)
        ok = all(self._serves_logging(m, st, local, seen | {m.id}) for st in named(m.body))
        if not seen:
            self._logging_only[m.id] = ok
        return ok

    def _local_names(self, m: Method) -> set[str]:
        """Parameter und lokale Variablen von m."""
        names = set(m.params) | self.local_vars(m)
        for n in walk(m.body):
            if n.type in ("enhanced_for_statement", "catch_formal_parameter", "resource"):
                nn = n.child_by_field_name("name")
                if nn is not None:
                    names.add(text(nn))
        return names

    @staticmethod
    def _root(node):
        """Wurzel einer Aufrufkette a.b().c(): das erste Objekt."""
        r = node
        while r is not None and r.type in ("method_invocation", "field_access"):
            r = r.child_by_field_name("object")
        return r

    def _logs_in(self, m: Method, node, seen) -> bool:
        """Enthält node eine Log-Anweisung oder den Aufruf einer Methode, die
        allein dem Loggen dient?"""
        for n in walk(node):
            if n.type != "method_invocation":
                continue
            if self.log_level(n):
                return True
            tgt = self.local_target(n)
            if tgt is not None and tgt.id != m.id and tgt.id in self.logging and self.logging_only(tgt, seen):
                return True
        return False

    PROBE_CONVERSIONS = {"parseInt", "parseLong", "valueOf", "fromString"}

    def is_probe(self, m: Method, inv) -> bool:
        """Probeaufruf (Nachtrag zu D42 (b)), nur nach der Liste im README:
        statische Umwandlung an einem Klassennamen, oder dieselbe Prüfung wie der
        Aufhänger, der an einem Aufruf von m als nächste Anweisung steht."""
        name = inv.child_by_field_name("name")
        obj = inv.child_by_field_name("object")
        if name is None:
            return False
        nargs = len(named(inv.child_by_field_name("arguments"))) if inv.child_by_field_name("arguments") else 0
        if text(name) in self.PROBE_CONVERSIONS and obj is not None \
                and obj.type in ("identifier", "field_access", "scoped_identifier") and text(obj).split(".")[-1][:1].isupper():
            return True
        for mid, calls in self.local_calls.items():
            for call, tgt in calls:
                if tgt.id != m.id or call.parent is None or call.parent.type != "expression_statement":
                    continue
                nxt = call.parent.next_named_sibling
                while nxt is not None and nxt.type in COMMENT_TYPES:
                    nxt = nxt.next_named_sibling
                if nxt is None or not any(same(nxt, a) for a in self.anchor_stmts):
                    continue
                for n in walk(nxt):
                    if n.type == "method_invocation" and n.child_by_field_name("name") is not None \
                            and text(n.child_by_field_name("name")) == text(name) \
                            and (len(named(n.child_by_field_name("arguments"))) if n.child_by_field_name("arguments") else 0) == nargs:
                        return True
        return False

    def _checked_by_catch(self, m: Method, stmt, seen) -> bool:
        """Anweisung im try-Rumpf, dessen Fangblock loggt: Prüfung über die
        Ausnahme (z. B. Integer.parseInt im try, Log im catch)."""
        x = stmt
        while x is not None and not same(x, m.body):
            p = x.parent
            if p is not None and p.type in ("try_statement", "try_with_resources_statement") \
                    and same(p.child_by_field_name("body"), x):
                for c in p.named_children:
                    if c.type == "catch_clause" and self._logs_in(m, c, seen):
                        return True
            x = p
        return False

    def _serves_logging(self, m: Method, st, local: set, seen) -> bool:
        t = st.type
        if t in COMMENT_TYPES or t in (";", "empty_statement", "break_statement", "continue_statement"):
            return True
        if t == "local_variable_declaration":
            return True  # Wert holen
        if t == "return_statement":
            return True  # ob der Wert weiterverwendet wird, entscheidet der Aufruf
        if t == "throw_statement":
            return False  # abbrechen
        if t == "expression_statement":
            inner = named(st)
            if len(inner) != 1:
                return False
            e = inner[0]
            if e.type in ("assignment_expression", "update_expression"):
                target = e.child_by_field_name("left") if e.type == "assignment_expression" else \
                    (named(e)[0] if named(e) else None)
                return target is not None and target.type == "identifier" and text(target) in local
            if e.type != "method_invocation":
                return False
            if self.log_level(e):
                return True
            tgt = self.local_target(e)
            if tgt is not None:
                if tgt.id == m.id:
                    return False
                return self.logging_only(tgt, seen)
            root = self._root(e.child_by_field_name("object"))
            if root is not None and root.type == "identifier" and text(root) in local:
                return True  # aufbereiten an einem eigenen Objekt (sb.append, builder.add, params.put)
            return self._checked_by_catch(m, st, seen) and self.is_probe(m, e)
        if t == "block":
            return all(self._serves_logging(m, k, local, seen) for k in named(st))
        if t == "if_statement":
            cons = st.child_by_field_name("consequence")
            alt = st.child_by_field_name("alternative")
            return self._serves_logging(m, cons, local, seen) and (
                alt is None or self._serves_logging(m, alt, local, seen))
        if t in LOOP_TYPES:
            body = st.child_by_field_name("body")
            return body is not None and self._serves_logging(m, body, local, seen)
        if t in ("switch_expression", "switch_statement"):
            body = st.child_by_field_name("body") or next((k for k in named(st) if k.type == "switch_block"), None)
            if body is None:
                return False
            for g in named(body):
                for k in named(g):
                    if k.type == "switch_label":
                        continue
                    if not self._serves_logging(m, k, local, seen):
                        return False
            return True
        if t in ("try_statement", "try_with_resources_statement"):
            for c in st.named_children:
                if c.type == "block" and not self._serves_logging(m, c, local, seen):
                    return False
                if c.type in ("catch_clause", "finally_clause"):
                    body = c.child_by_field_name("body") if c.type == "catch_clause" else \
                        next((k for k in c.named_children if k.type == "block"), None)
                    if body is not None and not self._serves_logging(m, body, local, seen):
                        return False
            return True
        return False

    def chain_target(self, m: Method, tgt: Method) -> bool:
        """Glied der Kette von Log-Methoden (D42 (1)): eine andere Methode der
        Datei, die loggt und allein dem Loggen dient."""
        return tgt.id != m.id and tgt.id in self.logging and self.logging_only(tgt)

    def _writes(self, m: Method, n) -> bool:
        """n schreibt das Log: Log-Anweisung oder Aufruf einer anderen Methode der
        Datei, die loggt."""
        if n.type != "method_invocation":
            return False
        if self.log_level(n):
            return True
        tgt = self.local_target(n)
        return tgt is not None and tgt.id != m.id and tgt.id in self.logging

    def probe_calls(self, m: Method, body) -> list:
        """Probeaufrufe im Rumpf eines try (Nachtrag zu D42 (b)): Aufrufe als
        eigene Anweisung, die nach der Liste Probeaufruf sind (is_probe). Ein
        Aufruf in einer Deklaration oder Zuweisung ist Wert holen und zählt nicht."""
        out = []
        for st in walk(body):
            if st.type != "expression_statement" or not named(st) or named(st)[0].type != "method_invocation":
                continue
            inv = named(st)[0]
            if self._writes(m, inv) or self.local_target(inv) is not None or not self.is_probe(m, inv):
                continue
            out.append(inv)
        return out

    def _catch_try(self, m: Method, node):
        """Die try-Anweisungen, in deren Fangblock node steht, von innen nach außen."""
        x = node
        while x is not None and not same(x, m.body):
            p = x.parent
            if x.type == "catch_clause" and p is not None and p.type in ("try_statement", "try_with_resources_statement"):
                body = p.child_by_field_name("body")
                if body is not None:
                    yield body
            x = p

    def emergency(self, m: Method, node) -> bool:
        """Notfall-Log (D42 (2), Nachtrag (b)): node steht im Fangblock eines try,
        dessen Rumpf das Schreiben selbst umschließt: Er schreibt ein Log und hat
        sonst nur erlaubte Vorarbeit, keinen Probeaufruf. Mit Probeaufruf ist der
        Log im Fangblock das Log."""
        return any(any(self._writes(m, n) for n in walk(body)) and not self.probe_calls(m, body)
                   for body in self._catch_try(m, node))

    def probe_catch(self, m: Method, seen: frozenset = frozenset()) -> bool:
        """Ein Log der Kette steht im Fangblock eines try, dessen Rumpf schreibt
        und einen Probeaufruf hat (Nachtrag zu D42 (b)): Treffer mit Marke."""
        logs = list(self.direct_logs.get(m.id, [])) + [
            inv for inv, tgt in self.local_calls.get(m.id, []) if tgt.id not in seen and self.chain_target(m, tgt)]
        for inv in logs:
            if self.emergency(m, inv):
                continue
            if any(any(self._writes(m, n) for n in walk(body)) and self.probe_calls(m, body)
                   for body in self._catch_try(m, inv)):
                return True
        return any(self.probe_catch(tgt, seen | {m.id}) for inv, tgt in self.local_calls.get(m.id, [])
                   if tgt.id not in seen and self.chain_target(m, tgt) and not self.emergency(m, inv))

    def log_items(self, m: Method, seen: frozenset = frozenset()) -> list[tuple]:
        """Log-Anweisungen im Rumpf von m, auch über die Kette weiterer
        Log-Methoden (D42 (1)), ohne Notfall-Logs (D42 (2)):
        (Stufe, Bedingungen, hinter Logger-Abfrage, Vorlage, im Fangblock)."""
        items = []
        for inv in self.direct_logs.get(m.id, []):
            if self.emergency(m, inv):
                continue
            conds, guard = chain(inv, m.body)
            in_catch = any(c.kind == "catch" for c in conds)
            items.append((self.log_level(inv), [c.label for c in conds], guard, self.template(inv), in_catch))
        for inv, tgt in self.local_calls.get(m.id, []):
            if tgt.id not in seen and self.chain_target(m, tgt) and not self.emergency(m, inv):
                conds, guard = chain(inv, m.body)
                in_catch = any(c.kind == "catch" for c in conds)
                for lvl, c2, g2, tpl, ic in self.log_items(tgt, seen | {m.id}):
                    items.append((lvl, c2 + [c.label for c in conds], guard or g2, tpl, ic or in_catch))
        return sorted(items, key=lambda it: it[3])

    # ----- Stufe bei wählbarer Stufe (D42 (8)) -----------------------------

    @staticmethod
    def _lit_text(node) -> str | None:
        if node is None or node.type != "string_literal":
            return None
        t = text(node)
        return t[1:-1] if len(t) >= 2 else ""

    def _env(self, helper: Method, inv, outer: dict) -> dict:
        """Feste Texte am Aufruf je Parameter (auch über einen Parameter der
        aufrufenden Hilfsmethode); None, wenn kein fester Text."""
        args = inv.child_by_field_name("arguments")
        vals = named(args) if args is not None else []
        env = {}
        for p, a in zip(helper.params, vals):
            if a.type == "string_literal":
                env[p] = self._lit_text(a)
            elif a.type == "identifier" and text(a) in outer:
                env[p] = outer[text(a)]
            else:
                env[p] = None
        return env

    def _truth(self, e, env: dict):
        """True, False oder None (nicht auflösbar) für eine Bedingung, die einen
        Parameter mit festen Texten vergleicht."""
        if e is None:
            return None
        t = e.type
        if t in ("parenthesized_expression", "condition") and named(e):
            return self._truth(named(e)[0], env)
        if t == "unary_expression":
            op = e.child_by_field_name("operator")
            v = self._truth(e.child_by_field_name("operand"), env)
            return (not v if v is not None else None) if op is not None and text(op) == "!" else None
        if t == "binary_expression":
            op = text(e.child_by_field_name("operator"))
            a = self._truth(e.child_by_field_name("left"), env)
            b = self._truth(e.child_by_field_name("right"), env)
            if op == "&&":
                return False if a is False or b is False else (True if a and b else None)
            if op == "||":
                return True if a is True or b is True else (False if a is False and b is False else None)
            return None
        if t == "method_invocation":
            name = text(e.child_by_field_name("name"))
            if name not in ("equals", "equalsIgnoreCase"):
                return None
            obj = e.child_by_field_name("object")
            args = named(e.child_by_field_name("arguments"))
            if obj is None or len(args) != 1:
                return None
            pair = (obj, args[0])
            lit = next((self._lit_text(x) for x in pair if x.type == "string_literal"), None)
            var = next((text(x) for x in pair if x.type == "identifier"), None)
            if lit is None or var is None or var not in env or env[var] is None:
                return None
            if name == "equalsIgnoreCase":
                return env[var].lower() == lit.lower()
            return env[var] == lit
        return None

    def _switch_taken(self, cond: Cond, env: dict):
        group = cond.node
        sw = group.parent
        while sw is not None and sw.type not in ("switch_expression", "switch_statement"):
            sw = sw.parent
        if sw is None:
            return None
        value = sw.child_by_field_name("condition") or (named(sw)[0] if named(sw) else None)
        inner = named(value)[0] if value is not None and value.type == "parenthesized_expression" and named(value) else value
        if inner is None or inner.type != "identifier" or env.get(text(inner)) is None:
            return None
        v = env[text(inner)]
        labels = [c for c in group.named_children if c.type == "switch_label"]
        lits = [self._lit_text(x) for lb in labels for x in named(lb) if x.type == "string_literal"]
        if lits:
            return v in lits
        if any("default" in text(lb) for lb in labels):
            body = group.parent
            others = [self._lit_text(x) for g in named(body) if g.type in ("switch_block_statement_group", "switch_rule")
                      for lb in g.named_children if lb.type == "switch_label" for x in named(lb) if x.type == "string_literal"]
            return v not in others
        return None

    def _path_possible(self, node, m: Method, env: dict) -> bool:
        """Kann die Anweisung bei diesen festen Texten laufen?"""
        conds, _ = chain(node, m.body)
        for c in conds:
            if c.kind in ("if", "else"):
                v = self._truth(c.node.child_by_field_name("condition"), env)
                if v is not None and v != (c.kind == "if"):
                    return False
            elif c.kind == "switch":
                v = self._switch_taken(c, env)
                if v is False:
                    return False
        return True

    def _possible_levels(self, m: Method, env: dict, seen: frozenset) -> list[str]:
        out = []
        for inv in self.direct_logs.get(m.id, []):
            if not self.emergency(m, inv) and self._path_possible(inv, m, env):
                out.append(self.log_level(inv))
        for inv, tgt in self.local_calls.get(m.id, []):
            if tgt.id in seen or not self.chain_target(m, tgt) or self.emergency(m, inv):
                continue
            if self._path_possible(inv, m, env):
                out += self._possible_levels(tgt, self._env(tgt, inv, env), seen | {m.id})
        return out

    def _resolved(self, c: Cond, env: dict) -> bool:
        if c.kind in ("if", "else"):
            return self._truth(c.node.child_by_field_name("condition"), env) is not None
        if c.kind == "switch":
            return self._switch_taken(c, env) is not None
        return False

    def _open_items(self, m: Method, env: dict, seen: frozenset) -> list[tuple]:
        """(Vorlage, Bedingungen) der Log-Anweisungen der Kette, die bei den festen
        Texten am Aufruf laufen können, ohne die Vergleiche, die am Aufruf
        aufgelöst sind (Nachtrag zu D42 (a))."""
        out = []
        for inv in self.direct_logs.get(m.id, []):
            if self.emergency(m, inv) or not self._path_possible(inv, m, env):
                continue
            conds, _ = chain(inv, m.body)
            out.append((self.template(inv), [c.label for c in conds if not self._resolved(c, env)]))
        for inv, tgt in self.local_calls.get(m.id, []):
            if tgt.id in seen or not self.chain_target(m, tgt) or self.emergency(m, inv):
                continue
            if not self._path_possible(inv, m, env):
                continue
            conds, _ = chain(inv, m.body)
            own = [c.label for c in conds if not self._resolved(c, env)]
            for tpl, c2 in self._open_items(tgt, self._env(tgt, inv, env), seen | {m.id}):
                out.append((tpl, c2 + own))
        return sorted(out, key=lambda it: it[0])

    def call_levels(self, helper: Method, inv) -> tuple[list[str], bool]:
        """Stufen eines Aufrufs einer Hilfsmethode: die Zweige, die bei den
        festen Texten am Aufruf laufen können; bleiben mehrere Stufen, ist die
        Stufe nicht auflösbar (D42 (8))."""
        all_levels = sorted({it[0] for it in self.log_items(helper)}, key=LEVEL_ORDER.get)
        possible = sorted(set(self._possible_levels(helper, self._env(helper, inv, {}), frozenset())),
                          key=LEVEL_ORDER.get)
        levels = possible or all_levels
        return levels, len(levels) > 1

    def calls_in(self, m: Method | None) -> list[Call]:
        """Log-Aufrufe im Rumpf von m: direkte Anweisungen und Aufrufe von Hilfsmethoden."""
        mid = m.id if m else None
        out = []
        for inv in self.direct_logs.get(mid, []):
            _, guard = chain(inv, m.body) if m else ([], False)
            out.append(Call(inv, m, "direkt", [self.log_level(inv)], guard, [], [self.template(inv)]))
        for inv, tgt in self.local_calls.get(mid, []):
            if not self.is_helper(tgt) or (m is not None and tgt.id == m.id):
                continue
            items = self.log_items(tgt)
            if not items:
                continue
            _, guard = chain(inv, m.body) if m else ([], False)
            # Bedingungen der Hilfsmethode: ohne die am Aufruf aufgelösten Vergleiche
            # (Nachtrag zu D42 (a))
            open_items = self._open_items(tgt, self._env(tgt, inv, {}), frozenset()) or [it[3:4] + it[1:2] for it in items]
            inner = []
            if all(it[1] for it in open_items):
                for it in open_items:
                    for c in it[1]:
                        if c not in inner:
                            inner.append(c)
            levels, unresolved = self.call_levels(tgt, inv)
            out.append(
                Call(
                    inv,
                    m,
                    "hilfsmethode",
                    levels,
                    guard or any(it[2] for it in items),
                    inner,
                    [it[3] for it in items],
                    tgt,
                    all(it[4] for it in items),
                    unresolved,
                )
            )
        return sorted(out, key=lambda c: c.node.start_byte)

    def all_calls(self) -> list[Call]:
        """Alle gezählten Log-Aufrufe der Datei (Rümpfe von Hilfsmethoden ausgenommen)."""
        out = list(self.calls_in(None))
        for m in self.methods:
            if not self.is_helper(m):
                out.extend(self.calls_in(m))
        return sorted(out, key=lambda c: c.node.start_byte)

    # ----- Texte und Token ------------------------------------------------

    def template(self, inv) -> str:
        args = inv.child_by_field_name("arguments")
        first = named(args)[0] if args is not None and named(args) else None
        if first is None:
            return ""
        t = norm(text(first))
        if first.type == "string_literal" and len(t) >= 2:
            return t[1:-1]
        return t

    def tokens(self, node) -> frozenset:
        k = key(node)
        if k not in self._tokens:
            toks = set()
            for n in walk(node):
                if n.type in ("identifier", "type_identifier", "string_fragment"):
                    toks.add(text(n))
            self._tokens[k] = frozenset(toks)
        return self._tokens[k]

    def deep_tokens(self, m: Method, seen: frozenset = frozenset()) -> frozenset:
        """Token des Rumpfs von m einschließlich aufgerufener lokaler Methoden."""
        if not seen and m.id in self._deep_tokens:
            return self._deep_tokens[m.id]
        toks = set(self.tokens(m.body))
        for _, tgt in self.local_calls.get(m.id, []):
            if tgt.id not in seen and tgt.id != m.id:
                toks |= self.deep_tokens(tgt, seen | {m.id})
        if not seen:
            self._deep_tokens[m.id] = frozenset(toks)
        return frozenset(toks)

    def local_vars(self, m: Method) -> set[str]:
        names = set()
        for n in walk(m.body):
            if n.type == "local_variable_declaration":
                for d in n.named_children:
                    if d.type == "variable_declarator":
                        dn = d.child_by_field_name("name")
                        if dn is not None:
                            names.add(text(dn))
        return names

    # ----- Anweisungen ----------------------------------------------------

    def stmt_at_line(self, m: Method, lineno: int):
        """Anweisung an einer Zeile: die äußerste, die dort beginnt, sonst die
        innerste, die die Zeile enthält."""
        row = lineno - 1
        containing = [
            n
            for n in walk(m.node)
            if is_stmt(n) and n.start_point[0] <= row <= n.end_point[0] and inside(n, m.body)
        ]
        starting = [n for n in containing if n.start_point[0] == row]
        if starting:
            return starting[0]
        return containing[-1] if containing else None

    def pure_log(self, m: Method, stmt) -> bool:
        """Anweisung, die nur loggt: Log-Aufruf, Aufruf einer Hilfsmethode (auch
        mit Vorarbeit, D42 (6)), oder if/try/Block, die nur solche enthalten."""
        t = stmt.type
        if t == "expression_statement":
            inner = named(stmt)
            if len(inner) != 1 or inner[0].type != "method_invocation":
                return False
            if self.log_level(inner[0]):
                return True
            tgt = self.local_target(inner[0])
            return tgt is not None and self.is_helper(tgt)
        if t == "block":
            kids = named(stmt)
            return bool(kids) and all(self.pure_log(m, k) for k in kids)
        if t == "if_statement":
            cons = stmt.child_by_field_name("consequence")
            alt = stmt.child_by_field_name("alternative")
            return self.pure_log(m, cons) and (alt is None or self.pure_log(m, alt))
        if t == "try_statement":
            body = stmt.child_by_field_name("body")
            if body is None or not self.pure_log(m, body):
                return False
            for c in stmt.named_children:
                if c.type == "catch_clause":
                    cb = c.child_by_field_name("body")
                    if cb is not None and named(cb) and not self.pure_log(m, cb):
                        return False
                elif c.type == "finally_clause":
                    return False
            return True
        return False
