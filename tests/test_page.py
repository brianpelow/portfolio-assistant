"""Checks on the published page. Run in CI on every change."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "index.html"
TEXT = PAGE.read_text(encoding="utf-8")


def _script() -> str:
    return TEXT[TEXT.rindex("<script>") + len("<script>") : TEXT.rindex("</script>")]


def test_page_is_pure_ascii() -> None:
    """Non-ASCII literals have corrupted this file before; entities cannot."""
    assert not sorted({c for c in TEXT if ord(c) > 127})


def test_page_structure() -> None:
    for tag in ("<!DOCTYPE html>", "<html", "</html>", "<script", "</script>"):
        assert tag in TEXT
    assert TEXT.count("<script") == TEXT.count("</script>")


def test_script_parses() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    subprocess.run(
        [node, "-e", "new Function(require('fs').readFileSync(0, 'utf8'))"],
        input=_script(),
        text=True,
        check=True,
    )


def test_no_credentials_in_the_page() -> None:
    for pattern in (r"sk-[A-Za-z0-9-]{16,}", r"AKIA[0-9A-Z]{16}", r"ghp_[A-Za-z0-9]{20,}",
                    r"Bearer [A-Za-z0-9._-]{20,}"):
        assert not re.search(pattern, TEXT), pattern


def test_the_only_network_call_is_the_proxy() -> None:
    """Model calls go through the Worker proxy, which holds the key (ADR 0001)."""
    script = _script()
    targets = set(re.findall(r"fetch\(\s*([A-Za-z_][A-Za-z0-9_]*)", script))
    assert targets and targets <= {"PROXY", "PROXY_URL"}, targets
    urls = re.findall(r"(?:PROXY|PROXY_URL)\s*=\s*['\"]([^'\"]+)['\"]", script)
    assert urls and all(u.startswith("https://") and u.endswith(".workers.dev") for u in urls)


def test_generated_region_is_marked() -> None:
    assert TEXT.count("=== GENERATED: LIVE PORTFOLIO FACTS ===") == 1
    assert TEXT.count("=== END GENERATED ===") == 1


def _build_kb():
    import importlib.util

    spec = importlib.util.spec_from_file_location("build_kb", ROOT / "scripts" / "build_kb.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_generated_text_cannot_break_the_template_literal() -> None:
    kb = _build_kb()
    out = kb.ascii_safe("a `tick`, ${x}, caf\u00e9 \u2014 done")
    assert "`" not in out and "${" not in out
    assert all(ord(c) < 128 for c in out)


def test_state_parsing() -> None:
    kb = _build_kb()
    md = (
        "| Public repos | 44 |\n| Scheduled agents | 30 |\n\n## Repository catalog\n\n"
        "### Meta\n\n| Repo | Grade | Score | Findings |\n|---|---|---|---|\n"
        "| brianpelow * | A | 95 | 3 |\n"
    )
    summary, catalog = kb.parse_state(md)
    assert summary["Public repos"] == "44"
    assert catalog == [("Meta", [("brianpelow", "A", "95")])]


def test_failed_source_leaves_the_page_untouched(monkeypatch, tmp_path) -> None:
    kb = _build_kb()
    page = tmp_path / "index.html"
    page.write_text(TEXT, encoding="utf-8")
    monkeypatch.setattr(kb, "INDEX", page)

    def down(url, token=""):
        raise OSError("source unavailable")

    monkeypatch.setattr(kb, "fetch", down)
    assert kb.main() == 1
    assert page.read_text(encoding="utf-8") == TEXT
