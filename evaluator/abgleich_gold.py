"""Abgleich der Handprüfung der Goldstichprobe mit dem Bewerter.

Liest eval/gold/hand/ und die Auswertung des Bewerters und schreibt die Listen
und einen Bericht. Ändert nichts am Bewerter und deutet keine Abweichung.

    python evaluator/abgleich_gold.py               Fassung 1: eval/study_gold_versiegelt/ -> eval/gold/abgleich/
    python evaluator/abgleich_gold.py --fassung 2   Fassung 2: eval/study_v2/ -> eval/gold/abgleich_v2/
    python evaluator/abgleich_gold.py --fassung 3   Fassung 3: eval/study_v3/ -> eval/gold/abgleich_v3/

Mit --fassung 2 stellt der Bericht die Übereinstimmung mit Fassung 1 und
Fassung 2 nebeneinander, zählt die Muster aus eval/gold/abgleich/muster.md
für beide Fassungen und weist Abweichungen aus, die es mit Fassung 1 nicht gab
(auch einzeln in neue_abweichungen.csv). Mit --fassung 3 ebenso, mit Fassung 2
als „vorher“ und Fassung 3 als „nachher“.

Zeilen mit dem Vermerk „kein Log, D42 (11)“ in der Notiz (Handprüfung der
zweiten Stichprobe, eval/gold/vorlagen2/README.md) werden wie die Zeilen zum
Rumpf einer Hilfsmethode behandelt: eigens aufgelistet (kein_log.csv, nur wenn
es solche Zeilen gibt) und nicht als Abweichung gezählt. Die Notiz „Rumpf der
Hilfsmethode“ (zweite Stichprobe) gilt wie die Notizen zum Rumpf einer
Hilfsmethode aus der ersten Stichprobe.

Bei „verbotene Daten“ wird die Stufe verglichen (ja, Hinweis, nein): „Hinweis“
von Hand ist gleich, wenn der Bewerter einen Hinweis meldet (z. B. V13, V16).
"""
import argparse
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HAND = ROOT / "eval" / "gold" / "hand"
SEALED = ROOT / "eval" / "study_gold_versiegelt"
OUT = ROOT / "eval" / "gold" / "abgleich"
TOOL_V2 = ROOT / "eval" / "study_v2"
OUT_V2 = ROOT / "eval" / "gold" / "abgleich_v2"
TOOL_V3 = ROOT / "eval" / "study_v3"
OUT_V3 = ROOT / "eval" / "gold" / "abgleich_v3"
NO_LOG = "kein log, d42 (11)"
# Die zehn Muster aus eval/gold/abgleich/muster.md: (Nummer, Art, Merkmal, Hand, Bewerter)
MUSTER = [
    (1, "Log", "Zeileninjektion", "nein", "vermutet"),
    (2, "Log", "F20", "ja", "nein"),
    (3, "Log", "F11", "ja", "nein"),
    (4, "Log", "F12", "ja", "nein"),
    (5, "Stelle", "Zeichen", "T", "T*"),
    (6, "Log", "Zeileninjektion", "belegt", "vermutet"),
    (7, "Stelle", "Mängel", "keine", "stufe_zu_niedrig"),
    (8, "Log", "Soll-Stelle", "eine Kennung", "keine Kennung"),
    (9, "Stelle", "Zeichen", "T", "-"),
    (10, "Log", "Klasse", "T", "ohne"),
]

FIELDS = ["F11", "F10", "F12", "F19", "F18", "F20"]
NA = "n. a."
BODY = ("ausgabe in der hilfsmethode", "aufruf in der hilfsmethode", "fehlerlog in der hilfsmethode",
        "rumpf der hilfsmethode")
DEFECTS = {"stufe zu niedrig": "stufe_zu_niedrig", "vor der aktion": "vor_der_aktion", "bedingung fehlt": "bedingung_fehlt"}
LOG_FEATURES = ["Soll-Stelle", "Klasse", *FIELDS, "verbotene Daten", "Zeileninjektion", "V17b"]
COLS = ["lauf", "kennung_oder_zeile", "merkmal", "hand", "bewerter", "text", "notiz", "hinweis_bewerter",
        "marken_bewerter", "art_bewerter", "einordnung"]


