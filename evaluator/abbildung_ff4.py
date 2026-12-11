#!/usr/bin/env python3
"""Abbildung zu FF4: wirksame Stellenabdeckung je Anwendung, Modell und Prompt.

Liest eval/study_v3/tabellen/d45/ff4_ergaenzend.csv (Abdeckung in der Zählung
nicht_kompilierend_0, kompilierende Läufe, Läufe) und ff4_modelle.csv (dieselbe
Abdeckung je Anwendung und Prompt) und prüft beide gegeneinander. Die Differenz
P2 − P1 je Anwendung und Modell wird mit differenz_pp aus ff4_p2_p1.csv
abgeglichen; bei einer Abweichung bricht das Skript ab.

Schreibt nach eval/study_v3/tabellen/d45/:
    abb_ff4_abdeckung.pdf   Vektor, Schriften eingebettet (pdf.fonttype 42)
    abb_ff4_abdeckung.png   Vorschau mit 200 dpi

    python evaluator/abbildung_ff4.py [--schrift PFAD]

Schrift: Latin Modern Roman wie im LaTeX-Text. Gesucht wird lmroman10-regular.otf
(Pfad über --schrift, die Umgebungsvariable LMROMAN_OTF oder in üblichen
TeX-Verzeichnissen). Die OpenType-Schrift (CFF) wird für die Einbettung als
TrueType in ein temporäres Verzeichnis umgewandelt. Ohne Latin Modern wird
eine vorhandene Serifenschrift verwendet und eine Warnung ausgegeben.
Benötigt matplotlib (siehe requirements.txt).
"""

from __future__ import annotations

import argparse
import csv
import glob
import os
import sys
import tempfile
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import font_manager  # noqa: E402
from matplotlib import pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

WURZEL = Path(__file__).resolve().parent.parent
D45 = WURZEL / "eval" / "study_v3" / "tabellen" / "d45"
ERGAENZEND = D45 / "ff4_ergaenzend.csv"
MODELLE = D45 / "ff4_modelle.csv"
P2_P1 = D45 / "ff4_p2_p1.csv"
AUSGABE_PDF = D45 / "abb_ff4_abdeckung.pdf"
AUSGABE_PNG = D45 / "abb_ff4_abdeckung.png"

ANWENDUNGEN = [("roller", "Roller"), ("teedy", "Teedy")]
MODELL_NAMEN = [
    ("claude-opus-5-5", "Claude Opus 5.5"),
    ("gpt-6.1-sol", "GPT-6.1-sol"),
    ("qwen3.8-27b", "Qwen3.8-27B"),
]
PROMPTS = ["p1", "p2"]

FARBE_P1 = "#C9D3E0"
FARBE_P2 = "#1F3A5F"
TEXT_DUNKEL = "#1A1A1A"
TEXT_HELL = "#FFFFFF"
HILFSLINIE = "#E3E3E3"
ACHSE = "#4D4D4D"

CM = 1 / 2.54
GROESSE = (15.5 * CM, 6.5 * CM)
SCHRIFTGRAD = 8

SCHRIFT_SUCHPFADE = [
    "/usr/share/texmf/fonts/opentype/public/lm/lmroman10-regular.otf",
    "/usr/share/texlive/texmf-dist/fonts/opentype/public/lm/lmroman10-regular.otf",
    "/usr/local/texlive/*/texmf-dist/fonts/opentype/public/lm/lmroman10-regular.otf",
    "/Library/TeX/Root/texmf-dist/fonts/opentype/public/lm/lmroman10-regular.otf",
    "C:/Program Files/MiKTeX/fonts/opentype/public/lm/lmroman10-regular.otf",
    "/mnt/c/Program Files/MiKTeX/fonts/opentype/public/lm/lmroman10-regular.otf",
    os.path.expanduser("~/AppData/Local/Programs/MiKTeX/fonts/opentype/public/lm/lmroman10-regular.otf"),
]


def abbruch(meldung: str) -> None:
    print(f"Fehler: {meldung}", file=sys.stderr)
    sys.exit(1)


def lies_csv(pfad: Path) -> list[dict[str, str]]:
    if not pfad.is_file():
        abbruch(f"Eingabe fehlt: {pfad}")
    with pfad.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def runde(wert: float, stellen: int = 1) -> Decimal:
    """Kaufmännisch runden (nicht auf die gerade Ziffer)."""
    return Decimal(repr(wert)).quantize(Decimal(1).scaleb(-stellen), rounding=ROUND_HALF_UP)


