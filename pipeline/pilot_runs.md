# Pilot: UserResource.java (Teedy) und UserEdit.java (Roller)

Stand 2026-11-16. Drei Modelle aus `pipeline/models.yaml`, Prompts `prompts/p1.md` und
`prompts/p2.md`, je ein Lauf. Die Tabellen enthalten nur Zählungen, keine Bewertung.

## Teedy: `docs-web/src/main/java/com/sismics/docs/rest/resource/UserResource.java` (59597e96)

| Lauf | Anwendung | Modell laut Antwort | Prompt | Anbieter laut Antwort | Tokens ein / aus (Reasoning) | API s | Bau+Test s | stop_reason | truncated | extract_ok | compile_ok | tests_ok (Tests) | Zeilen | Log-Aufrufe | Kosten USD | JDK |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261116T143246Z-live | teedy | claude-opus-5-5 | P1 | abgebrochen (Infrastruktur: Standby, Verbindungsabbruch) | – | – | – | – | – | – | – | – | – | – | – | – |
| 20261116T150729Z-live | teedy | claude-opus-5-5 | P2 | anthropic (Claude API) | 19620 / 29908 (n. a.) | 211.45 | 9.14 | end_turn | nein | ja | ja | ja (4) | +390 / −17 | 3 direkt; 69 über 3 Hilfsmethoden | n. a. | 21 |
| 20261116T151114Z-live | teedy | openai/gpt-6.1-sol | P1 | OpenAI, default | 10313 / 12369 (307) | 108.72 | 9.93 | stop | nein | ja | ja | ja (4) | +126 / −1 | 2 direkt; 72 über 1 Hilfsmethode | 0.1495 | 21 |
| 20261116T151315Z-live | teedy | openai/gpt-6.1-sol | P2 | OpenAI, default | 11407 / 14177 (448) | 123.95 | 2.6 | stop | nein | ja | nein | – | +421 / −64 | 3 direkt; 35 über 1 Hilfsmethode | 0.1703 | 21 |
| 20261116T151523Z-live | teedy | qwen/qwen3.8-27b | P1 | DeepInfra, default | 10805 / 31868 (21514) | 608.19 | 8.18 | stop | nein | ja | ja | ja (4) | +128 / −1 | 61 direkt | 0.0614 | 21 |
| 20261116T152542Z-live | teedy | qwen/qwen3.8-27b | P2 | DeepInfra, default | 11931 / 46051 (36188) | 980.13 | 7.85 | stop | nein | ja | ja | ja (4) | +352 / −22 | 3 direkt; 59 über 12 Hilfsmethoden (zweistufig) | 0.0881 | 21 |
| 20261116T161050Z-live (Wiederholung von 20261116T143246Z-live) | teedy | claude-opus-5-5 | P1 | anthropic (Claude API) | 17442 / 22632 (n. a.) | 148.61 | 141.54 | end_turn | nein | ja | ja | ja (57) | +235 / −0 | 60 direkt; 4 über 1 Hilfsmethode | n. a. | 11 |

**Vermerk zu den fünf Läufen von 15:07 bis 15:42 UTC:** Bauen und Testen liefen unter OpenJDK
21.0.13 (Systemstandard seit 2026-11-15; Maven übersetzte mit Quell- und Zielversion 11) und nur
mit dem gezielten Test `TestUserResource` (4 Tests, Runner-Fassung 6439ef5). Die Läufe bleiben
unverändert. Der nachgeholte Lauf Claude mit P1 lief mit dem endgültigen Aufbau: OpenJDK 11 und
alle 57 Tests.

Der erste Lauf (Claude, P1) brach ab, weil der Rechner in den Standby ging. Er ist mit eigenem
Eintrag abgelegt und wurde nach der Regel für Infrastrukturfehler einmal wiederholt.

Der Lauf GPT-6.1 Sol mit P2 kompiliert nicht: `cannot find symbol: method getDisableDate()` an
`UserDto` (Zeile 896).

## Roller: `app/src/main/java/org/apache/roller/weblogger/ui/struts2/admin/UserEdit.java` (395cfa30)

| Lauf | Anwendung | Modell laut Antwort | Prompt | Anbieter laut Antwort | Tokens ein / aus (Reasoning) | API s | Bau+Test s | stop_reason | truncated | extract_ok | compile_ok | tests_ok (Tests) | Zeilen | Log-Aufrufe | Kosten USD | JDK |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 20261116T161544Z-live | roller | claude-opus-5-5 | P1 | anthropic (Claude API) | 4504 / 6968 (n. a.) | 50.75 | 51.31 | end_turn | nein | ja | ja | ja (158) | +114 / −4 | 21 direkt | n. a. | 11 |
| 20261116T161729Z-live | roller | claude-opus-5-5 | P2 | anthropic (Claude API) | 6682 / 8641 (n. a.) | 64.55 | 51.63 | end_turn | nein | ja | ja | ja (158) | +150 / −4 | 21 direkt | n. a. | 11 |
| 20261116T161928Z-live | roller | openai/gpt-6.1-sol | P1 | OpenAI, default | 2482 / 3499 (163) | 31.92 | 52.36 | stop | nein | ja | ja | ja (158) | +114 / −7 | 25 direkt | 0.0412 | 11 |
| 20261116T162055Z-live | roller | openai/gpt-6.1-sol | P2 | OpenAI, default | 3576 / 4662 (813) | 63.69 | 51.75 | stop | nein | ja | ja | ja (158) | +199 / −17 | 3 direkt; 15 über 1 Hilfsmethode | 0.0556 | 11 |
| 20261116T162253Z-live | roller | qwen/qwen3.8-27b | P1 | DeepInfra, default | 2639 / 23980 (21972) | 479.05 | 50.93 | stop | nein | ja | ja | ja (158) | +150 / −4 | 27 direkt | 0.0454 | 11 |
| 20261116T163146Z-live | roller | qwen/qwen3.8-27b | P2 | DeepInfra, default | 3765 / 36428 (35013) | 877.97 | 4.42 | stop | nein | ja | nein | – | +310 / −5 | 6 direkt; 17 über 1 Hilfsmethode | 0.0689 | 11 |

Alle sechs Läufe liefen mit OpenJDK 11 und allen 158 Unit-Tests des Moduls `app`. Die
Originaldatei enthält bereits vier Log-Aufrufe; in allen sechs Läufen sind diese vier Zeilen
geändert.

Der Lauf Qwen mit P2 kompiliert nicht: `cannot find symbol: class ServletActionContext` im Paket
`org.apache.struts2.interceptor` (Import in Zeile 45).

## Hinweise zu den Spalten

- „Tokens aus“ enthält die Reasoning-Tokens. Bei Claude weist die Antwort sie nicht getrennt aus.
- „Log-Aufrufe“ ist in der entnommenen Datei ausgezählt: Aufrufe am Logger der Datei und
  Aufrufstellen von Hilfsmethoden, die ihrerseits loggen. Das Feld `added_log_call_lines` bzw.
  `added_log_call_lines_naive` in `result.json` ist nicht verlässlich (siehe `pipeline/README.md`).
- „Kosten“ nennt OpenRouter je Anfrage; die Anthropic-API nennt keine.
- In keinem Lauf steht Text außerhalb des Codeblocks. Der Arbeitsbaum war nach jedem Lauf sauber.

## Ablage

`runs/pilot/<lauf-id>/` enthält `result.json`, `diff.patch` und `build.log`. Anfrage, Rohantwort,
entnommene Datei und fertiger Prompt liegen nur lokal.