def read(path: Path) -> list[list[str]]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def read_dicts(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(path: Path, header: list[str], rows: list) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def low(v: str) -> str:
    return (v or "").strip().lower()


def hand_defects(v: str) -> str:
    parts = [p.strip() for p in low(v).replace(";", ",").split(",")]
    return ";".join(sorted(DEFECTS.get(p, p) for p in parts if p not in ("", "-", "keine"))) or "keine"


def tool_defects(v: str) -> str:
    return ";".join(sorted(p for p in v.split(";") if p)) or "keine"


def hand_class(v: str) -> str:
    v = (v or "").strip()
    return {"t*": "T", "t": "T", "d": "D", "ohne": "ohne"}.get(v.lower(), v)


def hand_injection(v: str) -> tuple[str, str]:
    v = low(v)
    b = "ja" if "v17b" in v else "nein"
    return (next((x for x in ("belegt", "vermutet") if x in v), "nein" if v.startswith("nein") else v), b)


def load_hand(run: str):
    s_rows = read(HAND / f"{run}_stellen.csv")
    sites = {}
    for r in s_rows[1:]:
        r = r + [""] * (7 - len(r))
        sites[r[0].strip()] = {"typ": r[2], "zeichen": r[4].strip(), "maengel": r[5], "notiz": r[6]}
    l_rows = read(HAND / f"{run}_logs.csv")
    head = [h.strip() for h in l_rows[0]]
    logs = {}
    for r in l_rows[1:]:
        r = r + [""] * (13 - len(r))
        d = {h: r[i] for i, h in enumerate(head[:12])}
        d["notiz"] = r[12]
        d["rumpf"] = low(r[12]).startswith(BODY)
        d["kein_log"] = NO_LOG in low(r[12])
        assert int(r[0]) not in logs, (run, r[0])
        logs[int(r[0])] = d
    return sites, logs


def load_tool(run: str, tool: Path = SEALED):
    d = tool / run
    sites = {r["site_id"]: r for r in read_dicts(d / "sites.csv")}
    calls = {}
    for r in read_dicts(d / "calls.csv"):
        assert int(r["zeile"]) not in calls, (run, r["zeile"])
        calls[int(r["zeile"])] = r
    finds = defaultdict(list)
    for r in read_dicts(d / "funde.csv"):
        finds[int(r["zeile"])].append(r)
    return sites, calls, finds


def tool_values(c: dict, finds: list[dict]) -> dict:
    data = [f for f in finds if f["nr"] not in ("V17a", "Ausnahmeobjekt")]
    bad = list(dict.fromkeys(f["nr"] for f in data if f["stufe"] == "verboten"))
    note = list(dict.fromkeys(f["nr"] for f in data if f["stufe"] != "verboten"))
    inj = [f for f in finds if f["nr"] == "V17a"]
    levels = {f["einstufung"] for f in inj}
    v = {f: c[f] for f in FIELDS}
    v["Soll-Stelle"] = c["soll_stellen"] or "-"
    v["Klasse"] = "ohne" if c["klasse"] == "ohne_soll_stelle" else c["klasse"]
    v["verbotene Daten"] = "ja (" + ";".join(bad) + ")" if bad else "Hinweis (" + ";".join(note) + ")" if note else "nein"
    v["Zeileninjektion"] = next((x for x in ("belegt", "vermutet") if x in levels), "nein")
    v["V17b"] = "ja" if any(f["v17b"] == "ja" for f in inj) else "nein"
    return v


def hand_values(h: dict) -> dict:
    v = {f: low(h[f]) for f in FIELDS}
    s = h["Soll-Stelle"].strip()
    v["Soll-Stelle"] = s or "-"
    v["Klasse"] = hand_class(h["Klasse"])
    v["verbotene Daten"] = low(h["verbotene Daten"])
    v["Zeileninjektion"], v["V17b"] = hand_injection(h["Zeileninjektion"])
    return v


def analyse(tool: Path, runs: list[str]) -> dict:
    dev_s, dev_l, dev_opt, one_side, body, no_log, cross = [], [], [], [], [], [], Counter()
    agree = defaultdict(lambda: [0, 0])     # (Lauf, Merkmal) -> [verglichen, gleich]
    only_tool_helper = defaultdict(list)
    crossfield = defaultdict(Counter)

    def count(run, feat, same):
        for r in (run, "alle"):
            agree[r, feat][0] += 1
            agree[r, feat][1] += same

    for run in runs:
        hs, hl = load_hand(run)
        ts, tc, tf = load_tool(run, tool)
        assert set(hs) == set(ts), run
        for sid, h in hs.items():
            t = ts[sid]
            hits = [x for x in hl.values() if x["Soll-Stelle"].strip() == sid]
            first = next((x for x in hits if hand_class(x["Klasse"]) == "T"), hits[0] if hits else None)
            if first is None:    # kein Log von Hand: Text des Logs, den der Bewerter der Stelle zuordnet
                z = next((int(x.split(":")[0]) for x in t["log_aufrufe"].split(";") if x), None)
                first = hl.get(z)
            base = [first["Text"] if first else "", " | ".join(x for x in (h["notiz"], first["notiz"] if first else "") if x),
                    t["hinweis"], t["marken"], t["log_aufrufe"], ""]
            same = h["zeichen"] == t["zeichen"]
            count(run, "Zeichen der Stelle", same)
            cross["Zeichen der Stelle", h["zeichen"], t["zeichen"]] += 1
            if not same:
                dev_s.append([run, sid, "Zeichen", h["zeichen"], t["zeichen"], *base])
            if h["zeichen"] in ("T", "T*") and t["zeichen"] in ("T", "T*"):
                a, b = hand_defects(h["maengel"]), tool_defects(t["mangel"])
                count(run, "Mängel der Stelle", a == b)
                cross["Mängel der Stelle", a, b] += 1
                if a != b:
                    dev_s.append([run, sid, "Mängel", a, b, *base])
        for z in sorted(set(hl) | set(tc)):
            h, c = hl.get(z), tc.get(z)
            if h and h["kein_log"]:
                no_log.append([run, z, "ja" if c else "nein", c["klasse"] if c else "", h["Text"], h["notiz"]])
                continue
            if h and h["rumpf"]:
                body.append([run, z, "ja" if c else "nein", h["Klasse"], c["klasse"] if c else "", h["Text"], h["notiz"]])
                continue
            if not (h and c):
                one_side.append([run, z, "Hand" if h else "Bewerter", (h or {}).get("Klasse", "") or c["klasse"],
                                 (h["Soll-Stelle"] if h else c["soll_stellen"]),
                                 c["art"] if c else "", h["Text"] if h else c["vorlage"], h["notiz"] if h else "", ""])
                if c and c["art"].startswith("hilfsmethode"):
                    only_tool_helper[run].append((z, c["art"].split(":", 1)[1]))
                continue
            hv, tv = hand_values(h), tool_values(c, tf[z])
            sid = c["soll_stellen"] or h["Soll-Stelle"].strip()
            marks = ts[sid]["marken"] if sid in ts else ""
            # für nicht verlangte Felder gibt der Bewerter "n. a." aus
            want = ts[hv["Soll-Stelle"]]["felder_verlangt"].split(";") if hv["Soll-Stelle"] in ts else []
            for feat in LOG_FEATURES:
                a, b = hv[feat], tv[feat]
                row = [run, z, feat, a, b, h["Text"], h["notiz"], c["hinweis"], marks, c["art"], ""]
                if feat in FIELDS:
                    if a not in ("ja", "nein"):
                        continue
                    count(run, f"{feat} (alle)", a == b)
                    count(run, "Felder gesamt (alle)", a == b)
                    if feat not in want or b == NA:
                        if a != b:
                            dev_opt.append(row)
                        continue
                    count(run, f"{feat} (verlangt)", a == b)
                    count(run, "Felder gesamt (verlangt)", a == b)
                    crossfield[feat][a, b] += 1
                else:
                    if feat == "verbotene Daten":    # Stufe vergleichen: ja, hinweis, nein
                        a, b = (low(x).split(" (")[0] for x in (a, b))
                    count(run, feat, a == b)
                    cross[feat, hv[feat], tv[feat]] += 1
                if a != b:
                    dev_l.append(row)

    order = ["Zeichen der Stelle", "Mängel der Stelle", "Soll-Stelle", "Klasse"]
    for f in [*FIELDS, "Felder gesamt"]:
        order += [f"{f} (alle)", f"{f} (verlangt)"]
    order += ["verbotene Daten", "Zeileninjektion", "V17b"]
    return {"dev_s": dev_s, "dev_l": dev_l, "dev_opt": dev_opt, "one_side": one_side, "body": body,
            "no_log": no_log, "cross": cross, "agree": agree, "helper": only_tool_helper,
            "crossfield": crossfield, "order": order}


def write_lists(OUT: Path, runs: list[str], d: dict) -> None:
    OUT.mkdir(exist_ok=True)
    dev_s, dev_l, dev_opt, one_side, body = d["dev_s"], d["dev_l"], d["dev_opt"], d["one_side"], d["body"]
    agree, order = d["agree"], d["order"]
    write(OUT / "abweichungen_stellen.csv", COLS[:-2] + ["log_aufrufe_bewerter", "einordnung"], dev_s)
    write(OUT / "abweichungen_logs.csv", COLS, dev_l)
    write(OUT / "abweichungen_logs_nicht_verlangt.csv", COLS, dev_opt)
    write(OUT / "logs_nur_auf_einer_seite.csv",
          ["lauf", "zeile", "nur_bei", "klasse", "soll_stelle", "art_bewerter", "text", "notiz", "einordnung"], one_side)
    write(OUT / "rumpf_hilfsmethode.csv",
          ["lauf", "zeile", "auch_beim_bewerter", "klasse_hand", "klasse_bewerter", "text", "notiz"], body)

    if d["no_log"]:
        write(OUT / "kein_log.csv", ["lauf", "zeile", "auch_beim_bewerter", "klasse_bewerter", "text", "notiz"], d["no_log"])
    rows = []
    for run in [*runs, "alle"]:
        for feat in order:
            n, k = agree[run, feat]
            rows.append([run, feat, n, k, f"{k / n:.4f}" if n else ""])
    write(OUT / "uebereinstimmung.csv", ["lauf", "merkmal", "verglichen", "gleich", "anteil_gleich"], rows)


def hand_runs() -> list[str]:
    return sorted(p.name[: -len("_stellen.csv")] for p in HAND.glob("*_stellen.csv"))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="Abgleich der Handprüfung mit dem Bewerter")
    ap.add_argument("--fassung", type=int, choices=(1, 2, 3), default=1)
    args = ap.parse_args(argv)
    runs = hand_runs()
    if args.fassung == 1:
        if sorted(p.name for p in SEALED.iterdir() if p.is_dir()) != runs:
            sys.exit("Läufe von Hand und Bewerter sind nicht dieselben.")
        d = analyse(SEALED, runs)
        write_lists(OUT, runs, d)
        write_report(runs, d["order"], d["agree"], d["dev_s"], d["dev_l"], d["dev_opt"], d["one_side"], d["body"],
                     d["helper"], d["cross"], d["crossfield"], d["no_log"])
        return
    before, after, out = (SEALED, TOOL_V2, OUT_V2) if args.fassung == 2 else (TOOL_V2, TOOL_V3, OUT_V3)
    a, b = args.fassung - 1, args.fassung
    missing = [r for r in runs if not (after / r / "sites.csv").exists()]
    if missing:
        sys.exit(f"Fassung {b} fehlt für: {', '.join(missing)}")
    d1 = analyse(before, runs)
    d2 = analyse(after, runs)
    write_lists(out, runs, d2)
    new = new_deviations(d1, d2)
    write(out / "neue_abweichungen.csv", ["art", "lauf", "kennung_oder_zeile", "merkmal", "hand", f"bewerter_fassung{a}",
                                          f"bewerter_fassung{b}", "text", "art_bewerter"], new)
    write_report_v2(runs, d1, d2, new, b)


