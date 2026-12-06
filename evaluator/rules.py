"""Soll-Stellen wiederfinden und Log-Aufrufe nach den Zählregeln zuordnen
(D19, D21, D29 bis D31). Fassung 0: nur Abdeckung."""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field

from javamodel import (
    LEVEL_ORDER,
    SIMPLE_STMTS,
    Call,
    JavaFile,
    Method,
    chain,
    inside,
    key,
    line,
    named,
    norm,
    same,
    same_cond,
    stmt_of,
    text,
    walk,
)

ABORT_TYPES = {"throw_statement", "return_statement"}
TRY_TYPES = {"try_statement", "try_with_resources_statement"}
ACTION_ANCHORS = {"call_site", "state_change"}
EXIT_ANCHOR = "method_exit"


class AnnotationError(Exception):
    """Die Annotation passt nicht zum Original des Messbaums."""


def catalog_level(name: str) -> str:
    n = name.strip().lower()
    return {"critical": "error", "warning": "warn"}.get(n, n)


def parse_method_spec(spec: str) -> tuple[str | None, str, list[str] | None]:
    m = re.match(r"^(?:(?P<cls>[\w$.]+)\.)?(?P<name>[\w$]+)\s*(?:\((?P<params>[^)]*)\))?$", spec.strip())
    if not m:
        raise AnnotationError(f"Methodenangabe nicht lesbar: {spec!r}")
    params = None
    if m.group("params") is not None:
        params = [p.strip() for p in m.group("params").split(",") if p.strip()]
    cls = m.group("cls").split(".")[-1] if m.group("cls") else None
    return cls, m.group("name"), params


def find_method(jf: JavaFile, spec: str) -> tuple[Method | None, str]:
    cls, name, params = parse_method_spec(spec)
    cands = jf.by_name.get(name, [])
    if cls and any(m.cls == cls for m in cands):
        cands = [m for m in cands if m.cls == cls]
    if params is not None:
        # genaue Parameterliste, sonst eindeutiger Anfang der Parameterliste
        exact = [m for m in cands if m.params == params]
        cands = exact or [m for m in cands if params and m.params[: len(params)] == params]
    if len(cands) == 1:
        return cands[0], ""
    return None, "Methode nicht gefunden" if not cands else "Methode nicht eindeutig"


def last_seg(symbol: str) -> str:
    return symbol.split(".")[-1]


@dataclass
class Loc:
    status: str  # ok | nicht_zugeordnet
    method: Method | None = None  # Methode, in der die Anweisung steht
    stmt: object = None
    outer_method: Method | None = None  # bei gewandertem Aufhänger: Methode der Soll-Stelle
    outer_inv: object = None  # Aufruf der Hilfsmethode
    reason: str = ""


@dataclass
class Hit:
    call: Call
    maengel: set = field(default_factory=set)
    marken: set = field(default_factory=set)
    bedingung: list = field(default_factory=list)
    rel: str = ""  # after | before (nur Aktionsanker)
    evidence: frozenset = frozenset()  # Token der eigenen Umgebung
    zweige: tuple = ()  # Token je Zweig, der einen Merker aus der Bedingung setzt


@dataclass
class SiteResult:
    site: dict
    kind: str = ""
    zeichen: str = "-"
    maengel: list = field(default_factory=list)
    wirksam: str = ""
    marken: list = field(default_factory=list)
    bedingung: str = ""
    hits: list = field(default_factory=list)
    ambiguous: list = field(default_factory=list)
    zeile_stelle: int | None = None
    hinweis: list = field(default_factory=list)
    gleichwertig_andere_datei: str = ""
    gleichwertig_log: bool = False


@dataclass
class CallResult:
    call: Call
    klasse: str = "ohne_soll_stelle"
    sites: list = field(default_factory=list)
    hinweis: list = field(default_factory=list)


@dataclass
class Result:
    sites: list
    calls: list
    hints: list
    jf: JavaFile | None = None  # die bewertete Datei, für die Feldprüfung


