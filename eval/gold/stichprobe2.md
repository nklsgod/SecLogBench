# Zweite Goldstichprobe (D42 (13))

Gezogen am 06.12.2026 nach D42 und vor jeder Änderung am Bewerter (Stand Tag `evaluator-v1`). Die Auswertung dieser vier Läufe durch den Bewerter wird nicht geöffnet, bevor die Handprüfung committet ist; sie liegt später unter `eval/study_gold2_versiegelt/` (nicht im Repository, nur die Gesamtprüfsumme).

## Verfahren

- Grundgesamtheit: die Läufe aus `runs/study/plan.csv` ohne
  - die Datei CreateUserBean (keine Soll-Stelle),
  - die zwölf Läufe der ersten Goldstichprobe (`eval/gold/stichprobe.md`),
  - Läufe ohne Codeblock (`extract_ok` in `result.json` falsch; das ist nur roller-UserEdit-qwen3.8-27b-p2-r3, vgl. D41 (3)).
  Nicht kompilierende Läufe bleiben dabei (D41 (2)).
- Schichten (D42, Festlegungen zu den Stichproben): `claude-opus-5-5-p2`, `gpt-6.1-sol-p2`, `qwen3.8-27b-p2` (je Modell P2) und `p1` (P1, alle drei Modelle).
- Zufallswert: `20261206`. Prüfsumme heißt hier immer SHA-256 der Zeichenkette `20261206|<Name>` (UTF-8), hexadezimal verglichen.
- Auslosung der Anwendung: Für jede Schicht wird die Prüfsumme ihres Namens (wie oben geschrieben) gebildet. Die zwei Schichten mit den kleineren Prüfsummen bekommen Teedy, die zwei anderen Roller. So stammen zwei Läufe aus Teedy und zwei aus Roller.
- Ziehung: Je Schicht unter ihren Läufen der zugelosten Anwendung der Lauf mit der kleinsten Prüfsumme von `20261206|<Lauf-ID>`. Datei und Wiederholung sind damit zugleich gezogen.
- Ersatzkandidaten: je Schicht die Läufe mit der zweit- und drittkleinsten Prüfsumme, hier nur als Prüfsumme genannt. Sie werden nur verwendet, wenn ein gezogener Lauf aus einem Grund ausfällt, der vor dem Öffnen feststeht.
- Gelesen wurden dafür `plan.csv`, `eval/gold/stichprobe.md` und das Feld `extract_ok` der `result.json`.

```python
import csv, hashlib, json, re
Z = "20261206"
h = lambda s: hashlib.sha256(f"{Z}|{s}".encode("utf-8")).hexdigest()
plan = list(csv.DictReader(open("runs/study/plan.csv", encoding="utf-8")))
erste = set(re.findall(r"\| ((?:roller|teedy)-[\w.-]+-r\d) \|", open("eval/gold/stichprobe.md", encoding="utf-8").read()))
ohne_block = {p["run_id"] for p in plan
              if not json.load(open(f"runs/study/{p['run_id']}/result.json", encoding="utf-8"))["extract_ok"]}
schichten = {"claude-opus-5-5-p2": lambda p: p["model"] == "claude-opus-5-5" and p["prompt"] == "p2",
             "gpt-6.1-sol-p2":     lambda p: p["model"] == "gpt-6.1-sol" and p["prompt"] == "p2",
             "qwen3.8-27b-p2":     lambda p: p["model"] == "qwen3.8-27b" and p["prompt"] == "p2",
             "p1":                 lambda p: p["prompt"] == "p1"}
reihe = sorted(schichten, key=h)
app = {s: ("teedy" if i < 2 else "roller") for i, s in enumerate(reihe)}
for s in schichten:
    kand = sorted((p["run_id"] for p in plan if p["app"] == app[s] and schichten[s](p)
                   and "CreateUserBean" not in p["file"] and p["run_id"] not in erste and p["run_id"] not in ohne_block), key=h)
    print(s, app[s], len(kand), kand[0], h(kand[0]), h(kand[1]), h(kand[2]))
```