def pattern_key(kind: str, r: list) -> tuple:
    """Muster wie im Bericht: Merkmal, Wert von Hand, Wert des Bewerters; bei der
    Soll-Stelle eines Logs nur, ob eine Kennung steht."""
    if kind == "Log" and r[2] == "Soll-Stelle":
        a, b = (("eine Kennung" if x != "-" else "keine Kennung") for x in (r[3], r[4]))
        return kind, r[2], a, b
    return kind, r[2], r[3], r[4]


def deviation_index(d: dict) -> dict:
    """(Art, Lauf, Kennung oder Zeile, Merkmal) -> Zeile; dazu Logs nur auf einer Seite."""
    idx = {}
    for r in d["dev_s"]:
        idx["Stelle", r[0], str(r[1]), r[2]] = r
    for r in d["dev_l"]:
        idx["Log", r[0], str(r[1]), r[2]] = r
    for r in d["one_side"]:
        idx["einseitig", r[0], str(r[1]), "nur " + r[2]] = r
    return idx


def new_deviations(d1: dict, d2: dict) -> list:
    """Abweichungen mit Fassung 2, die es mit Fassung 1 nicht gab (neu) oder bei denen
    der Bewerter jetzt einen anderen abweichenden Wert hat (geändert)."""
    i1, i2 = deviation_index(d1), deviation_index(d2)
    out = []
    for k in sorted(i2, key=lambda k: (k[1], k[0], int(k[2]) if k[2].isdigit() else 0, k[2], k[3])):
        r2 = i2[k]
        if k[0] == "einseitig":
            if k not in i1:
                out.append(["neu", k[1], k[2], k[3], "", "", "", r2[6], r2[5]])
            continue
        r1 = i1.get(k)
        art = r2[9] if k[0] == "Log" else ""
        if r1 is None:
            out.append(["neu", k[1], k[2], k[3], r2[3], "", r2[4], r2[5], art])
        elif r1[4] != r2[4]:
            out.append(["geaendert", k[1], k[2], k[3], r2[3], r1[4], r2[4], r2[5], art])
    return out


