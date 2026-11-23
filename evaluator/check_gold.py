#!/usr/bin/env python3
"""Abgleich des Bewerters mit dem Handabgleich der PoC-Läufe (D30 (9)).

    python evaluator/check_gold.py

Liest eval/gold/poc_teedy_userresource.csv und ..._summen.csv, vergleicht sie
mit eval/<lauf>/sites.csv und summary.json und schreibt eval/gold/abgleich.md.
Der Prüfstein wird nicht verändert.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUM_FIELDS = [
    ("T", "T", lambda s: s["stellen"]["T"]),
    ("T_stern", "T*", lambda s: s["stellen"]["T*"]),
    ("kein_log", "-", lambda s: s["stellen"]["-"]),
    ("log_aufrufe_gesamt", "Log-Aufrufe", lambda s: s["log_aufrufe"]["gesamt"]),
    ("ohne_soll_stelle", "ohne Soll-Stelle", lambda s: s["log_aufrufe"]["ohne_soll_stelle"]),
    ("klasse_T", "Klasse T", lambda s: s["log_aufrufe"]["klasse_T"]),
    ("klasse_D", "Klasse D", lambda s: s["log_aufrufe"]["klasse_D"]),
]


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def reason(row: dict) -> str:
    """Grund aus Sicht des Programms für das gefundene Zeichen."""
    z = row["zeichen"]
    if z == "-":
        return "kein Log-Aufruf, der die Regeln für diese Stelle erfüllt"
    if z == "nicht_zugeordnet":
        return "Stelle in der Ausgabe nicht wiedergefunden: " + row["hinweis"]
    if z == "mehrdeutig":
        return "Zuordnung nach symbols nicht entscheidbar (Zeilen " + row["mehrdeutige_aufrufe"] + ")"
    parts = ["Log-Aufrufe " + row["log_aufrufe"]]
    if row["mangel"]:
        parts.append("Mangel " + row["mangel"])
    if row["marken"]:
        parts.append("Marken " + row["marken"])
    if row["bedingung"]:
        parts.append("Bedingung " + row["bedingung"])
    return "; ".join(parts)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Abgleich mit dem Handabgleich der PoC-Läufe")
    ap.add_argument("--eval", default=str(ROOT / "eval"))
    args = ap.parse_args(argv)
    ev = Path(args.eval)
    gold = read_csv(ev / "gold" / "poc_teedy_userresource.csv")
    sums = read_csv(ev / "gold" / "poc_teedy_userresource_summen.csv")

    out = ["# Abgleich Bewerter gegen Handabgleich (PoC, Teedy UserResource)", ""]
    out.append("Erzeugt von `evaluator/check_gold.py`. Der Prüfstein in `eval/gold/` bleibt unverändert.")
    out.append("")
    total_dev = 0
    sections = []
    overview = ["| Lauf | Übereinstimmung Zeichen | abweichende Stellen | nicht_zugeordnet | mehrdeutig |", "|---|---|---|---|---|"]
    for srow in sums:
        run = srow["run"]
        col = "run_" + run.rsplit("-", 1)[0]
        if col not in gold[0]:
            sys.exit(f"Spalte {col} fehlt im Prüfstein")
        sites_path = ev / run / "sites.csv"
        if not sites_path.exists():
            sys.exit(f"{sites_path} fehlt; zuerst evaluate.py lauf runs/poc/{run} ausführen")
        got = {r["site_id"]: r for r in read_csv(sites_path)}
        calls = read_csv(ev / run / "calls.csv")
        summary = json.loads((ev / run / "summary.json").read_text(encoding="utf-8"))

        dev = [(g, got.get(g["site_id"])) for g in gold if got.get(g["site_id"], {}).get("zeichen") != g[col]]
        total_dev += len(dev)
        nz = [r for r in got.values() if r["zeichen"] == "nicht_zugeordnet"]
        md = [r for r in got.values() if r["zeichen"] == "mehrdeutig" or r["mehrdeutige_aufrufe"]]
        overview.append(f"| {run} | {len(gold) - len(dev)} von {len(gold)} | {len(dev)} | {len(nz)} | {len(md)} |")

        sec = [f"## {run}", ""]
        sec.append("### Abweichende Stellen")
        sec.append("")
        if dev:
            sec += ["| site_id | erwartet | gefunden | Grund aus Sicht des Programms |", "|---|---|---|---|"]
            for g, r in dev:
                if r is None:
                    sec.append(f"| {g['site_id']} | {g[col]} | (fehlt) | Stelle nicht in sites.csv |")
                else:
                    sec.append(f"| {g['site_id']} | {g[col]} | {r['zeichen']} | {reason(r).replace('|', '/')} |")
        else:
            sec.append("Keine.")
        sec.append("")

        sec.append("### Summen")
        sec.append("")
        sec += ["| Größe | Hand | Bewerter | Differenz |", "|---|---|---|---|"]
        for fieldname, label, getter in SUM_FIELDS:
            hand, prog = int(srow[fieldname]), getter(summary)
            sec.append(f"| {label} | {hand} | {prog} | {prog - hand:+d} |" if prog != hand else f"| {label} | {hand} | {prog} | 0 |")
        sec.append("")

        earlier = [c for c in calls if "frueherer_zweig_vor" in c["hinweis"]]
        sec.append("### Log in einem früheren Zweig, der erst danach in den Abbruch läuft (D31 (2))")
        sec.append("")
        if earlier:
            sec.append(
                "Der Bewerter zählt diese Aufrufe als ohne Soll-Stelle. Zählt die Hand sie als Dublette, "
                "weichen Klasse D und ohne Soll-Stelle je Aufruf um 1 ab."
            )
            sec.append("")
            sec += ["| Zeile | Methode | Stufe | vor Soll-Stelle | Vorlage |", "|---|---|---|---|---|"]
            for c in earlier:
                site = ", ".join(h.split(":", 1)[1] for h in c["hinweis"].split(";") if h.startswith("frueherer_zweig_vor"))
                sec.append(f"| {c['zeile']} | {c['methode']} | {c['stufe']} | {site} | {c['vorlage'].replace('|', '/')} |")
        else:
            sec.append("Keine.")
        sec.append("")

        skipped = [c for c in calls if "weitere_aktion_davor" in c["hinweis"]]
        sec.append("### Log nach mehreren Aktionen, nur der letzten zugeordnet (D32 (3))")
        sec.append("")
        if skipped:
            sec.append(
                "Der Aufruf steht nach mehr als einer Aktion mit Soll-Stelle und zählt nur für die letzte davor. "
                "Ob er auch die übergangenen Stellen meint, ist von Hand zu prüfen."
            )
            sec.append("")
            sec += ["| Zeile | Methode | Stufe | zugeordnet | übergangene Stellen | Vorlage |", "|---|---|---|---|---|---|"]
            for c in skipped:
                site = ", ".join(
                    x for h in c["hinweis"].split(";") if h.startswith("weitere_aktion_davor")
                    for x in h.split(":", 1)[1].split("+")
                )
                sec.append(
                    f"| {c['zeile']} | {c['methode']} | {c['stufe']} | {c['soll_stellen'].replace(';', ', ')} | {site} | "
                    f"{c['vorlage'].replace('|', '/')} |"
                )
        else:
            sec.append("Keine.")
        sec.append("")

        shared = [r for r in got.values() if "zuordnung_ueber_symbols" in r["marken"]]
        sec.append("### Zuordnung nach symbols an einem geteilten Anker")
        sec.append("")
        if shared:
            sec.append(
                "Mehrere Soll-Stellen teilen sich die Anweisung; die Log-Aufrufe wurden über die symbols "
                "verteilt. Die Zuordnung ist von Hand zu prüfen."
            )
            sec.append("")
            sec += ["| site_id | Zeichen | Log-Aufrufe (Zeile:Stufe) | Bedingungen |", "|---|---|---|---|"]
            for r in shared:
                sec.append(f"| {r['site_id']} | {r['zeichen']} | {r['log_aufrufe']} | {r['bedingung'].replace('|', '/')} |")
        else:
            sec.append("Keine.")
        sec.append("")

        sec.append("### Stellen mit nicht_zugeordnet oder mehrdeutig")
        sec.append("")
        if nz or md:
            sec += ["| site_id | Zustand | Angabe |", "|---|---|---|"]
            for r in nz:
                sec.append(f"| {r['site_id']} | nicht_zugeordnet | {r['hinweis']} |")
            for r in md:
                sec.append(f"| {r['site_id']} | mehrdeutig | Zeilen {r['mehrdeutige_aufrufe']} |")
        else:
            sec.append("Keine.")
        sec.append("")
        sections += sec

    out += ["## Übersicht", ""] + overview + [""] + sections
    target = ev / "gold" / "abgleich.md"
    target.write_text("\n".join(out), encoding="utf-8", newline="\n")
    print(f"{target}: {total_dev} abweichende Stellen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