def zahl(wert: float, vorzeichen: bool = False) -> str:
    """Eine Nachkommastelle, Dezimalkomma, echtes Minuszeichen."""
    d = runde(wert)
    text = f"{abs(d):.1f}".replace(".", ",")
    if d < 0:
        return "\u2212" + text
    if vorzeichen:
        return ("+" if d > 0 else "\u00b1") + text
    return text


def lade_daten() -> tuple[dict, dict]:
    werte: dict[tuple[str, str, str], dict] = {}
    for z in lies_csv(ERGAENZEND):
        werte[(z["anwendung"], z["modell"], z["prompt"])] = {
            "abdeckung": float(z["abdeckung_nicht_kompilierend_0"]) * 100,
            "kompiliert": int(z["kompiliert"]),
            "laeufe": int(z["laeufe"]),
        }
    for anw, _ in ANWENDUNGEN:
        for mod, _ in MODELL_NAMEN:
            for pr in PROMPTS:
                if (anw, mod, pr) not in werte:
                    abbruch(f"Zelle fehlt in {ERGAENZEND.name}: {anw}, {mod}, {pr}")

    # Abgleich mit ff4_modelle.csv
    for z in lies_csv(MODELLE):
        for mod, _ in MODELL_NAMEN:
            spalte = f"abdeckung_{mod}"
            if spalte not in z:
                abbruch(f"Spalte {spalte} fehlt in {MODELLE.name}")
            schluessel = (z["anwendung"], mod, z["prompt"])
            if schluessel not in werte:
                continue
            a = float(z[spalte]) * 100
            b = werte[schluessel]["abdeckung"]
            if abs(a - b) > 1e-6:
                abbruch(f"Abdeckung {schluessel} weicht ab: {MODELLE.name} {a:.2f}, {ERGAENZEND.name} {b:.2f}")

    # Differenzen gegen ff4_p2_p1.csv
    soll = {(z["anwendung"], z["modell"]): float(z["differenz_pp"]) for z in lies_csv(P2_P1)}
    differenzen: dict[tuple[str, str], float] = {}
    for anw, _ in ANWENDUNGEN:
        for mod, _ in MODELL_NAMEN:
            d = werte[(anw, mod, "p2")]["abdeckung"] - werte[(anw, mod, "p1")]["abdeckung"]
            if (anw, mod) not in soll:
                abbruch(f"Differenz fehlt in {P2_P1.name}: {anw}, {mod}")
            if runde(d, 2) != runde(soll[(anw, mod)], 2) or runde(d) != runde(soll[(anw, mod)]):
                abbruch(f"Differenz {anw}, {mod}: berechnet {d:.2f}, {P2_P1.name} {soll[(anw, mod)]:.2f}")
            differenzen[(anw, mod)] = d
    return werte, differenzen


def otf_als_ttf(otf: Path, ziel: Path) -> Path:
    """Wandelt eine OpenType-Schrift mit CFF-Umrissen in TrueType um."""
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont, newTable

    font = TTFont(str(otf))
    if "CFF " not in font:
        return otf
    glyphenordnung = font.getGlyphOrder()
    glyphensatz = font.getGlyphSet()
    glyf = newTable("glyf")
    glyf.glyphOrder = glyphenordnung
    glyf.glyphs = {}
    for name in glyphenordnung:
        stift = TTGlyphPen(glyphensatz)
        glyphensatz[name].draw(Cu2QuPen(stift, max_err=1.0, reverse_direction=True))
        glyf[name] = stift.glyph()
    font["glyf"] = glyf
    font["loca"] = newTable("loca")
    maxp = font["maxp"]
    maxp.tableVersion = 0x00010000
    for feld in ("maxZones", "maxTwilightPoints", "maxStorage", "maxFunctionDefs",
                 "maxInstructionDefs", "maxStackElements", "maxSizeOfInstructions",
                 "maxComponentElements"):
        setattr(maxp, feld, 0)
    maxp.maxZones = 1
    maxp.maxComponentDepth = 0
    font["head"].glyphDataFormat = 0
    font["post"].formatType = 2.0
    font["post"].extraNames = []
    font["post"].mapping = {}
    del font["CFF "]
    if "VORG" in font:
        del font["VORG"]
    font.sfntVersion = "\x00\x01\x00\x00"
    font.save(str(ziel))
    return ziel


