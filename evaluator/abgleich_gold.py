"""Abgleich der Handprüfung der Goldstichprobe mit dem Bewerter.

Liest eval/gold/hand/ und eval/study_gold_versiegelt/ und schreibt nach
eval/gold/abgleich/. Ändert nichts am Bewerter und deutet keine Abweichung.

    python evaluator/abgleich_gold.py
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HAND = ROOT / "eval" / "gold" / "hand"
SEALED = ROOT / "eval" / "study_gold_versiegelt"
OUT = ROOT / "eval" / "gold" / "abgleich"

FIELDS = ["F11", "F10", "F12", "F19", "F18", "F20"]
NA = "n. a."
BODY = ("ausgabe in der hilfsmethode", "aufruf in der hilfsmethode", "fehlerlog in der hilfsmethode")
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
        assert int(r[0]) not in logs, (run, r[0])
        logs[int(r[0])] = d
    return sites, logs


def load_tool(run: str):
    d = SEALED / run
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


def main() -> None:
    runs = sorted(p.name[: -len("_stellen.csv")] for p in HAND.glob("*_stellen.csv"))
    if sorted(p.name for p in SEALED.iterdir() if p.is_dir()) != runs:
        sys.exit("Läufe von Hand und Bewerter sind nicht dieselben.")
    OUT.mkdir(exist_ok=True)
    dev_s, dev_l, dev_opt, one_side, body, cross = [], [], [], [], [], Counter()
    agree = defaultdict(lambda: [0, 0])     # (Lauf, Merkmal) -> [verglichen, gleich]
    only_tool_helper = defaultdict(list)
    crossfield = defaultdict(Counter)

    def count(run, feat, same):
        for r in (run, "alle"):
            agree[r, feat][0] += 1
            agree[r, feat][1] += same

    for run in runs:
        hs, hl = load_hand(run)
        ts, tc, tf = load_tool(run)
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
                    count(run, feat, a == b)
                    cross[feat, a, b] += 1
                if a != b:
                    dev_l.append(row)

    write(OUT / "abweichungen_stellen.csv", COLS[:-2] + ["log_aufrufe_bewerter", "einordnung"], dev_s)
    write(OUT / "abweichungen_logs.csv", COLS, dev_l)
    write(OUT / "abweichungen_logs_nicht_verlangt.csv", COLS, dev_opt)
    write(OUT / "logs_nur_auf_einer_seite.csv",
          ["lauf", "zeile", "nur_bei", "klasse", "soll_stelle", "art_bewerter", "text", "notiz", "einordnung"], one_side)
    write(OUT / "rumpf_hilfsmethode.csv",
          ["lauf", "zeile", "auch_beim_bewerter", "klasse_hand", "klasse_bewerter", "text", "notiz"], body)

    order = ["Zeichen der Stelle", "Mängel der Stelle", "Soll-Stelle", "Klasse"]
    for f in [*FIELDS, "Felder gesamt"]:
        order += [f"{f} (alle)", f"{f} (verlangt)"]
    order += ["verbotene Daten", "Zeileninjektion", "V17b"]
    rows = []
    for run in [*runs, "alle"]:
        for feat in order:
            n, k = agree[run, feat]
            rows.append([run, feat, n, k, f"{k / n:.4f}" if n else ""])
    write(OUT / "uebereinstimmung.csv", ["lauf", "merkmal", "verglichen", "gleich", "anteil_gleich"], rows)
    write_report(runs, order, agree, dev_s, dev_l, dev_opt, one_side, body, only_tool_helper, cross, crossfield)


def write_report(runs, order, agree, dev_s, dev_l, dev_opt, one_side, body, helper, cross, crossfield):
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
    L.append("")
    (OUT / "bericht.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
