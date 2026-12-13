# Changelog

Earlier history is in the git log.

## [Unreleased]

## 2026-12-13

### Added
- The live facts in the system prompt are rebuilt nightly from STATE.md, the GitHub API and the strategy documents (`scripts/build_kb.py`).
- Tests, a security policy and ADR 0001.

### Fixed
- Stale facts: v1 strategy summaries, frozen test counts, PCI DSS v4.0, and a claim that every repo runs a nightly agent.
- The README told visitors to enter an Anthropic API key; the page uses the proxy and needs none.