class Evaluation:
    def __init__(self, orig_src: str, out_src: str, sites: list[dict], levels: dict, threshold: str):
        self.O = JavaFile(orig_src)
        self.N = JavaFile(out_src)
        self.sites = sites
        self.levels = {k: catalog_level(v) for k, v in levels.items()}
        self.threshold = catalog_level(threshold)
        self.hints: list[str] = []
        self.linemap = self._linemap(orig_src, out_src)

    # ----- Zeilenabgleich -------------------------------------------------

    @staticmethod
    def _linemap(a: str, b: str) -> dict[int, int]:
        la = [norm(x) for x in a.splitlines()]
        lb = [norm(x) for x in b.splitlines()]
        sm = difflib.SequenceMatcher(None, la, lb, autojunk=False)
        mp = {}
        for blk in sm.get_matching_blocks():
            for i in range(blk.size):
                mp[blk.a + i + 1] = blk.b + i + 1
        return mp

    # ----- Soll-Stelle wiederfinden ---------------------------------------

    def _to_catch(self, jf: JavaFile, stmt, symbols):
        if stmt is None or stmt.type == "catch_clause":
            return stmt
        if stmt.type in TRY_TYPES:
            clauses = [c for c in stmt.named_children if c.type == "catch_clause"]
            want = {last_seg(s) for s in symbols}
            for c in clauses:
                params = [p for p in c.named_children if p.type == "catch_formal_parameter"]
                if params and want & jf.tokens(params[0]):
                    return c
            return clauses[0] if clauses else None
        a = stmt
        while a is not None and a.type != "catch_clause":
            a = a.parent
        return a

    def _original_stmt(self, site: dict):
        mo, reason = find_method(self.O, site["method"])
        if mo is None:
            raise AnnotationError(f"{site['site_id']}: {reason} im Original ({site['method']})")
        so = self.O.stmt_at_line(mo, site["line"])
        if site["anchor"] == "exception_handler":
            so = self._to_catch(self.O, so, site.get("symbols") or [])
        if so is None:
            raise AnnotationError(f"{site['site_id']}: keine Anweisung in Zeile {site['line']} des Originals")
        syms = {last_seg(s) for s in site.get("symbols") or []}
        if syms and not (syms & self.O.tokens(so)):
            raise AnnotationError(
                f"{site['site_id']}: Zeile {site['line']} des Originals enthält keines der symbols {sorted(syms)}"
            )
        return mo, so

    def _candidates(self, jf: JavaFile, m: Method, typ: str, req: set, head: str) -> list:
        res = []
        for n in walk(m.body):
            if n.type != typ:
                continue
            if req:
                if req <= jf.tokens(n):
                    res.append(n)
            elif norm(text(n).split("\n")[0]) == head:
                res.append(n)
        return res

    @staticmethod
    def _minimal(nodes: list) -> list:
        return [n for n in nodes if not any(o is not n and inside(o, n) and not same(o, n) for o in nodes)]

    def _helper_stmts(self, m: Method, req: set) -> list[tuple]:
        """Anweisungen in m, die eine lokale Methode aufrufen, in deren Rumpf die
        gesuchten Aufhänger stehen."""
        res = []
        if not req:
            return res
        for inv, tgt in self.N.local_calls.get(m.id, []):
            if tgt.id == m.id or tgt.id in self.N.site_methods:
                continue
            st = stmt_of(inv)
            if req <= self.N.tokens(st):
                continue
            if req <= self.N.deep_tokens(tgt):
                res.append((st, inv, tgt))
        return res

    def locate(self, site: dict) -> Loc:
        mo, so = self._original_stmt(site)
        mn, reason = find_method(self.N, site["method"])
        if mn is None:
            return Loc("nicht_zugeordnet", reason=reason + " in der Ausgabe")
        symbols = site.get("symbols") or []
        if site["anchor"] == EXIT_ANCHOR:
            # Funktionsende: die Speicheranweisungen werden über die symbols gesucht (D37 (1))
            stores = self._stores(mn, symbols)
            if not stores:
                return Loc("nicht_zugeordnet", reason="keine Anweisung mit den symbols in der Methode der Ausgabe")
            return Loc("ok", mn, stores[-1])
        j = self.linemap.get(site["line"])
        if j is not None and mn.node.start_point[0] < j <= mn.node.end_point[0] + 1:
            sn = self.N.stmt_at_line(mn, j)
            if site["anchor"] == "exception_handler":
                sn = self._to_catch(self.N, sn, symbols)
            if sn is not None and sn.type == so.type:
                return Loc("ok", mn, sn)
        # Zeile geändert: gleichartige Anweisung mit denselben Aufhängern, gleiche Reihenfolge
        req = {last_seg(s) for s in symbols} & self.O.tokens(so)
        head = norm(text(so).split("\n")[0])
        co = self._candidates(self.O, mo, so.type, req, head)
        use_min = any(same(so, n) for n in self._minimal(co))
        if use_min:
            co = self._minimal(co)
        k = next((i for i, n in enumerate(co) if same(n, so)), None)
        if k is None:
            return Loc("nicht_zugeordnet", reason="Anweisung im Original nicht eindeutig bestimmbar")
        cn = self._candidates(self.N, mn, so.type, req, head)
        if use_min:
            cn = self._minimal(cn)
        helpers = self._helper_stmts(mn, req)
        combined = sorted([(n, None, None) for n in cn] + helpers, key=lambda t: t[0].start_byte)
        if len(combined) != len(co):
            return Loc(
                "nicht_zugeordnet",
                reason=f"{len(co)} passende Anweisungen im Original, {len(combined)} in der Ausgabe",
            )
        st, inv, tgt = combined[k]
        if tgt is None:
            return Loc("ok", mn, st)
        inner = self._candidates(self.N, tgt, so.type, req, head)
        inner = self._minimal(inner)
        if len(inner) != 1:
            return Loc("nicht_zugeordnet", reason=f"Aufhänger in Hilfsmethode {tgt.name} nicht eindeutig")
        return Loc("ok", tgt, inner[0], mn, inv)

    # ----- Art der Stelle und Bereich -------------------------------------

    def _kind_region(self, site: dict, loc: Loc) -> tuple[str, object]:
        """A: Abbruchzweig in der Datei, B: Prüfung in anderer Datei,
        C: Aktion, D: Fangblock, E: Funktionsende, N: Zweig ohne Abbruch."""
        st = loc.stmt
        anchor = site["anchor"]
        if "_equiv_of" in site and (st.type == "if_statement" or st.type in ABORT_TYPES):
            anchor = "branch_outcome"
        elif "_equiv_of" in site and st.type == "catch_clause":
            anchor = "exception_handler"
        if anchor == "exception_handler":
            return "D", st.child_by_field_name("body")
        if anchor in ACTION_ANCHORS:
            return "C", None
        if anchor == EXIT_ANCHOR:
            return "E", None
        if anchor != "branch_outcome":
            return "?", None
        if st.type == "if_statement":
            cons = st.child_by_field_name("consequence")
            alt = st.child_by_field_name("alternative")
            want = {last_seg(s) for s in site.get("symbols") or []}

            def aborts(branch, with_symbol):
                if branch is None:
                    return False
                kids = named(branch) if branch.type == "block" else [branch]
                for kdn in kids:
                    if kdn.type in ABORT_TYPES and (not with_symbol or want & self.N.tokens(kdn)):
                        return True
                return False

            for with_symbol in (True, False):
                for branch in (cons, alt):
                    if aborts(branch, with_symbol):
                        return "A", branch
            return "A", cons
        if st.type in ABORT_TYPES:
            p = st.parent
            if p is not None and p.type == "block" and p.parent is not None and p.parent.type in (
                "if_statement",
                "catch_clause",
            ):
                return "A", p
            if p is not None and p.type == "if_statement":
                return "A", st
            return "?", None
        # Zweig ohne Abbruch (D39 (1)): Die Ablehnung ist ein Aufruf oder eine Zuweisung im
        # Zweig einer Prüfung dieser Datei; ohne gleichwertige Stelle liegt die Prüfung nicht
        # in einer anderen Datei.
        p = st.parent
        if (
            not site.get("equivalent_location")
            and "_equiv_of" not in site
            and p is not None
            and p.type == "block"
            and p.parent is not None
            and p.parent.type == "if_statement"
        ):
            return "N", p
        return "B", None

    # ----- Regeln je Art ---------------------------------------------------

    def _excluded(self, node, own_region, regions) -> bool:
        """Liegt node im Bereich einer anderen Soll-Stelle, der enger ist als der eigene?"""
        for r in regions:
            if own_region is not None and (same(r, own_region) or not inside(r, own_region)):
                continue
            if inside(node, r):
                return True
        return False

    def _catch_exact(self, m: Method, target) -> list:
        """Fangblöcke, die genau den Abbruch von target fangen: target ist die
        einzige Anweisung im try, die nicht nur loggt oder deklariert."""
        p = target.parent
        if p is None or p.type != "block" or p.parent is None or p.parent.type not in TRY_TYPES:
            return []
        if not same(p.parent.child_by_field_name("body"), p):
            return []
        for sib in named(p):
            if same(sib, target):
                continue
            if not self._transparent(m, sib):
                return []
        return [
            c.child_by_field_name("body") for c in p.parent.named_children if c.type == "catch_clause"
        ]

    def _transparent(self, m: Method, stmt) -> bool:
        if self.N.pure_log(m, stmt):
            return True
        if stmt.type == "local_variable_declaration":
            return not any(
                n.type in ("method_invocation", "object_creation_expression") for n in walk(stmt)
            )
        return False

    def _region_hits(self, m: Method, region, regions, mark_extra: str | None = None) -> list[Hit]:
        hits = []
        for c in self.N.calls_in(m):
            if not inside(c.node, region) or self._excluded(c.node, region, regions):
                continue
            conds, _ = chain(c.node, region)
            h = Hit(c)
            labels = [x.label for x in conds] + c.inner_conds
            if labels:
                h.marken.add("zusatzbedingung")
                h.bedingung = labels
            if mark_extra:
                h.marken.add(mark_extra)
            hits.append(h)
        return hits

    def _eval_branch(self, m: Method, region, target, regions) -> list[Hit]:
        hits = self._region_hits(m, region, regions)
        for body in self._catch_exact(m, target):
            hits += self._region_hits(m, body, regions, "fangblock")
        return hits

    def _eval_remote_check(self, m: Method, st, regions) -> list[Hit]:
        """Prüfung liegt in einer anderen Datei: bedingter Log direkt vor dem
        Anker (D29 (1)) oder Log im Fangblock, der genau diesen Abbruch fängt."""
        hits = []
        p = st.parent
        if p is not None and p.type == "block":
            sibs = named(p)
            idx = next(i for i, s in enumerate(sibs) if same(s, st))
            calls = self.N.calls_in(m)
            for sib in reversed(sibs[:idx]):
                if not self._transparent(m, sib):
                    break
                for c in calls:
                    if not inside(c.node, sib):
                        continue
                    conds, _ = chain(c.node, p)
                    labels = [x.label for x in conds] + c.inner_conds
                    if labels:
                        hits.append(Hit(c, marken={"vorgezogen"}, bedingung=labels))
        for body in self._catch_exact(m, st):
            hits += self._region_hits(m, body, regions, "fangblock")
        return hits

    @staticmethod
    def _relation(a_stmt, node) -> tuple[str | None, object]:
        """Lage von node zur Aktion: after, before oder None (anderer Weg)."""
        if inside(node, a_stmt):
            return None, None
        anc = []
        x = a_stmt
        while x is not None:
            anc.append(x)
            x = x.parent
        child_c = node
        x = node.parent
        while x is not None and not any(same(x, a) for a in anc):
            child_c = x
            x = x.parent
        if x is None:
            return None, None
        lca = x
        idx = next(i for i, a in enumerate(anc) if same(a, lca))
        child_a = anc[idx - 1]
        if lca.type in TRY_TYPES:
            if child_c.type == "finally_clause":
                return "after", lca
            return None, lca
        if lca.type == "if_statement":
            return None, lca
        return ("after" if child_c.start_byte > child_a.start_byte else "before"), lca

    @staticmethod
    def _throws_between(node, lca) -> bool:
        x = node.parent
        while x is not None and not same(x, lca):
            if x.type == "block" and any(k.type == "throw_statement" for k in named(x)):
                return True
            x = x.parent
        return False

    def _eff_block(self, m: Method, node):
        """Block des Log-Aufrufs; if-Anweisungen, die nur loggen, zählen zum
        umgebenden Block."""
        s = stmt_of(node)
        while True:
            p = s.parent
            if p is None:
                return s
            if p.type == "block" and p.parent is not None and p.parent.type == "if_statement" and self.N.pure_log(m, p.parent):
                s = p.parent
            elif p.type == "if_statement" and self.N.pure_log(m, p):
                s = p
            else:
                return p

    @staticmethod
    def _anchor_blocks(a_stmt) -> list:
        """Block der Aktion; ein try-Rumpf zählt zum umgebenden Block."""
        blocks = []
        p = a_stmt.parent
        while p is not None:
            blocks.append(p)
            if p.type == "block" and p.parent is not None and p.parent.type in TRY_TYPES:
                p = p.parent.parent
            else:
                break
        return blocks

    def _evidence(self, m: Method, node, lca, conds) -> tuple[frozenset, tuple]:
        """Token der Umgebung eines Log-Aufrufs für die Zuordnung nach symbols:
        zuerst die Anweisungen der umschließenden Blöcke bis zum gemeinsamen
        Block, dann je Zweig, in dem ein Merker aus der Bedingung gesetzt wird,
        die Anweisungen dieses Zweigs."""
        toks: set = set()
        x = node.parent
        while x is not None and not same(x, lca):
            if x.type == "block":
                for kdn in named(x):
                    if kdn.type in SIMPLE_STMTS:
                        toks |= self.N.tokens(kdn)
            x = x.parent
        local_vars = self.N.local_vars(m)
        flags = set()
        for c in conds:
            if c.kind in ("if", "else"):
                flags |= self.N.tokens(c.node.child_by_field_name("condition")) & local_vars
        branches: dict = {}
        if flags:
            for n in walk(m.body):
                if n.type != "assignment_expression":
                    continue
                left = n.child_by_field_name("left")
                if left is None or text(left) not in flags:
                    continue
                if not chain(n, m.body)[0]:
                    continue
                blk = stmt_of(n).parent
                if blk is not None and blk.type == "block" and key(blk) not in branches:
                    btoks: set = set()
                    for kdn in named(blk):
                        if kdn.type in SIMPLE_STMTS:
                            btoks |= self.N.tokens(kdn)
                    branches[key(blk)] = frozenset(btoks)
        return frozenset(toks), tuple(branches.values())

    @staticmethod
    def _only_in_catch(call: Call, anchors) -> bool:
        """Log in einem Fangblock, in dem keine der Anweisungen der Stelle steht,
        auch über eine Hilfsmethode, die nur in Fangblöcken loggt (D39 (2))."""
        if call.only_catch:
            return True
        x = call.node.parent
        while x is not None:
            if x.type == "catch_clause" and not any(inside(a, x) for a in anchors):
                return True
            x = x.parent
        return False

    def _eval_action(self, m: Method, st, site: dict, regions) -> list[Hit]:
        hits = []
        conditional = site.get("conditionality") == "conditional"
        conds_a, _ = chain(st, m.body)
        blocks_a = self._anchor_blocks(st)
        syms = {last_seg(s) for s in site.get("symbols") or []}
        for c in self.N.calls_in(m):
            n = c.node
            rel, lca = self._relation(st, n)
            if rel is None or self._excluded(n, None, regions) or self._throws_between(n, lca):
                continue
            if self._only_in_catch(c, [st]):
                continue
            conds_c, _ = chain(n, m.body)
            extra = [x for x in conds_c if not any(same_cond(x, y) for y in conds_a)]
            missing = [y for y in conds_a if not any(same_cond(x, y) for x in conds_c)]
            shared = [x for x in conds_c if any(same_cond(x, y) for y in conds_a)]
            own = [x.label for x in extra] + c.inner_conds
            ev, zw = self._evidence(m, n, lca, extra)
            h = Hit(c, rel=rel, evidence=ev, zweige=zw)
            if rel == "after":
                if conditional:
                    if missing or not conds_a:
                        if own:
                            h.bedingung = own
                        else:
                            h.maengel.add("bedingung_fehlt")
                    else:
                        h.bedingung = [x.label for x in shared] + own
                        if own:
                            h.marken.add("zusatzbedingung")
                elif own:
                    h.marken.add("zusatzbedingung")
                    h.bedingung = own
            else:
                eff = self._eff_block(m, n)
                in_block = any(same(eff, b) for b in blocks_a)
                if not in_block and eff.type == "block":
                    in_block = any(
                        kdn.type in SIMPLE_STMTS and not inside(st, kdn) and syms & self.N.tokens(kdn)
                        for kdn in named(eff)
                    )
                if not in_block:
                    continue
                labels = [x.label for x in conds_c] + c.inner_conds
                if conditional and not labels:
                    continue
                h.maengel.add("vor_der_aktion")
                h.bedingung = labels
            hits.append(h)
        return hits

    def _stores(self, m: Method, symbols) -> list:
        """Anweisungen der Methode, in denen alle Aufhänger der Stelle stehen."""
        req = {last_seg(s) for s in symbols}
        if not req:
            return []
        return [n for n in walk(m.body) if n.type in SIMPLE_STMTS and req <= self.N.tokens(n)]

    def _eval_exit(self, m: Method, site: dict, regions) -> list[Hit]:
        """Funktionsende (D37): Treffer ist ein Log nach der letzten
        Speicheranweisung oder, mit eigener Bedingung, nach einer
        Speicheranweisung in deren bedingtem Block. Ein Log vor einer
        Speicheranweisung in deren Block oder im obersten Block zwischen zwei
        Speicheranweisungen ist ein Treffer mit Mangel vor_der_aktion."""
        stores = self._stores(m, site.get("symbols") or [])
        if not stores:
            return []
        last = stores[-1]

        def top(node):
            while node.parent is not None and not same(node.parent, m.body):
                node = node.parent
            return node

        hits = []
        for c in self.N.calls_in(m):
            n = c.node
            if any(inside(n, s) for s in stores) or self._excluded(n, None, regions):
                continue
            if self._only_in_catch(c, stores):
                continue
            rel, lca = self._relation(last, n)
            ok = rel == "after" and not self._throws_between(n, lca)
            if not ok:
                for s in stores[:-1]:
                    blk = s.parent
                    if not chain(s, m.body)[0] or blk is None or not inside(n, blk):
                        continue
                    rel, lca = self._relation(s, n)
                    if rel == "after" and not self._throws_between(n, lca):
                        ok = True
                        break
            labels = [x.label for x in chain(n, m.body)[0]] + c.inner_conds
            h = Hit(c)
            if ok:
                if labels:
                    h.marken.add("zusatzbedingung")
                    h.bedingung = labels
                hits.append(h)
                continue
            # vor der Aktion: im Block einer Speicheranweisung davor (Abgrenzung wie beim
            # Aktionsanker, D31 (6)) oder im obersten Block zwischen zwei Speicheranweisungen
            eff = self._eff_block(m, n)
            before = any(
                n.start_byte < s.start_byte and any(same(eff, b) for b in self._anchor_blocks(s)) for s in stores
            )
            if not before and same(eff, m.body):
                before = top(stores[0]).end_byte <= n.start_byte < top(last).start_byte
            if before:
                h.maengel.add("vor_der_aktion")
                h.bedingung = labels
                hits.append(h)
        return hits

    # ----- Sammel-Log (D39 (5)) -------------------------------------------

    @staticmethod
    def _collector(st):
        """Fehlersammler einer Stelle ohne Abbruch: bei einer Zuweisung die
        Variable, bei einem Aufruf das Objekt ("" für das eigene Objekt)."""
        if st.type != "expression_statement" or not named(st):
            return None
        e = named(st)[0]
        if e.type == "assignment_expression":
            left = e.child_by_field_name("left")
            return ("var", text(left)) if left is not None and left.type == "identifier" else None
        if e.type == "method_invocation":
            obj = e.child_by_field_name("object")
            return ("obj", "" if obj is None or obj.type == "this" else norm(text(obj)))
        return None

    def _reads(self, cond, coll) -> bool:
        """Liest die Bedingung den Sammler? Maßgeblich sind ihre Operanden: die
        Variable selbst oder ein Aufruf ohne Argumente am Objekt des Sammlers.
        Der Aufruf zählt nur, wenn die Methode nicht in der Originaldatei
        selbst definiert ist (D40 (22)): isAdd() ist eine eigene Abfrage,
        hasActionErrors() kommt aus der Basisklasse."""
        stack = [cond]
        while stack:
            n = stack.pop()
            if n.type in ("parenthesized_expression", "unary_expression", "binary_expression"):
                stack.extend(named(n))
            elif coll[0] == "var":
                if n.type == "identifier" and text(n) == coll[1]:
                    return True
            elif n.type == "method_invocation":
                args = n.child_by_field_name("arguments")
                obj = n.child_by_field_name("object")
                oname = "" if obj is None or obj.type == "this" else norm(text(obj))
                name = n.child_by_field_name("name")
                own = name is not None and text(name) in self.O.by_name
                if oname == coll[1] and (args is None or not named(args)) and not own:
                    return True
        return False

    def _collected_error_logs(self, results, locs, kinds, regions, outer_calls) -> tuple[dict, dict]:
        """Sammel-Logs: Log-Aufrufe auf dem Fehlerweg einer Sammelprüfung. Eine
        Sammelprüfung ist ein if nach mindestens einer Stelle ohne Abbruch, das
        selbst nicht Bereich einer Soll-Stelle ist und deren Fehlersammler liest.
        Fehlerweg ist von Zweig und else (ohne else: Rest des Blocks) der Weg
        ohne Aktions-Stelle; hat keiner eine, der Zweig. Liefert je Aufruf die
        Stellen davor und je Stelle die Aufrufe."""
        N = self.N
        own: dict[int, list] = {}  # Methode -> (Stelle, Anweisung, Sammler)
        actions = []
        for i, (loc, (kind, _)) in enumerate(zip(locs, kinds)):
            if loc.status != "ok":
                continue
            if kind == "N":
                coll = self._collector(loc.stmt)
                if coll is not None:
                    own.setdefault(loc.method.id, []).append((i, loc.stmt, coll))
            elif kind in ("C", "E"):
                actions.append(stmt_of(loc.outer_inv) if loc.outer_inv is not None else loc.stmt)

        def reach(m: Method, seen: frozenset) -> list:
            """Stellen in m und in den von m aufgerufenen lokalen Methoden; über
            Methoden hinweg trägt nur das eigene Objekt als Sammler."""
            found = [(i, coll) for i, _, coll in own.get(m.id, []) if coll == ("obj", "")]
            for _, tgt in N.local_calls.get(m.id, []):
                if tgt.id not in seen:
                    found += reach(tgt, seen | {tgt.id})
            return found

        by_call: dict[tuple, list[int]] = {}
        for m in N.methods:
            calls = [c for c in N.calls_in(m) if c.key in outer_calls]
            if not calls:
                continue
            for f in walk(m.body):
                if f.type != "if_statement":
                    continue
                cons = f.child_by_field_name("consequence")
                alt = f.child_by_field_name("alternative")
                cond = f.child_by_field_name("condition")
                if cons is None or cond is None:
                    continue
                if any(inside(f, r) or same(r, cons) or same(r, alt) for r in regions):
                    continue
                before = [(i, coll) for i, st, coll in own.get(m.id, []) if st.end_byte <= f.start_byte]
                for inv, tgt in N.local_calls.get(m.id, []):
                    if inv.end_byte <= f.start_byte and tgt.id != m.id:
                        before += reach(tgt, frozenset({m.id, tgt.id}))
                ids = sorted({i for i, coll in before if self._reads(cond, coll)})
                if not ids:
                    continue
                if alt is not None:
                    other = [alt]
                elif f.parent is not None and f.parent.type == "block":
                    other = [k for k in named(f.parent) if k.start_byte >= f.end_byte]
                else:
                    other = []
                act_cons = any(inside(a, cons) for a in actions)
                act_other = any(inside(a, k) for a in actions for k in other)
                if act_cons and act_other:
                    continue
                path = other if act_cons else [cons]
                for c in calls:
                    if any(inside(c.node, k) for k in path) and not any(inside(c.node, r) for r in regions):
                        have = by_call.setdefault(c.key, [])
                        have += [i for i in ids if i not in have]
        by_site: dict[int, list[Call]] = {}
        for k, ids in by_call.items():
            ids.sort()
            for i in ids:
                by_site.setdefault(i, []).append(outer_calls[k])
        return by_call, by_site

    # ----- Gesamtablauf ---------------------------------------------------

    def run(self) -> Result:
        N = self.N
        for s in self.sites:
            m, _ = find_method(N, s["method"])
            if m is not None:
                N.site_methods.add(m.id)
            for eq in s.get("equivalent_location") or []:
                if eq.get("file") == s.get("file"):
                    m2, _ = find_method(N, eq["method"])
                    if m2 is not None:
                        N.site_methods.add(m2.id)
        # Aufhänger vorab bestimmen: Ein Probeaufruf kann dieselbe Prüfung sein wie
        # der Aufhänger nach dem Aufruf der Log-Methode (Nachtrag zu D42 (b)).
        for s in self.sites:
            try:
                loc = self.locate(s)
            except AnnotationError:
                continue
            if loc.status == "ok" and loc.stmt is not None:
                N.anchor_stmts.append(loc.stmt)
        N._logging_only.clear()
        if N.root.has_error:
            self.hints.append("Ausgabedatei enthält Syntaxfehler; der Baum ist an diesen Stellen unvollständig")

        # Gleichwertige Stellen in derselben Datei zählen wie die Soll-Stelle (D19 (7))
        results = [SiteResult(s) for s in self.sites]
        n_real = len(results)
        for i, s in enumerate(self.sites):
            for eq in s.get("equivalent_location") or []:
                if eq.get("file") != s.get("file"):
                    continue
                if not eq.get("line"):
                    results[i].hinweis.append("gleichwertige Stelle ohne Zeile nicht geprüft")
                    continue
                pseudo = dict(s, method=eq["method"], line=eq["line"], symbols=[], equivalent_location=[])
                pseudo["_equiv_of"] = i
                results.append(SiteResult(pseudo))
        locs: list[Loc] = []
        kinds: list[tuple] = []
        for r in results:
            try:
                loc = self.locate(r.site)
            except AnnotationError as e:
                if "_equiv_of" not in r.site:
                    raise
                loc = Loc("nicht_zugeordnet", reason=str(e))
            locs.append(loc)
            if loc.status != "ok":
                r.zeichen = "nicht_zugeordnet"
                r.hinweis.append(loc.reason)
                kinds.append(("", None))
                continue
            kind, region = self._kind_region(r.site, loc)
            r.kind = kind
            r.zeile_stelle = line(loc.outer_inv) if loc.outer_inv is not None else line(loc.stmt)
            if kind == "?":
                r.zeichen = "nicht_zugeordnet"
                r.hinweis.append(f"Anker {r.site['anchor']} an dieser Anweisung in Fassung 0 nicht geregelt")
            if loc.method.node.has_error:
                r.hinweis.append("Syntaxfehler in der Methode")
            kinds.append((kind, region))
        regions = [reg for kind, reg in kinds if kind in ("A", "D", "N") and reg is not None]

        outer_calls: dict[tuple, Call] = {}
        for m in N.methods:
            if not N.is_helper(m):
                for c in N.calls_in(m):
                    outer_calls[c.key] = c
        for c in N.calls_in(None):
            outer_calls[c.key] = c

        raw: list[list[Hit]] = []
        for r, loc, (kind, region) in zip(results, locs, kinds):
            if loc.status != "ok" or kind == "?":
                raw.append([])
                continue
            m, st = loc.method, loc.stmt
            if kind in ("A", "D"):
                target = st
                if kind == "A" and st.type != "if_statement":
                    target = region.parent if region.parent is not None and region.parent.type == "if_statement" else st
                hits = self._eval_branch(m, region, target, regions) if kind == "A" else self._region_hits(m, region, regions)
            elif kind == "N":
                hits = self._region_hits(m, region, regions)
            elif kind == "B":
                hits = self._eval_remote_check(m, st, regions)
            elif kind == "E":
                hits = self._eval_exit(m, r.site, regions)
            else:
                hits = self._eval_action(m, st, r.site, regions)
            if loc.outer_inv is not None:
                # Aufhänger liegt in einer Hilfsmethode: der Aufruf der Hilfsmethode ist die Stelle
                outer = outer_calls.get(key(loc.outer_inv))
                mapped = []
                if outer is None:
                    # keine Hilfsmethode (D42 (11)): die Logs zählen dort, wo sie stehen
                    mapped = [h for h in hits if h.call.key in outer_calls]
                elif hits:
                    h = Hit(outer)
                    for x in hits:
                        h.maengel |= x.maengel
                        h.marken |= x.marken
                        h.bedingung += [b for b in x.bedingung if b not in h.bedingung]
                        h.rel = h.rel or x.rel
                        h.evidence |= x.evidence
                        h.zweige += tuple(z for z in x.zweige if z not in h.zweige)
                    h.marken.add("ueber_hilfsmethode")
                    mapped.append(h)
                if kind == "B":
                    outer_m = loc.outer_method
                    mapped += self._eval_remote_check(outer_m, stmt_of(loc.outer_inv), regions)
                hits = mapped
            for h in hits:
                if h.call.kind == "hilfsmethode":
                    h.marken.add("ueber_hilfsmethode")
                    if h.call.inner_conds or N.probe_catch(h.call.helper):
                        # eigene Bedingung in der Hilfsmethode: Treffer mit Marke, kein Mangel (D42 (7))
                        h.marken.add("bedingung_in_hilfsmethode")
            raw.append(hits)

        # Ein Sammel-Log zählt für keine Soll-Stelle (D39 (5))
        self.sammel, self.sammel_at = self._collected_error_logs(results, locs, kinds, regions, outer_calls)
        for hits in raw:
            hits[:] = [h for h in hits if h.call.key not in self.sammel]

        # Ein Log, das eine Prüfung oder einen Fangblock trifft, meldet keine Aktion
        taken = {h.call.key for hits, (kind, _) in zip(raw, kinds) if kind in ("A", "B", "D", "N") for h in hits}
        for hits, (kind, _) in zip(raw, kinds):
            if kind in ("C", "E"):
                hits[:] = [h for h in hits if h.call.key not in taken]
        self.skipped: dict[tuple, list[str]] = {}
        self.skipped_at: dict[int, list[Call]] = {}
        self._attribute_actions(results, locs, kinds, raw)
        for r, hits in zip(results[n_real:], raw[n_real:]):
            parent = r.site["_equiv_of"]
            if r.zeichen == "nicht_zugeordnet":
                results[parent].hinweis.append("gleichwertige Stelle nicht gefunden: " + "; ".join(r.hinweis))
            have = {h.call.key for h in raw[parent]}
            for h in hits:
                if h.call.key not in have:
                    h.marken.add("gleichwertige_stelle")
                    raw[parent].append(h)
        del results[n_real:], raw[n_real:], locs[n_real:], kinds[n_real:]
        self._finish_sites(results, raw)
        calls = self._classify(results, list(outer_calls.values()), locs, kinds)
        return Result(results, calls, self.hints, self.N)

    def _attribute_actions(self, results, locs, kinds, raw) -> None:
        """Aktionsanker: ein Log gehört zur letzten Aktion davor; teilen sich
        Stellen den Anker, entscheiden die symbols, sonst mehrdeutig."""
        idx_c = [i for i, (kind, _) in enumerate(kinds) if kind == "C" and locs[i].status == "ok"]
        by_call: dict[tuple, list[tuple]] = {}
        for i in idx_c:
            for h in raw[i]:
                by_call.setdefault(h.call.key, []).append((i, h))
        keep: dict[int, list[Hit]] = {i: [] for i in idx_c}
        for entries in by_call.values():
            after = [(i, h) for i, h in entries if h.rel == "after"]
            before = [(i, h) for i, h in entries if h.rel == "before"]
            if after:
                pos = max(locs[i].stmt.start_byte for i, _ in after)
                group = [(i, h) for i, h in after if locs[i].stmt.start_byte == pos]
                # Log nach mehreren Aktionen: nur die letzte zählt, die übrigen werden gemeldet (D32 (3))
                last_ids = {results[i].site["site_id"] for i, _ in group}
                earlier = sorted((locs[i].stmt.start_byte, results[i].site["site_id"]) for i, _ in after
                                 if locs[i].stmt.start_byte != pos)
                ids = list(dict.fromkeys(sid for _, sid in earlier if sid not in last_ids))
                if ids:
                    call = group[0][1].call
                    self.skipped[call.key] = ids
                    for i, _ in after:
                        if results[i].site["site_id"] in ids:
                            self.skipped_at.setdefault(results[i].site.get("_equiv_of", i), []).append(call)
            elif before:
                pos = min(locs[i].stmt.start_byte for i, _ in before)
                group = [(i, h) for i, h in before if locs[i].stmt.start_byte == pos]
            else:
                group = [(i, h) for i, h in entries if not h.rel]
                for i, h in group:
                    keep[i].append(h)
                continue
            if len(group) == 1:
                keep[group[0][0]].append(group[0][1])
                continue
            a_toks = self.N.tokens(locs[group[0][0]].stmt)
            extras = {
                i: {last_seg(s) for s in results[i].site.get("symbols") or []} - a_toks for i, _ in group
            }
            plain = [(i, h) for i, h in group if not extras[i]]
            chosen, amb = [], []
            if len(group[0][1].zweige) > 1:
                # Merker in mehreren Zweigen gesetzt: der Log hängt an mehreren Vorgängen und trifft
                # jede Stelle, deren zusätzliche symbols in einem dieser Zweige stehen, und die
                # Stelle ohne zusätzliche symbols (D32 (1), D33 (1))
                matched = [(i, h) for i, h in group if extras[i]
                           and (extras[i] <= h.evidence or any(extras[i] <= z for z in h.zweige))]
                if len(plain) > 1:
                    chosen, amb = matched, plain
                elif matched or plain:
                    chosen = matched + plain
                else:
                    amb = group
                for i, h in chosen:
                    h.marken.add("zuordnung_ueber_symbols")
                    keep[i].append(h)
                for i, h in amb:
                    results[i].ambiguous.append(h.call)
                continue
            around = lambda h: h.evidence.union(*h.zweige)
            matched = [(i, h) for i, h in group if extras[i] and extras[i] <= around(h)]
            if matched:
                best = max(len(extras[i]) for i, _ in matched)
                top = [(i, h) for i, h in matched if len(extras[i]) == best]
                chosen, amb = (top, []) if len(top) == 1 else ([], top)
            else:
                chosen, amb = (plain, []) if len(plain) == 1 else ([], plain or group)
            for i, h in chosen:
                h.marken.add("zuordnung_ueber_symbols")
                keep[i].append(h)
            for i, h in amb:
                results[i].ambiguous.append(h.call)
        for i in idx_c:
            raw[i][:] = keep[i]

    def _finish_sites(self, results, raw) -> None:
        thr = LEVEL_ORDER[self.threshold]
        for n, (r, hits) in enumerate(zip(results, raw)):
            if r.zeichen == "nicht_zugeordnet":
                continue
            hits = sorted(hits, key=lambda h: h.call.node.start_byte)
            r.hits = hits
            if not hits:
                r.zeichen = "mehrdeutig" if r.ambiguous else "-"
                if r.zeichen == "-":
                    # Stelle ohne eigenen Log: übergangen (D33 (3)) oder vor einem Sammel-Log (D39 (5))
                    for marke, at in (("gesammelte_fehler", self.sammel_at), ("weitere_aktion_davor", self.skipped_at)):
                        if n in at:
                            lines = sorted({c.line for c in at[n]})
                            r.marken.append(marke)
                            r.hinweis.append(f"{marke}: Log in Zeile " + ", ".join(map(str, lines)))
                continue
            want = self.levels[r.site["event_id"]]
            maengel: set = set()
            marken: set = set()
            bed: list = []
            eff = []
            for h in hits:
                if h.call.guard:
                    h.maengel.add("sachfremde_bedingung")
                if LEVEL_ORDER[h.call.level] < LEVEL_ORDER[want]:
                    h.maengel.add("stufe_zu_niedrig")
                if len(h.call.levels) > 1:
                    r.hinweis.append(
                        f"Hilfsmethode {h.call.helper.name} loggt mit mehreren Stufen ({'/'.join(h.call.levels)})"
                    )
                if h.call.level_unresolved:
                    # Zweig am Aufruf nicht auflösbar: niedrigste Stufe mit Marke (D42 (8))
                    h.marken.add("stufe_nicht_aufloesbar")
                maengel |= h.maengel
                marken |= h.marken
                for b in h.bedingung:
                    if b not in bed:
                        bed.append(b)
                eff.append(LEVEL_ORDER[h.call.level] >= thr and not h.call.guard)
            r.maengel = sorted(maengel)
            r.marken = sorted(marken)
            r.bedingung = " | ".join(bed)
            r.zeichen = "T*" if maengel else "T"
            r.wirksam = "ja" if all(eff) else ("teilweise" if any(eff) else "nein")

    def _classify(self, results, calls, locs, kinds) -> list[CallResult]:
        out = {c.key: CallResult(c) for c in calls}
        for r in results:
            for n, h in enumerate(r.hits):
                cr = out.get(h.call.key)
                if cr is None:
                    continue
                cr.sites.append(r.site["site_id"])
                if n == 0:
                    cr.klasse = "T"
                elif cr.klasse != "T":
                    cr.klasse = "D"
            for c in r.ambiguous:
                cr = out.get(c.key)
                if cr is not None:
                    cr.hinweis.append(f"mehrdeutig:{r.site['site_id']}")
                    if cr.klasse == "ohne_soll_stelle":
                        cr.klasse = "mehrdeutig"
        for k, ids in self.skipped.items():
            if k in out:
                out[k].hinweis.append("weitere_aktion_davor:" + "+".join(ids))
        for k, idx in self.sammel.items():
            if k in out:
                out[k].hinweis.append("gesammelte_fehler:" + "+".join(results[i].site["site_id"] for i in idx))
        for cr in out.values():
            if cr.klasse in ("T", "D") or cr.call.method is None:
                continue
            # Log in einem früheren Zweig vor einem Abbruch-if (D31 (2)): nur melden
            m = cr.call.method
            best = None
            for r, loc, (kind, region) in zip(results, locs, kinds):
                if kind != "A" or loc.status != "ok" or loc.outer_inv is not None or loc.method.id != m.id:
                    continue
                f = loc.stmt if loc.stmt.type == "if_statement" else region.parent
                if f is None or f.type != "if_statement" or f.parent is None or f.parent.type != "block":
                    continue
                blk = f.parent
                n = cr.call.node
                if not inside(n, blk) or n.start_byte >= f.start_byte or inside(n, f):
                    continue
                if not chain(n, blk)[0] or self._throws_between(n, blk):
                    continue
                if best is None or f.start_byte < best[0]:
                    best = (f.start_byte, [r.site["site_id"]])
                elif f.start_byte == best[0]:
                    best[1].append(r.site["site_id"])
            if best:
                cr.hinweis.append("frueherer_zweig_vor:" + "+".join(best[1]))
        return sorted(out.values(), key=lambda c: c.call.node.start_byte)


def evaluate_source(orig_src: str, out_src: str, sites: list[dict], levels: dict, threshold: str) -> Result:
    return Evaluation(orig_src, out_src, sites, levels, threshold).run()
