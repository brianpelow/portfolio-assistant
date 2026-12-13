"""Rebuild the assistant's live facts from the portfolio's own sources.

Replaces the text between the GENERATED markers inside SYSTEM_PROMPT in
index.html. Everything in that region comes from a live source, fetched at
build time:

- Counts, audit grades and categories: STATE.md, which code-compliance-auditor
  regenerates nightly from the GitHub API.
- Repo descriptions: the GitHub API.
- The strategy series: each document's title, version line, section headings
  and word count, read from the document itself.

Run nightly by .github/workflows/build-kb.yml. Standard library only.
If any source cannot be read, the script exits non-zero and changes nothing:
yesterday's facts stay in place rather than being replaced by a partial set.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ORG = "brianpelow"
ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
START = "=== GENERATED: LIVE PORTFOLIO FACTS ==="
END = "=== END GENERATED ==="

STATE_URL = f"https://raw.githubusercontent.com/{ORG}/code-compliance-auditor/main/STATE.md"
STRATEGY = [
    ("integrated-strategy", "STRATEGY.md", "entry point"),
    ("platform-engineering-thesis", "THESIS.md", "the platform argument"),
    ("engineering-operating-model", "OPERATING-MODEL.md", "the organization"),
    ("ai-governance-framework", "AI-GOVERNANCE.md", "governance and replay"),
]
SKIP_HEADINGS = ("read the full work", "changes in version", "related", "references")


def fetch(url: str, token: str = "") -> str:
    headers = {"User-Agent": f"{ORG}-portfolio-assistant-kb"}
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode("utf-8")


def ascii_safe(text: str) -> str:
    """Pure ASCII, and safe inside a JavaScript template literal."""
    replacements = {
        "—": " - ", "–": "-", "‘": "'", "’": "'", "“": '"',
        "”": '"', "…": "...", "·": "-", "&middot;": "-", "&mdash;": " - ",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = text.encode("ascii", "ignore").decode("ascii")
    return text.replace("\\", "\\\\").replace("`", "'").replace("${", "$ {")


def parse_state(md: str) -> tuple[dict[str, str], list[tuple[str, list[tuple[str, str, str]]]]]:
    summary = dict(re.findall(r"^\| ([A-Za-z ]+?) \| ([^|]+?) \|$", md, flags=re.M))
    catalog: list[tuple[str, list[tuple[str, str, str]]]] = []
    section = md.split("## Repository catalog", 1)[-1]
    for block in re.split(r"^### ", section, flags=re.M)[1:]:
        name, _, body = block.partition("\n")
        rows = re.findall(r"^\| ([^|*]+?)(?: \*)? \| ([A-F]) \| (\d+) \|", body, flags=re.M)
        if rows:
            catalog.append((name.strip(), [(r.strip(), g, s) for r, g, s in rows]))
    return summary, catalog


def strategy_line(index: int, repo: str, path: str, role: str) -> str:
    text = fetch(f"https://raw.githubusercontent.com/{ORG}/{repo}/main/{path}")
    title = re.search(r"^# (.+)$", text, flags=re.M)
    version = re.search(r"Version ([\d.]+) &middot; ([A-Z][a-z]+ \d{4})", text)
    body = text.split("## Changes in Version", 1)[0]
    words = len(re.findall(r"[A-Za-z0-9']+", re.sub(r"[#*_\[\]()>|-]", " ", body)))
    heads = [
        h.strip()
        for h in re.findall(r"^## (.+)$", text, flags=re.M)
        if not h.lower().startswith(SKIP_HEADINGS)
    ]
    ver = f"Version {version.group(1)}, {version.group(2)}" if version else "version not stated"
    return (
        f'{index}. {repo} ({role}): "{title.group(1) if title else path}". {ver}, '
        f"about {round(words, -2):,} words. Its argument, in its section headings: "
        + "; ".join(heads)
        + "."
    )


def build(token: str) -> str:
    summary, catalog = parse_state(fetch(STATE_URL))
    repos = json.loads(fetch(f"https://api.github.com/users/{ORG}/repos?per_page=100&type=owner", token))
    desc = {
        r["name"]: (r.get("description") or "").strip()
        + (" (a fork of another project)" if r.get("fork") else "")
        for r in repos
        if not r.get("archived")
    }

    today = datetime.now(UTC).strftime("%Y-%m-%d")
    lines = [
        START,
        f"Rebuilt {today} from the GitHub API, STATE.md in code-compliance-auditor, and the strategy documents themselves. "
        "These facts are current; where anything below disagrees, these win.",
        "",
        "PORTFOLIO: "
        + "; ".join(
            f"{k}: {summary[k]}"
            for k in ("Public repos", "Scheduled agents", "Audit average", "Grade distribution")
            if k in summary
        )
        + ". Not every repo has a scheduled agent; only the count above does.",
        "",
        "STRATEGY SERIES (read in this order; each keeps its earlier version under versions/):",
    ]
    lines += [strategy_line(i, *entry) for i, entry in enumerate(STRATEGY, start=1)]
    lines += ["", "REPO CATALOG (repo: description [audit grade and score from STATE.md]):"]
    listed = set()
    for category, rows in catalog:
        lines.append(f"{category}:")
        for repo, grade, score in rows:
            listed.add(repo)
            lines.append(f"- {repo}: {desc.get(repo) or 'no description'} [{grade} {score}]")
    extra = sorted(set(desc) - listed, key=str.lower)
    if extra:
        lines.append("Not yet categorized:")
        lines += [f"- {repo}: {desc[repo] or 'no description'}" for repo in extra]
    lines.append(END)
    return ascii_safe("\n".join(lines))


def main() -> int:
    html = INDEX.read_text(encoding="utf-8")
    if START not in html or END not in html:
        print("::error::GENERATED markers not found in index.html")
        return 1
    try:
        block = build(os.environ.get("GITHUB_TOKEN", ""))
    except Exception as exc:  # noqa: BLE001 - any failure leaves the file untouched
        print(f"::error::Knowledge base not rebuilt: {exc}")
        return 1
    head, rest = html.split(START, 1)
    _, tail = rest.split(END, 1)
    updated = head + block + tail
    INDEX.write_text(updated, encoding="utf-8")
    print(f"Knowledge base rebuilt: {len(block)} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