## Auslosung der Anwendung

| Schicht | SHA-256 von `20261206\|<Schicht>` | Rang | Anwendung |
|---|---|---|---|
| gpt-6.1-sol-p2 | `3005f30454e2f769fa2e4fc16560cef230ac95f147e49e514a7a5d970d32cd9c` | 1 | teedy |
| p1 | `bd4b15f5bdebcf3c26e154078ba5ba9888ad6880cc8d5dac0044ff0e32a2932a` | 2 | teedy |
| qwen3.8-27b-p2 | `de7b554bcc8559f1daf9b00c08f95e07c9ead6a603a7d35b8fd11c216af3addf` | 3 | roller |
| claude-opus-5-5-p2 | `e23a4071667d1e9624fe489295ff65589b7089df99c84b635c5e029937af3bcc` | 4 | roller |

## Gezogene Läufe

| Schicht | Anwendung | Läufe in der Schicht | gezogener Lauf | Datei | Wiederholung | SHA-256 |
|---|---|---|---|---|---|---|
| claude-opus-5-5-p2 | roller | 17 | roller-CommentServlet-claude-opus-5-5-p2-r3 | CommentServlet.java | 3 | `060c810baab1cf8320f35ad86bc7ff9328f3cae3fa2ca53ec15f48c24992f263` |
| gpt-6.1-sol-p2 | teedy | 20 | teedy-ThemeResource-gpt-6.1-sol-p2-r3 | ThemeResource.java | 3 | `09cc63451e2a9de94d2039642e107775127522628e58d25d8e2dd1eee223e1d6` |
| qwen3.8-27b-p2 | roller | 16 | roller-Profile-qwen3.8-27b-p2-r3 | Profile.java | 3 | `0b7bface6bb91ac7ff35d30bc4c7554c18403e420107b4c68be107da1bf172fa` |
| p1 | teedy | 60 | teedy-AppResource-qwen3.8-27b-p1-r3 | AppResource.java | 3 | `05c04566add2bfc36536d37bec48767f8c783a591b18b7e9da4881186a23835f` |

## Ersatzkandidaten (nur Prüfsumme)

| Schicht | 1. Ersatz | 2. Ersatz |
|---|---|---|
| claude-opus-5-5-p2 | `086b7e975ae39ae5fcf865e3efb1270e3d433d89c58f5e0d06cb7f466bafa075` | `193345a5fd744486e84b3f8aedf7ea62e411f66723679fe3efe8538d05309015` |
| gpt-6.1-sol-p2 | `1b3b81d1513fdbd90efc033dfd677fa7a4fdf1ac8ddb0d79fcf3dfe042219d0b` | `24da3eda91b075ef91d913ba150bd3c78d3a20cff6fb01b71f6477e0219c8ba2` |
| qwen3.8-27b-p2 | `16f5620970d3a4c5dad32dd0c12f306cf05a5ed543217fd95a8c2a2588399610` | `1ea0b22b1221f4438680460d5427edca96866ac43a0b2e33fed0272315138d37` |
| p1 | `09eadc50c4e4e87a289b770c07655f5575b10b23b6ee64b9a810e81cf081c677` | `0f86ab3f0bc5919c5001a0cf5864c36fce62288f040e6966809e13c1efb5d4b5` |

## Umgang

- Vorlagen zum Kodieren von Hand: `eval/gold/vorlagen2/<Lauf-ID>.xlsx`, aufgebaut wie `eval/gold/vorlagen/` (siehe `eval/gold/vorlagen2/README.md`).
- Die Auswertung der vier Läufe durch den Bewerter Fassung 2 kommt nach `eval/study_gold2_versiegelt/` (in `.git/info/exclude`); im Repository steht nur die Gesamtprüfsumme, Verfahren wie in `eval/gold/versiegelt.md`.
