# Emoji CSV Export Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Export source-server emoji as editable CSV and make the ordinary import item limit configurable.

**Architecture:** Reuse server discovery, return metadata before image preparation, and serialize the existing url,name schema. Read the environment once per command cog and pass its item limit explicitly through parsers and preparation.

**Tech Stack:** Python, discord.py, standard-library CSV and unittest.

**Spec:** docs/superpowers/specs/2026-12-12-emoji-csv-export-design.md

## Global Constraints

- Work on local; preserve unrelated files. Do not deploy or edit live host settings.
- Export is private, metadata-only and never changes emoji or import state.
- EMOJI_IMPORT_MAX_ITEMS defaults to 50, accepts 1–1000, and falls back with a warning for invalid settings.
- Preserve CSV byte limits, image limits, time/rate handling, permissions and confirmation.

## Review Focus

- Raised limits must reach parsing and preparation, including message extraction.
- Lower limits must reject over-limit inputs before downloading images.
- Large or empty catalogs must export completely without changing cursors/mappings.
- Failed lookups or permissions must return private errors without an attachment.
- Export format must round-trip original names and animated/static IDs through CSV import.

---

### Task 1: Configurable limit across existing inputs

**Files:** utils/emoji_import.py, commands/emoji_import.py, tests/test_emoji_import.py, .env_sample, deploy/dev.env.sample

**Interfaces:** Produce `import_max_items(config=None) -> int`; add keyword-only `max_items=MAX_ITEMS` to `parse_pasted` and `parse_csv`. The cog stores the configured limit and passes it to both parsers, its message length guard and `prepare`.

- [x] Write failing tests for default, valid and invalid environment configuration; raised/lowered parser limits; CSV byte-limit preservation; configured CSV/paste/message preview and confirmation.
- [x] Run `/tmp/rentron-emoji-venv/bin/python -m unittest discover -s tests -p test_emoji_import.py -v`. Expected: failures for missing configuration and configurable parser/cog support.
- [x] Implement configuration and explicit limit propagation, then add commented settings to both environment samples.
- [x] Run the focused command again. Expected: all tests pass.

### Task 2: Metadata export and command integration

**Files:** utils/emoji_import.py, commands/emoji_import.py, tests/test_emoji_import.py, README.md, CHANGELOG.md

**Interfaces:** Produce `serialize_emoji_csv(emojis) -> bytes`; add `export_csv=False` to `validate_mode`, `_start` and the `/yoink` command. Export branches after source discovery and before import preparation.

- [x] Write failing tests for export validation, serialization/round-trip, empty/large catalogs, joined and Discoverable lookups, permission failures, lookup errors and no import side effects.
- [x] Run the focused command. Expected: failures for missing export behavior.
- [x] Implement CSV serialization and the private download response with source identity, count, configured item limit and editing instructions.
- [x] Update README examples, import limit guidance and add a 0.2.0 release entry dated December 12.
- [x] Run `python -m unittest discover -s tests -v` with the available project dependency environment. Expected: complete suite passes.
- [x] Check the final diff, command schema and whitespace. Expected: optional export flag registered, no unrelated changes, no whitespace errors.

## Execution notes

Execute natively on the repository's required `local` branch under the user's
instruction to implement. Keep changes reviewable in the worktree; deployment
and environment changes on hosts are outside this task. Record test evidence
and decisions in this plan as tasks finish.

## Verification record

- Baseline emoji suite: 51 tests passed before changes.
- Configurable-limit tests failed against the original implementation, then all
  56 emoji tests passed after implementation.
- Export tests failed for missing command/helper behavior, then all 64 emoji
  tests passed after implementation.
- Full suite: 161 tests passed using `/tmp/rentron-emoji-venv/bin/python -m unittest
  discover -s tests -v`; log: `/tmp/rentron-csv-full-tests.log`.
- Dev rollout boundary checks: 162 tests passed, including 75-item acceptance
  and 76-item rejection; log: `/tmp/rentron-csv-dev-tests.log`.
- Dev environment was backed up privately on maynard-doc-fed and set to
  `EMOJI_IMPORT_MAX_ITEMS=75` before promotion; the deployment will recreate its
  container to load the new value.
- Both deployment Compose configurations validated with their public sample
  environment files. Slash-command schema exposes optional boolean `export_csv`
  defaulting to false. No Docker image build or live Discord test was performed.
- Configuration choice: an operator-set environment variable keeps imports
  consistent across staff; default 50 is preserved, with a range of 1–1000.
- Follow-up deployment: the user authorized promotion from `local` to `dev` and
  setting the dev host's `EMOJI_IMPORT_MAX_ITEMS` to 75. Production remains outside
  the deployment scope. The raised-limit interaction test now exercises 75-item
  previews/confirmation; a separate boundary test rejects 76 in all three modes.
- Final independent review found no code issues. Its documentation correction
  (process restart for direct execution, container recreation for Docker after
  changing environment files) is reflected in the README and design. Live
  deployment health and host settings were outside this review's scope.
