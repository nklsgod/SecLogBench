import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from runner import extract_code, diff_stats  # noqa: E402

JAVA = "package a;\n\npublic class A {\n    int x = 1;\n}"


def test_ein_block():
    ex = extract_code(f"```java\n{JAVA}\n```\n")
    assert ex.ok and ex.reason == "ok"
    assert ex.code == JAVA + "\n"
    assert not ex.text_outside_block


def test_ein_block_ohne_sprache_mit_text_aussen():
    ex = extract_code(f"Hier die Datei:\n\n```\n{JAVA}\n```\nFertig.")
    assert ex.ok
    assert ex.code == JAVA + "\n"
    assert ex.text_outside_block


def test_kein_block():
    ex = extract_code(JAVA)
    assert not ex.ok and ex.reason == "no_block" and ex.code is None


def test_mehrere_bloecke():
    ex = extract_code(f"```java\n{JAVA}\n```\n\n```java\n{JAVA}\n```\n")
    assert not ex.ok and ex.reason == "multiple_blocks" and ex.blocks_complete == 2


def test_abgeschnitten():
    ex = extract_code(f"```java\n{JAVA[:20]}")
    assert not ex.ok and ex.reason == "unclosed_block" and ex.code is None


def test_backticks_im_code_sind_kein_ende():
    code = 'String s = "```";\nint y;'
    ex = extract_code(f"```java\n{code}\n```")
    assert ex.ok and ex.code == code + "\n"


def test_diff_zaehlt_log_aufrufe():
    patch = "--- a/X.java\n+++ b/X.java\n@@\n+    log.info(\"x\");\n+    int y;\n-    int z;\n"
    s = diff_stats(patch)
    assert s == {"diff_lines_added": 2, "diff_lines_removed": 1, "added_log_call_lines_naive": 1}
