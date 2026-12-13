# portfolio-assistant

> Ask questions about the brianpelow engineering portfolio: the repos, how they connect, and the strategy documents behind them.

**Live at**: https://brianpelow.github.io/portfolio-assistant

## How it works

A single HTML page on GitHub Pages. Questions go through a Cloudflare Worker proxy to a model on OpenRouter, so visitors need no key and the key never reaches the browser.

## Where its facts come from

The assistant answers from a system prompt in `index.html`. Its counts, grades, repo descriptions and strategy-document summaries are not written by hand. `scripts/build_kb.py` rebuilds that part every night (`.github/workflows/build-kb.yml`, after the portfolio audit runs) from:

- `STATE.md` in [code-compliance-auditor](https://github.com/brianpelow/code-compliance-auditor), for repo and agent counts, audit grades and categories
- the GitHub API, for repo descriptions
- the four strategy documents themselves, for each one's title, version, length and section headings

If any source cannot be read, the rebuild fails and the previous facts stay in place. The rest of the prompt is narrative about individual tools, which changes only when the tools do.

## License

Apache 2.0
