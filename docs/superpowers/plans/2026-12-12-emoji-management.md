# Emoji management implementation plan

> **For agentic workers:** Use superpowers:executing-plans, task by task.

**Goal:** Add confirmed, persistent emoji imports via `/yoink` and `/importemoji`.
**Architecture:** Shared parser/planner/store helpers and a single Discord cog flow.
**Tech Stack:** Python, discord.py 2.7.1, aiohttp 3.12.13, Pillow 11.3.0, SQLite, flock.
**Spec:** `docs/superpowers/specs/2026-12-12-emoji-management-design.md`

## Constraints and review focus

- No writes to live Discord during automated tests; no merge or deployment.
- Validate full submissions before creation; 50 items, 64 KiB CSV, 256 KiB image.
- Test stale preview capacity/names/permissions and concurrent confirmations.
- Preserve successes on failure; explicitly report uncertain timeout outcomes.
- Reports must include all rows/items even when Discord message text is too short.
- Source channel checks must fail closed, including cross-guild/private threads.

## Tasks

1. [x] Write parser tests in `tests/test_emoji_import.py`; run red. Implement
   `Candidate`, `parse_pasted`, `parse_csv`, `validate_mode`, `safe_name` in
   `utils/emoji_import.py`. Test markup, CDN lists, header/row errors, naming,
   limits and mode exclusions. Run green.
2. [x] Add red tests for `ImportStore`, `prepare`, confirmation rechecks, `execute` and
   GIF-first `download`. Use real SQLite/Pillow and fake HTTP/guilds. Implement
   mappings, nonblocking guild guard, image checks, planning, results and bounded
   sequential execution. Test duplicates, deletion/reimport, names, capacity,
   concurrent stores, rate limits, deadline and partial failures. Run green.
3. [x] Add red interaction tests. Refactor `commands/emoji_import.py` to call
   shared logic; add `/yoink`, preserve `/importemoji` options. Implement source
   access checks and `ImportPreview` buttons with initiator/terminal-state guards.
   Test both commands, permissions, CSV attachment, full reports, preview/cancel/
   timeout, repeated clicks and all error/defer paths. Run green.
4. [x] Update README with all modes, persistence, limits, confirmation behavior
   and dev smoke steps. Add pinned minimal importer test dependencies to CI.
5. [x] Run full unittest suite, compile and diff checks; validate Compose and
   cog loading. Request whole-branch review, address substantive findings with
   regression tests, commit explicit paths and push feature branch to origin.

## Execution record

- Baseline: 73 standard-library tests pass at fe8e6a3.
- Work isolated under `/tmp/rentron-emoji-management`; original checkout untouched.
- User authorized independent routine decisions and requested implementation/push,
  so no additional design approval gate is needed.
- Review found SDK global-rate gate cancellation and ambiguous create response
  failures. Regression tests reproduced both. Shield retained SDK reads and a
  lock-owning import worker; at the foreground deadline stop remaining items and
  report pending creation, then persist and privately report its eventual result.
  Treat ambiguous transport/server failures as uncertain and stop the batch.
- Verification: 109 tests pass both locally (Python 3.14) and in the Docker image
  (Python 3.12), including 36 importer tests. Local Python 3.14 emits a discord.py
  deprecation warning; Python 3.12 runs cleanly. Compileall and git diff --check pass.
- Both Compose configurations validate with sample environment paths. An initial
  invocation without required environment variables failed and was corrected.
- Docker image builds; tokenless startup reports the expected missing token. All
  30 extensions load with no network/credentials, and full registration uses 89/100
  global command slots. The /yoink and legacy command schemas also load in isolation.
- Review P1/P2 addressed and rechecked. The reviewer noted an external-cancellation
  retry edge; a regression reproduced it, and the worker now checks its stop signal
  before any retry. No outstanding substantive review findings.
- Delivery keeps the original checkout on main unchanged. No dev/prod merges,
  production deployment, or live Discord writes. Dev smoke checks remain in README.
