# Dev emoji clearing implementation plan

> **For agentic workers:** Use superpowers:executing-plans task by task.

**Goal:** Provide a confirmed, pinned-dev-only custom emoji clear command.
**Architecture:** Separate command/view and deletion worker, sharing importer lock
and cancellation-safe SDK behavior. Registration and every mutation fail closed
outside the pinned dev bot/server configuration.
**Tech stack:** Python, discord.py 2.7.1, existing SQLite/flock and unittest.
**Spec:** `docs/superpowers/specs/2026-12-12-dev-clear-emojis-design.md`.

## Review focus

- Production code loading must never expose or execute the clear command.
- No deletion before confirmation or across unapproved library additions.
- An import or late clear request keeps the same server lock until settlement.
- Deleting emoji must not erase mappings for survivors or block reimport of deleted IDs.
- Results must preserve successful deletes across partial failure/deadline paths.

## Tasks

1. [x] Write failing worker tests for identity, ownership, approved snapshot,
   busy lock, partial/rate-limit failures, deadline settlement and mapping retention.
   Implement `utils/emoji_clear.py` using the existing store and SDK helpers. Run green.
2. [x] Write failing registration/command/view tests. Implement guild-scoped
   `/clearemojis` cog, pinned registration, fresh permission checks, private preview,
   terminal confirmation controls and complete reports/errors. Wire extension after
   emoji_import. Run green, preserving all importer tests.
3. [ ] Update README and CHANGELOG. Run full unittest, compile/whitespace, Compose,
   tokenless schema and Python 3.12 checks. Review whole change and fix findings.
4. [ ] Commit/push feature branch, promote local → dev with required CI and verify
   dev image/deployment health. Leave live deletion for the user's command confirmation.

## Execution record

- Base dev 07a638edbbcc2b1bf6f99fe779f1f47f00bb2c98; original main checkout and
  unrelated files preserved in the isolated feature worktree.
- Wrote design first and reviewed it. Baseline 127 tests passed. Added 21 clear
  command/worker tests; observed missing implementation failure, then implemented.
- Full 148-test suites pass on local Python 3.14 and container Python 3.12. Compile,
  whitespace and both Compose validations pass. Tokenless/simulated production
  registration omits clearing; simulated dev extension loading and command sync
  preserve a guild-only, zero-argument command requiring Manage Expressions.
- Design and whole-change code review found no remaining actionable issues. An
  expected response-channel assertion was corrected in the new config-change test.
- No live Discord emoji deletion was executed. All deletion and CDN calls in tests
  are mocked. Delivery promotes only through local and dev; production remains held.
