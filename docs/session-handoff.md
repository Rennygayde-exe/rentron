# Rentron session handoff — December 10, 2026

This is a point-in-time record for continuing in another chat. Verify live state before acting. The controlled repository is **TheMilitaryHub/rentron**, not its upstream fork. Start with [AGENTS.md](../AGENTS.md), then use [deployment.md](deployment.md) for commands and rollback details.

## Current deployment

| Environment | Git branch and image at handoff | Host and private state | Discord |
|---|---|---|---|
| Production | `main` at `fe8e6a3fe86aa3bea8127624e244365d7eb11266`; `ghcr.io/themilitaryhub/rentron:sha-fe8e6a3fe86aa3bea8127624e244365d7eb11266` | `maynard-doc-vm`, Compose `rentron`, `/srv/rentron/.env`, `/srv/rentron/state` | TMH guild `663035397416419351`, Rennybot application `1435414302730489896` |
| Development | `dev` at `18c68f5feea47612f1df0ec333db161ea7ed5923`; `ghcr.io/themilitaryhub/rentron:dev-sha-18c68f5feea47612f1df0ec333db161ea7ed5923` | `maynard-doc-fed`, Compose `rentron-dev`, `/srv/rentron-dev/.env`, `/srv/rentron-dev/state` | `tmh_dev` guild `1580067605975269486`, Rennybot_Dev application `1580067978396049500` |

Both containers were healthy at handoff. Both had `ASSIGN_PENDING_ROLE_ON_SUBMISSION=1` and `TICKET_GREETING_IMAGE=web_assets/ticket_verify_example.png`. Production had `GITHUB_REPO=TheMilitaryHub/rentron`. These are live host settings; the tracked samples intentionally default the pending-role flag to `0`. Secrets remain only in the private host `.env` files. Production's `.env` was backed up in `/srv/rentron/backups` immediately before the flag was enabled on December 10.

The most recent promotion was [PR #23](https://github.com/TheMilitaryHub/rentron/pull/23), `dev` → `main`. Its [production CI](https://github.com/TheMilitaryHub/rentron/actions/runs/48473556612) and [deploy](https://github.com/TheMilitaryHub/rentron/actions/runs/48474062271) succeeded. A GitHub Actions push to `dev` or `main` triggers a build and automatic deployment after CI; keep documentation-only promotions deliberate because they also trigger deployments.

## Application flow verified and still to check

- On join the bot sends a captcha DM; it does not assign Pending. A completed submission creates a staff review card and grants `Pending Application` when the host flag is `1`. The role was observed in dev after submission. The production flag was enabled after a first production test submission, so that earlier submission was not backfilled.
- Staff can open a private ticket from the review card. The example image was observed in a dev ticket. After approval, one Discord client showed a blank image box, but the ticket message was unedited and both the Discord image and preview URLs returned HTTP 200; no bot error appeared in logs. Recheck only if the issue recurs.
- Approval code adds `Verified` and the branch chosen in the application, removes Pending, sets the preferred-name/pronouns nickname, DMs the applicant, and logs the decision. The Current / Former / DEP answer does not grant a status role. Confirm the actual roles and channel access in a live test; code can swallow some role assignment failures.
- Denial blocks reapplication by design. A production test account was declined and then saw “Your previous application was declined.” Staff with Manage Server can run `/app_reset user:@member reason:Retesting after declined application`, then ask the user to submit again. The screenshot confirmed the block; no reset or successful production resubmission had been reported by handoff. Do not flip a SQLite status by hand.
- `tmh_dev` directs unverified members to `#start-here` with Apply; production uses `#check-in`. The dev gate was intentional after a zero-role test member could see other channels. This channel-path mismatch remains a parity decision. See [dev-entry-gate.md](dev-entry-gate.md) and [dev-server-mirror.md](dev-server-mirror.md).

## Working tree and next steps

At the start of this documentation pass the local worktree was on `local` at `fa22d638957d5204a21e147b4638228c063259ac`; remote `dev` and `main` had already advanced as shown above. The user's draft files under `docs/rentron-*.md`, `docs/sop/`, `docs/word/`, `docs/cy27-roadmap.md`, and `docs/todo.md` were untracked. Leave them untouched and stage documentation files by explicit path.

1. If continuing the onboarding test, reset the declined test application with `/app_reset`, submit again, and verify Pending appears. On approval, verify Pending disappears and Verified plus the selected branch appear.
2. Decide whether dev should reproduce production's `#check-in` entry path while retaining its unverified-member access gate.
3. Recheck the branch heads, Actions runs, image tags, host `.env` flags, and container health before any new change. Do not assume this dated snapshot is still current.

## Paste into a new chat

> Continue work in `TheMilitaryHub/rentron` from `AGENTS.md` and `docs/session-handoff.md`. First verify the live `local`, `dev`, and `main` heads and the healthy image tags on maynard-doc-fed and maynard-doc-vm. Preserve all unrelated untracked docs and never expose host secrets. The next onboarding check is a production `/app_reset` of the declined test user, a fresh submission to confirm Pending Application, and approval to confirm Verified plus the selected branch while Pending is removed. Keep code changes on `local` and use PRs for promotion.