def richte_schrift_ein(schrift_arg: str | None, temp: Path) -> str:
    kandidaten: list[str] = []
    if schrift_arg:
        kandidaten.append(schrift_arg)
    if os.environ.get("LMROMAN_OTF"):
        kandidaten.append(os.environ["LMROMAN_OTF"])
    for muster in SCHRIFT_SUCHPFADE:
        kandidaten.extend(sorted(glob.glob(muster)))
    for k in kandidaten:
        pfad = Path(k)
        if pfad.is_file():
            ttf = otf_als_ttf(pfad, temp / "lmroman10-regular.ttf")
            font_manager.fontManager.addfont(str(ttf))
            return font_manager.FontProperties(fname=str(ttf)).get_name()
    if schrift_arg:
        abbruch(f"Schrift nicht gefunden: {schrift_arg}")
    print("Warnung: Latin Modern nicht gefunden, verwende eine andere Serifenschrift.", file=sys.stderr)
    return "serif"


def zeichne(werte: dict, differenzen: dict, schrift: str) -> None:
    plt.rcParams.update({
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": schrift,
        "font.size": SCHRIFTGRAD,
        "axes.unicode_minus": True,
        "axes.edgecolor": ACHSE,
        "axes.linewidth": 0.6,
        "xtick.color": ACHSE,
        "ytick.color": ACHSE,
        "xtick.labelcolor": TEXT_DUNKEL,
        "ytick.labelcolor": TEXT_DUNKEL,
        "text.color": TEXT_DUNKEL,
        "svg.fonttype": "none",
    })

    fig, achsen = plt.subplots(1, 2, figsize=GROESSE, sharey=True)
    fig.subplots_adjust(left=0.075, right=0.995, bottom=0.2, top=0.86, wspace=0.08)

    breite = 0.36
    luecke = 0.04
    x_gruppen = [0, 1, 2]

    for ax, (anw, anw_name) in zip(achsen, ANWENDUNGEN):
        ax.set_ylim(0, 100)
        ax.set_xlim(-0.55, 2.55)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.yaxis.grid(True, color=HILFSLINIE, linewidth=0.5)
        ax.xaxis.grid(False)
        ax.set_axisbelow(True)
        for seite in ("top", "right"):
            ax.spines[seite].set_visible(False)
        ax.tick_params(axis="x", length=0, pad=4)
        ax.tick_params(axis="y", length=2.5, width=0.6, pad=2)
        ax.set_title(anw_name, loc="left", fontsize=SCHRIFTGRAD + 1, pad=10)

        beschriftungen = []
        for x, (mod, mod_name) in zip(x_gruppen, MODELL_NAMEN):
            for i, (pr, farbe, textfarbe) in enumerate(
                [("p1", FARBE_P1, TEXT_DUNKEL), ("p2", FARBE_P2, TEXT_HELL)]
            ):
                w = werte[(anw, mod, pr)]
                xb = x + (i - 0.5) * (breite + luecke)
                ax.bar(xb, w["abdeckung"], width=breite, color=farbe, linewidth=0)
                ax.text(xb, w["abdeckung"] + 1.5, zahl(w["abdeckung"]),
                        ha="center", va="bottom", fontsize=SCHRIFTGRAD)
                ax.text(xb, 2.5, f"{w['kompiliert']}/{w['laeufe']}",
                        ha="center", va="bottom", fontsize=SCHRIFTGRAD - 1, color=textfarbe)
            beschriftungen.append(f"{mod_name}\n\u0394 {zahl(differenzen[(anw, mod)], vorzeichen=True)}")
        ax.set_xticks(x_gruppen)
        ax.set_xticklabels(beschriftungen, linespacing=1.5)

    achsen[0].set_ylabel("Abdeckung (%)", labelpad=4)
    achsen[1].tick_params(axis="y", labelleft=False, length=0)
    achsen[1].spines["left"].set_visible(False)

    legende = [Patch(facecolor=FARBE_P1, edgecolor="none", label="P1"),
               Patch(facecolor=FARBE_P2, edgecolor="none", label="P2")]
    fig.legend(handles=legende, loc="upper right", bbox_to_anchor=(0.995, 1.0), ncol=2,
               frameon=False, fontsize=SCHRIFTGRAD, handlelength=0.9, handleheight=0.9,
               handletextpad=0.4, columnspacing=1.2, borderaxespad=0.2)

    fig.savefig(AUSGABE_PDF, metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(AUSGABE_PNG, dpi=200)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--schrift", help="Pfad zu lmroman10-regular.otf")
    args = parser.parse_args()
    werte, differenzen = lade_daten()
    with tempfile.TemporaryDirectory() as temp:
        schrift = richte_schrift_ein(args.schrift, Path(temp))
        zeichne(werte, differenzen, schrift)
    print(f"geschrieben: {AUSGABE_PDF.relative_to(WURZEL)}")
    print(f"geschrieben: {AUSGABE_PNG.relative_to(WURZEL)}")


if __name__ == "__main__":
    main()
