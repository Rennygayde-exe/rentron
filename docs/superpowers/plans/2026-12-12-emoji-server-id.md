# Server-ID emoji import implementation plan

> **For agentic workers:** Use superpowers:executing-plans task by task.

**Goal:** Discover a source server's custom emoji and import through shared /yoink.
**Architecture:** Bounded official Discord discovery in the cog, a full-list option
on the existing planner, and immutable server preview context carried into reports.
**Tech stack:** Existing Python, discord.py 2.7.1, aiohttp, Pillow and SQLite/flock.
**Spec:** `docs/superpowers/specs/2026-12-12-emoji-server-id-design.md`.

## Constraints and review focus

- Preserve the other three input modes, optional modifiers and /importemoji.
- All discovered items must be accounted for, including lists above 50 entries.
- Source fetch is current, source text is safely rendered, destination snapshot
  matches displayed capacity, and actual image data determines animation.
- No SDK cancellation that strands its global-rate gate; no user/production secrets.
- Capacity, discovery errors and time/rate interruptions must give useful private
  results. Reruns skip successful mappings and continue remaining candidates.

## Tasks

1. [x] Add failing mode/planner tests in `tests/test_emoji_import.py`. Extend
   `validate_mode(...,server_id=None)`, `_bounded(...,max_items=...)` and
   `prepare(...,max_items=...,destination_emojis=None)`. Add typed `ServerContext`
   and an explicit duplicate flag on Item for reporting. Run green.
   Add a real SQLite destination/source-server preparation cursor and explicit
   attempted/deferred metadata; prove later sources remain reachable after a slow
   preview and a new store instance. Keep discovery and preparation budgets separate.
2. [x] Add failing command tests for joined source, preview fallback, both failure
   routes, empty source, invalid IDs and permission denial. Implement
   `_resolve_server(server_id)` and integrate `/yoink server_id` into `_start`.
   Keep all candidates in shared preparation. Run green.
3. [x] Test preview/results source counts, free capacity and duplicates; over-50
   imports; names/animation; capacity/cancel/timeout; partial rate-limit reruns.
   Add optional ServerContext to `report_payload` and `ImportPreview`, using one
   destination snapshot. Run green.
4. [ ] Update README, slash descriptions and CHANGELOG; run full unittest, compile,
   whitespace and tokenless schema checks. Request a focused whole-change review,
   fix meaningful findings with regressions, commit and push the feature branch.
5. [ ] Promote via PRs through local → dev after required CI. Verify dev image
   publication, deployment and matching healthy SHA. Leave main/production alone.

## Execution record

- Started from dev d98ceaeb92e3aef0897e720aea650d3d880b03d1 in the existing clean
  isolated worktree; original main checkout preserved.
- Baseline 114 tests passed. New mode tests failed before implementation.
- Builder review found potential preparation starvation and setup/preview budget
  overlap; resolved with isolated persistent cursors and separate phase budgets.
- Added 12 meaningful tests (126 total, 50 importer tests). Full Python 3.14 and
  Python 3.12 container suites pass. Compileall, git diff --check, both Compose
  configurations, and tokenless cog/schema loading pass. server_id is an optional
  string and /importemoji options are preserved.
- Fixed the initial context-report wiring failure caught by preview tests and
  corrected a new capacity fixture to avoid testing the name-conflict branch.
  Focused whole-change review passed with no remaining actionable findings.
- Production remains held; live member-server and Discoverable-source Discord
  smoke checks remain for the user after the dev deployment.
- Before dev merge, added a regression for an animated source whose GIF retrieval
  fails while PNG succeeds. Optional source animation metadata now prevents a
  static fallback being created/mapped; a later successful GIF retry imports it.
  Full suite grows to 127 tests (51 importer tests).
