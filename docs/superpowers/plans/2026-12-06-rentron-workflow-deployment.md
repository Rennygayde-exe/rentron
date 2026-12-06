# Rentron Workflow and Deployment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a reproducible Rentron image, a manual production release workflow for `maynard-doc-vm`, and a guided Discord cutover without handling the token.

**Architecture:** GitHub Actions checks the image and publishes commit-tagged GHCR images from `main`. A manual action deploys one selected `main` image with a separate Compose project on the VM. The container runs code from `/app` with a persistent `/state` working directory and `/app/data` mapped to `/state/data`.

**Tech Stack:** Python 3.12, discord.py, Docker/Compose, GitHub Actions, GHCR, Linux shell.

**Spec:** `docs/superpowers/specs/2026-12-06-rentron-workflow-deployment-design.md`

## Global Constraints

- Work and push ordinary code on `local`; promote into `dev` and `main` by merge, with the user's direct documentation/agent file exception.
- Production deploy is manually triggered for now, using a separate Compose project and state on `maynard-doc-vm`.
- The user resets and installs the Discord bot token manually; no token in repo, workflow logs, or chat.
- Start with fresh local state and day-one core Discord features: onboarding, verification, moderation, tickets, roles, and logging.
- Optional third-party integrations may be unconfigured at first cutover; their absence must not stop core startup.

## Review Focus

- Empty persistent state: defaults are seeded once and initial SQLite files can be created.
- Repeated container starts: state files and staff edits are not overwritten.
- Discord reconnect: extensions and command trees are not registered twice.
- Missing optional credentials: core startup and command sync still finish.
- A deployment selecting a non-`main` or nonexistent image does not update production.

---

### Task 1: Establish the `local` workspace and baseline

**Files:** Existing repository; no product file yet.

- [ ] Check branch, worktree status, clean tracked files, Python, Docker, and existing test command.
- [ ] Create/switch to `local` in this checkout (the user explicitly asked to work on `local`).
- [ ] Run baseline syntax and tests; record any pre-existing failures.
- [ ] Commit the approved spec and this plan on `local` using explicit paths.

### Task 2: Make runtime state persistent

**Files:** Create `deploy/entrypoint.sh`, `tests/test_container_state.py`; modify only the app paths necessary for `/state` plus `/app/data`.

**Interfaces:** Entrypoint takes `RENTRON_APP_DIR` (default `/app`) and `RENTRON_STATE_DIR` (default `/state`), seeds tracked defaults on first start, sets a persistent GPG home, and runs `python /app/bot.py`.

- [ ] Write a failing test that runs the entrypoint in a temporary tree and checks first-start seeding, preservation on second start, and root-relative state paths.
- [ ] Run it and verify the expected failure.
- [ ] Implement the entrypoint and minimal path adaptations.
- [ ] Run the test and full suite.
- [ ] Commit explicit paths.

### Task 3: Build a runnable image and stable startup

**Files:** Create `Dockerfile`, `.dockerignore`, `tests/test_startup_contract.py`; modify `requirements.txt`, `bot.py` only as required.

**Interfaces:** Image runs the Task 2 entrypoint as non-root. Startup completion means required extensions, command sync, and views have registered; reconnect does not register duplicates.

- [ ] Write failing tests for missing required dependency imports and startup/reconnect guard behavior.
- [ ] Run them and verify expected failures.
- [ ] Add missing dependency pins and image system packages (FFmpeg, GPG, libopus); make startup idempotent and report failure clearly.
- [ ] Run targeted tests, full suite, image build, and a no-token import/startup smoke check.
- [ ] Commit explicit paths.

### Task 4: Add CI and manual production release

**Files:** Create `.github/workflows/ci.yml`, `.github/workflows/publish.yml`, `.github/workflows/deploy.yml`, `deploy/compose.yaml`, `tests/test_deploy_contract.py`.

**Interfaces:** CI runs without Discord secrets. Publish tags `ghcr.io/themilitaryhub/rentron:sha-<commit>` only from `main`. Manual deploy accepts a `main` commit SHA, validates it, pulls that tag, and recreates only Rentron using the VM's Compose project.

- [ ] Write failing contract checks for branch/tag validation, separate service and state, no published API port, and no token in workflow.
- [ ] Run them and verify expected failures.
- [ ] Implement workflows and Compose file. Constrain self-hosted runner labels or use the known TVP runner after checking its VM placement.
- [ ] Run contract checks, parse workflows/Compose, and build image.
- [ ] Commit explicit paths.

### Task 5: Document branch promotion, VM setup, and guided cutover

**Files:** Create `docs/deployment.md`, `docs/discord-cutover.md`; update `README.md`, `.gitignore`, `.env_sample` as needed.

- [ ] Document the exact local → dev → main promotion, manual release, initial VM directory/secret setup, backup, rollback, and future dev app separation.
- [ ] Document Portal role/owner and intent checks, existing application ID verification, user-performed token reset, container startup, Discord checks, and fresh-state follow-up.
- [ ] Verify every command against created files and run all automated checks.
- [ ] Commit explicit paths.

### Task 6: Prepare integration and report the manual boundary

**Files:** No new product file; Git branches and GitHub settings when available.

- [ ] Review `local` diff against spec and plan; fix material findings with tests.
- [ ] Create `dev` branch from current `main` if absent, without deploying it, and push `local` and `dev` when repository access allows.
- [ ] Configure branch protections where supported by available tools, or give exact GitHub settings steps.
- [ ] Do not merge to `main`, reset the token, or start production before the user has completed VM and Portal prerequisites.
- [ ] Report commands/tests, image readiness, remaining VM access steps, and the guided token rotation sequence.
