# Rentron session handoff — December 12, 2026

This is a point-in-time closeout. Recheck GitHub heads and both hosts before
acting. The controlled repository is **TheMilitaryHub/rentron**;
**Rennygayde-exe/rentron** is the upstream fork source. Follow [AGENTS.md](../AGENTS.md)
and [deployment.md](deployment.md). Ordinary work belongs on `local`, promoted
through PRs `local` → `dev` → `main`.

## Released baseline

[PR #41](https://github.com/TheMilitaryHub/rentron/pull/41) is merged. Version
**0.2.0** is deployed in production; CSV export and configurable import limits
are available. No open PRs were present at the closeout audit.

| Environment | Verified image commit | Host / Compose project | Active import item limit |
|---|---|---|---|
| Production | `a15da4ce985aadb2ba785d1e81d35b23baeb1cb3` (`main`, image `ghcr.io/themilitaryhub/rentron:sha-a15da4ce985aadb2ba785d1e81d35b23baeb1cb3`) | maynard-doc-vm / `rentron` | 250 |
| Development | `ede54334459487e1fb796eb0338472e02a732e6c` (`dev`, image `ghcr.io/themilitaryhub/rentron:dev-sha-ede54334459487e1fb796eb0338472e02a732e6c`) | maynard-doc-fed / `rentron-dev` | 75 |

Both containers were healthy. Read-only checks verified the exact Compose
projects, `/state` mounts, private environment-file permissions (600), running
environment and cog settings, CSV item boundaries (250 accepted / 251 rejected
in production; 75 / 76 in dev), and completed Discord guild command sync.
No emoji, application data or host settings were changed during closeout.

- [Production CI](https://github.com/TheMilitaryHub/rentron/actions/runs/49042069262): success.
- [Production deployment](https://github.com/TheMilitaryHub/rentron/actions/runs/49042396083): success.
- [Latest dev CI](https://github.com/TheMilitaryHub/rentron/actions/runs/49041204343): success.
- [Latest dev deployment](https://github.com/TheMilitaryHub/rentron/actions/runs/49041526463): success.
- Full local suite rerun: **162 tests passed** using
  `/tmp/rentron-emoji-venv/bin/python -m unittest discover -s tests -v`.

Private configuration/state remain separate under `/srv/rentron` and
`/srv/rentron-dev`. Production's environment was backed up privately before its
250-item setting was saved. Do not print tokens, webhooks, private exports,
SQLite contents or full environment files.

## Repository and checkout state

At audit, remote `local`, `dev` and `main` had identical tracked file contents;
their SHA differences came from merge history. Local `local` and `main` were
fast-forwarded to the released main commit; local `dev` was fast-forwarded to
`origin/dev`. No force pushes, new release merges or host deployments were
needed. No stashes or uncommitted tracked changes were present.

This closeout refreshes documentation on `local`; carry it through the normal
promotion path with the next feature. Runtime code remains aligned with the
release. Do not redeploy production just to make branch commit IDs equal.
The externally managed detached checkout under
`/home/stephanie/.codex/worktrees/289a/rentron` was clean and is left to its host
environment. It is an older snapshot, not the checkout for the next feature.

With the user's explicit approval, the retired `/tmp/rentron-emoji-management`
worktree was removed after privately archiving all 37 ignored local files,
including `data/emoji_imports.db` and Python bytecode caches. Archive member names
and each file's SHA-256 were verified before removal; no `--force` was used.
The archive and manifest are outside version control, mode 600, under:

```text
.git/session-archives/emoji-management-20261213T010500Z/local-files.tgz
.git/session-archives/emoji-management-20261213T010500Z/manifest.json
```

The main checkout's ignored local database and caches were preserved. These
files are not live host state. Use `git worktree list` to inspect the actual
inventory before starting new work. Preserve unrelated drafts, particularly
`docs/rentron-*.md`, `docs/sop/`, `docs/word/`, `docs/cy27-roadmap.md` and
`docs/todo.md`. Stage explicit paths only.

## Emoji workflow and remaining manual checks

`/yoink server_id:<ID> export_csv:true` privately downloads the full discovered
catalog with original names and animated/static URLs. Keep selected rows and
upload with `/yoink csv:`. CSV files remain at most 64 KiB; slot, rate and work
budgets still apply. Manage Expressions and the existing source-access rules
remain required. `/clearemojis` stays locked to the dev bot and guild.

The [staff guide](emoji-staff-guide.md), [short staff update](emoji-csv-update-staff-post.md)
and [README](../README.md#importing-custom-emoji) cover the released behavior.
The user was given a Discord-formatted announcement; no staff message was posted
by the agent. A populated manual Discord export/edit/import test has not been
reported. Automated tests cover that flow; the dev catalog was empty during the
earlier live metadata check.

## Older onboarding checks (not revalidated this session)

- Pending is assigned after completed submission, never on join. Approval should
  remove Pending and grant Verified plus the selected branch role. Verify actual
  Discord roles when next testing; some API failures may be logged or ignored.
- A production test application was previously denied. Use `/app_reset` to reopen
  testing; do not edit application rows directly. No reset/resubmission was
  reported during this emoji feature session.
- A ticket greeting image previously returned HTTP 200 despite one client showing
  a blank box. Recheck only if it recurs.
- Dev's gated `#start-here` path differs from production's `#check-in`. See
  [dev-entry-gate.md](dev-entry-gate.md) and [dev-server-mirror.md](dev-server-mirror.md).

## Start a new session

> Continue in TheMilitaryHub/rentron from AGENTS.md and docs/session-handoff.md.
> Work on local. Recheck GitHub heads, PRs, checkout status and both hosts.
> v0.2.0 is released: production is healthy with a 250-item import limit; dev is
> healthy with 75. Runtime code is aligned across the release branches; local
> also has the refreshed handoff/docs for the next feature. The retired emoji
> worktree's local state was privately archived before removal. Preserve ignored
> state and unrelated drafts. No new feature has been chosen.