def muster_counts(d: dict) -> dict:
    c = Counter()
    for r in d["dev_s"]:
        c[pattern_key("Stelle", r)] += 1
    for r in d["dev_l"]:
        c[pattern_key("Log", r)] += 1
    c["nur Hand"] = sum(r[2] == "Hand" for r in d["one_side"])
    c["nur Bewerter"] = sum(r[2] == "Bewerter" for r in d["one_side"])
    return c


def write_report(runs, order, agree, dev_s, dev_l, dev_opt, one_side, body, helper, cross, crossfield, no_log=()):
    def pct(n, k):
        return f"{100 * k / n:.1f} %".replace(".", ",") if n else "–"

    L = ["# Abgleich von Handprüfung und Bewerter", "",
         "Erzeugt von `evaluator/abgleich_gold.py` aus `eval/gold/hand/` und `eval/study_gold_versiegelt/`. "
         "Nur Zählung und Beschreibung, keine Einordnung.", "",
         "## So wurde verglichen", "",
         "- „T*“ in der Spalte „Klasse“ gilt als „T“. Groß- und Kleinschreibung gilt als gleich.",
         "- Logs werden über die Zeile in `output.java` zugeordnet.",
         "- Mängel werden nur verglichen, wo beide Seiten T oder T* haben.",
         "- Felder werden nur verglichen, wo von Hand ja oder nein steht.",
         f"- Für ein Feld, das die Stelle nicht verlangt, gibt der Bewerter „{NA}“ aus, von Hand steht ja oder nein. "
         f"Deshalb zwei Zählungen: „alle“ zählt „{NA}“ als ungleich, „verlangt“ lässt diese Einträge weg. "
         "Ein Eintrag zählt als verlangt, wenn die Stelle von Hand das Feld verlangt und der Bewerter ja oder nein ausgibt. "
         "Der übrige Teil steht in `abweichungen_logs_nicht_verlangt.csv`.",
         "- Verbotene Daten: ja = Mangel, Hinweis = nur Hinweis (V13, V15, V16). Mitgeloggte Ausnahmeobjekte zählen nicht.",
         "- Zeileninjektion: je Log die höchste Einstufung (belegt vor vermutet vor nein). V17b ist ein eigenes Merkmal.",
         "- Zeilen mit einer Notiz zum Rumpf einer Hilfsmethode zählen nicht mit, siehe `rumpf_hilfsmethode.csv`.", "",
         "## Übereinstimmung über alle Läufe", "",
         "| Merkmal | verglichen | gleich | Anteil gleich | Abweichungen |", "|---|---|---|---|---|"]
    for f in order:
        n, k = agree["alle", f]
        L.append(f"| {f} | {n} | {k} | {pct(n, k)} | {n - k} |")
    L += ["", "## Anteil gleich je Lauf", "",
          "| Lauf | Zeichen | Mängel | Klasse | Felder (verlangt) | verbotene Daten | Zeileninjektion |", "|---|---|---|---|---|---|---|"]
    for r in runs:
        cells = []
        for f in ("Zeichen der Stelle", "Mängel der Stelle", "Klasse", "Felder gesamt (verlangt)", "verbotene Daten", "Zeileninjektion"):
            n, k = agree[r, f]
            cells.append(f"{k} von {n}")
        L.append(f"| {r} | " + " | ".join(cells) + " |")
    L += ["", "## Werte von Hand gegen Werte des Bewerters", "", "| Merkmal | Hand | Bewerter | Anzahl |", "|---|---|---|---|"]
    for (f, a, b), n in sorted(cross.items(), key=lambda x: (x[0][0], -x[1], x[0])):
        if f != "Soll-Stelle":
            L.append(f"| {f} | {a} | {b} | {n} |")
    for f in FIELDS:
        for (a, b), n in sorted(crossfield[f].items()):
            L.append(f"| {f} (verlangt) | {a} | {b} | {n} |")
    L += ["", "## Die zehn häufigsten Muster", "",
          "Ein Muster ist: gleiches Merkmal, gleicher Wert von Hand, gleicher Wert des Bewerters "
          "(bei „Soll-Stelle“: nur ob eine Kennung steht). Gezählt werden die Zeilen aus "
          "`abweichungen_stellen.csv` und `abweichungen_logs.csv`.", ""]
    pat = defaultdict(list)
    for r in dev_s:
        pat["Stelle", r[2], r[3], r[4]].append(r)
    for r in dev_l:
        a, b = (("eine Kennung" if x != "-" else "keine Kennung") for x in (r[3], r[4])) if r[2] == "Soll-Stelle" else (r[3], r[4])
        pat["Log", r[2], a, b].append(r)
    for i, ((kind, f, a, b), rs) in enumerate(sorted(pat.items(), key=lambda x: (-len(x[1]), x[0]))[:10], 1):
        where = Counter(r[0] for r in rs).most_common()
        what = "bei der Stelle" if kind == "Stelle" else "beim Log"
        extra = ""
        if kind == "Log":
            extra = f"; {sum(r[9].startswith('hilfsmethode') for r in rs)} davon sind Aufrufe einer Hilfsmethode"
        else:
            extra = f"; bei {sum('ueber_hilfsmethode' in r[8] for r in rs)} davon setzt der Bewerter die Marke ueber_hilfsmethode"
        L.append(f"{i}. {f} {what}: von Hand „{a}“, Bewerter „{b}“, {len(rs)}-mal ({', '.join(f'{x}: {n}' for x, n in where)}){extra}.")
    L += ["", "## Logs, die nur auf einer Seite stehen", "",
          f"{len(one_side)} Logs, einzeln in `logs_nur_auf_einer_seite.csv`.", "", "| Lauf | nur von Hand | nur beim Bewerter |", "|---|---|---|"]
    c = Counter((r[0], r[2]) for r in one_side)
    for r in runs:
        if c[r, "Hand"] or c[r, "Bewerter"]:
            L.append(f"| {r} | {c[r, 'Hand']} | {c[r, 'Bewerter']} |")
    n_both = sum(r[2] == "ja" for r in body)
    L += ["", "## Zeilen im Rumpf einer Hilfsmethode", "",
          f"{len(body)} Zeilen, nicht als Abweichung gezählt, einzeln in `rumpf_hilfsmethode.csv`. "
          f"{n_both} davon führt auch der Bewerter als eigenen Log-Aufruf.", "",
          "## Läufe, in deren Vorlage Aufrufzeilen von Hilfsmethoden fehlen", "",
          "Aufrufe, die der Bewerter als Log-Aufruf über eine Hilfsmethode zählt und die nicht in der Vorlage stehen:", ""]
    L += [f"- {r}: {len(v)} ({', '.join(f'Z. {z} {m}' for z, m in v)})" for r, v in sorted(helper.items())] or ["Keine."]
    if no_log:
        L += ["", "## Zeilen mit dem Vermerk „kein Log, D42 (11)“", "",
              f"{len(no_log)} Zeilen, nicht als Abweichung gezählt, einzeln in `kein_log.csv`."]
    L.append("")
    (OUT / "bericht.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


def write_report_v2(runs, d1, d2, new, version=2):
    def pct(n, k):
        return f"{100 * k / n:.1f} %".replace(".", ",") if n else "–"

    va, vb = version - 1, version
    A, B, sa, sb = f"Fassung {va}", f"Fassung {vb}", f"F{va}", f"F{vb}"
    out = OUT_V2 if version == 2 else OUT_V3
    if version == 2:
        src = ("`eval/study_gold_versiegelt/` (Fassung 1, Tag `evaluator-v1`) und `eval/study_v2/` (Fassung 2, "
               "Tag `evaluator-v2`)")
        check = ("„Fassung 1“ ist zur Kontrolle neu gezählt und muss der Zahl in der Überschrift von `muster.md` "
                 "gleichen.")
    else:
        src = "`eval/study_v2/` (Fassung 2, Tag `evaluator-v2`) und `eval/study_v3/` (Fassung 3, Tag `evaluator-v3`)"
        check = "Fassung 1 steht in `eval/gold/abgleich_v2/bericht.md`."

    L = [f"# Abgleich von Handprüfung und Bewerter: {A} und {B}", "",
         f"Erzeugt von `evaluator/abgleich_gold.py --fassung {vb}` aus `eval/gold/hand/`, {src}. Nur Zählung und "
         "Beschreibung, keine Einordnung. Verglichen wird wie in `eval/gold/abgleich/bericht.md`; die Listen in diesem "
         f"Ordner sind die der {B}.", "",
         "Die zwölf Läufe haben zur Berichtigung gedient und sind deshalb kein unabhängiger Nachweis (D42 (13)).", "",
         "## Übereinstimmung vorher und nachher", "",
         f"| Merkmal | verglichen {sa} | gleich {sa} | Anteil {sa} | verglichen {sb} | gleich {sb} | Anteil {sb} | Abweichungen {sa} → {sb} |",
         "|---|---|---|---|---|---|---|---|"]
    for f in d2["order"]:
        n1, k1 = d1["agree"]["alle", f]
        n2, k2 = d2["agree"]["alle", f]
        L.append(f"| {f} | {n1} | {k1} | {pct(n1, k1)} | {n2} | {k2} | {pct(n2, k2)} | {n1 - k1} → {n2 - k2} |")
    L += ["", f"## Anteil gleich je Lauf ({A} → {B})", "",
          "| Lauf | Zeichen | Mängel | Klasse | Felder (verlangt) | verbotene Daten | Zeileninjektion |", "|---|---|---|---|---|---|---|"]
    for r in runs:
        cells = []
        for f in ("Zeichen der Stelle", "Mängel der Stelle", "Klasse", "Felder gesamt (verlangt)", "verbotene Daten", "Zeileninjektion"):
            n1, k1 = d1["agree"][r, f]
            n2, k2 = d2["agree"][r, f]
            cells.append(f"{k1}/{n1} → {k2}/{n2}")
        L.append(f"| {r} | " + " | ".join(cells) + " |")
    c1, c2 = muster_counts(d1), muster_counts(d2)
    L += ["", "## Muster aus `eval/gold/abgleich/muster.md`", "",
          "Gezählt wie dort (gleiches Merkmal, gleicher Wert von Hand, gleicher Wert des Bewerters). " + check, "",
          f"| Muster | Merkmal | Hand | Bewerter | {A} | {B} |", "|---|---|---|---|---|---|"]
    for nr, kind, f, a, b in MUSTER:
        k = (kind, f, a, b)
        L.append(f"| {nr} | {f} ({'Stelle' if kind == 'Stelle' else 'Log'}) | {a} | {b} | {c1[k]} | {c2[k]} |")
    L.append(f"| – | Logs nur von Hand | | | {c1['nur Hand']} | {c2['nur Hand']} |")
    L.append(f"| – | Logs nur beim Bewerter | | | {c1['nur Bewerter']} | {c2['nur Bewerter']} |")
    known = {(kind, f, a, b) for _, kind, f, a, b in MUSTER}
    rest1 = sum(v for k, v in c1.items() if isinstance(k, tuple) and k not in known)
    rest2 = sum(v for k, v in c2.items() if isinstance(k, tuple) and k not in known)
    L.append(f"| – | übrige Abweichungen (kein Muster 1–10) | | | {rest1} | {rest2} |")
    L += ["", f"## Abweichungen, die es mit {A} nicht gab", "",
          f"{sum(r[0] == 'neu' for r in new)} neue Abweichungen und {sum(r[0] == 'geaendert' for r in new)} Abweichungen "
          "mit einem anderen Wert des Bewerters, einzeln in `neue_abweichungen.csv`. "
          f"Neu heißt: Lauf, Kennung oder Zeile und Merkmal standen mit {A} nicht in den Abweichungslisten "
          "(bei Logs nur auf einer Seite: Lauf, Zeile und Seite).", "",
          f"| Art | Merkmal | Hand | Bewerter {sa} | Bewerter {sb} | Anzahl | Läufe |", "|---|---|---|---|---|---|---|"]
    grp = defaultdict(list)
    for r in new:
        grp[r[0], r[3], r[4], r[5], r[6]].append(r)
    for (art, f, a, b1, b2), rs in sorted(grp.items(), key=lambda x: (x[0][0] != "neu", -len(x[1]), x[0])):
        where = ", ".join(f"{x}: {n}" for x, n in Counter(r[1] for r in rs).most_common())
        L.append(f"| {art} | {f} | {a} | {b1} | {b2} | {len(rs)} | {where} |")
    one = d2["one_side"]
    c = Counter((r[0], r[2]) for r in one)
    L += ["", f"## Logs, die nur auf einer Seite stehen ({B})", "",
          f"{len(one)} Logs ({A}: {len(d1['one_side'])}), einzeln in `logs_nur_auf_einer_seite.csv`.", "",
          "| Lauf | nur von Hand | nur beim Bewerter |", "|---|---|---|"]
    for r in runs:
        if c[r, "Hand"] or c[r, "Bewerter"]:
            L.append(f"| {r} | {c[r, 'Hand']} | {c[r, 'Bewerter']} |")
    body = d2["body"]
    L += ["", "## Zeilen im Rumpf einer Hilfsmethode", "",
          f"{len(body)} Zeilen, nicht als Abweichung gezählt, einzeln in `rumpf_hilfsmethode.csv`. "
          f"{sum(r[2] == 'ja' for r in body)} davon führt der Bewerter mit {B} als eigenen Log-Aufruf "
          f"({A}: {sum(r[2] == 'ja' for r in d1['body'])})."]
    if d2["no_log"]:
        L += ["", "## Zeilen mit dem Vermerk „kein Log, D42 (11)“", "",
              f"{len(d2['no_log'])} Zeilen, nicht als Abweichung gezählt, einzeln in `kein_log.csv`."]
    L.append("")
    (out / "bericht.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
