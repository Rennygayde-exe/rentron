# Rentron scheduled jobs and automation

Status: draft for review
Source: code at commit `5be1c82` (branch `local`)

This document lists everything Rentron does on a timer or a trigger rather than when a person asks. It covers four places that work happens:

- jobs inside the running bot
- one-off jobs at startup
- the CI/CD pipeline
- the container platform

Plain-language version: `docs/word/Rentron - Scheduled Jobs and Automation.docx`.

## 1. Where scheduled work runs

- **There is no external scheduler.** No cron, no systemd timers, and no scheduled GitHub Actions.
- Every recurring job is a `discord.ext.tasks` loop or an asyncio task inside the single bot process.
- The only jobs outside the bot are the GitHub Actions workflows (§5). They run when code is pushed, not on a clock.

Consequences:

- **If the bot is down, every job stops.** Nothing runs in its place.
- Jobs are **interval-based, not wall-clock**. "Every 2 days" means 2 days after the last recorded run, at whatever time of day that was. To make a job run at a set time, that time has to be built into the job.
- Most jobs check a condition every N seconds and act only when it is met. The **check interval** and the **run interval** are different numbers. Both are listed below.
- Loops start while the cog loads, wait for `wait_until_ready`, and then **check immediately**. A restart therefore triggers a check straight away.

## 2. Recurring jobs (inside the bot)

| # | Job | Source | Checks every | Runs when | What it does | Output | State (in `/state`) |
|---|---|---|---|---|---|---|---|
| J1 | Scheduled message dispatch | `commands/scheduler.py:323` | 30 s | A `/schedulemsg` or `!remind` row is due | Sends up to 10 due messages per tick. Deletes each row after one attempt, whether or not it sent. DMs the author on failure | Message in the target channel | `data/scheduled_messages.db` |
| J2 | Attachment prune | `commands/pruning_logic.py:251` | 30 min (60 s if `PRUNE_DEBUG=1`), plus 0–5 s jitter | `interval` × `unit` since the last run (set by `/set_prune_config`) | Deletes **every message that has an attachment** older than one interval in the configured channel | CSV posted to the configured log channel | `prune_schedule.json`, `last_prune.txt` |
| J3 | Content prune | `commands/pruning_logic.py:228` | 30 min, plus 0–5 s jitter | `CONTENT_PRUNE_CHECK_INTERVAL_DAYS` (default **2**) since the last run | Deletes **every message, pinned included**, older than `CONTENT_PRUNE_MAX_AGE_DAYS` (default **14**) in `CONTENT_PRUNE_CHANNEL_ID` | CSV posted to `CONTENT_PRUNE_LOG_CHANNEL_ID` | `content_prune_last.txt` |
| J4 | Auto snapshot | `commands/audit.py:104` | 30 min | `SNAPSHOT_AUTO_INTERVAL_DAYS` (default **7**) since the last run | Writes the roles, channels and permission overwrites of the home guild to `snapshots/auto_<UTC timestamp>.json` | JSON posted to `SNAPSHOT_LOG_CHANNEL_ID` | `snapshot_last.txt`, `snapshots/` |
| J5 | MC top-money role sync | `commands/mc_money_role.py:63` | 90 s | Every tick | Reads the top 10 UUIDs from `MC_TOP_MONEY_FILE` and maps them to Discord users through `whitelist_links`. Adds `TOP_MONEY_ROLE_ID` to those users and removes it from everyone else | Role changes, with an audit-log reason | reads `data/whitelist.db` |
| J6 | Drill inject delivery | `commands/drill.py:758` | 10 s | A drill inject is due | Posts up to 10 due `**Inject:** …` messages to the drill thread. Injects for drills that have ended are marked delivered and dropped | Message in the drill thread | `data/drills.db` |
| J7 | Bug reporter | `utils/bug_reporter.py:28` (started at `bot.py:1288`) | Continuous (queue) | The same ERROR (logger name plus first 120 characters) has fired 5 or more times | Posts "Repeated Malfunction Detected". After that, at most **once an hour** per error, because the count never resets | Post in `BUG_REPORT_CHANNEL_ID` | memory only |
| J8 | Shell session timeout | `commands/ssh.py:29` | 60 s | A shell session has been idle for more than `SHELL_SESSION_TIMEOUT` (300 s) | Kills the session. **Only runs if the shell cog loads**, which requires `SHELL_ALLOWED_USER_ID` to be set. Production leaves it unset | — | memory only |

### 2.1 One-shot timers (created on demand, memory only)

| Timer | Source | What happens |
|---|---|---|
| Delayed anonymous feedback | `commands/feedback_panel.py:273-291` | A submission to a panel with `delay=short` (60–600 s) or `delay=long` (900–5400 s) waits in memory before posting. **It is lost if the bot stops first.** The audit log still has the text |
| Ticket channel deletion | `commands/tickets.py:323`, `commands/application.py:1541` | The channel is deleted 5 s (support ticket) or 2 s (application ticket) after Close |
| Cooldowns | various | Apply (60 s), verify-DM resend (30 s), `/whitelist` (30 s), keyword alert per rule and channel, feedback rate limits. All reset on restart |

### 2.2 Maintenance that runs only when a cog loads (at startup)

| Job | Source | What it does |
|---|---|---|
| Drill data retention | `commands/drill.py:111-126, 334` | Deletes drills that ended more than 30 days ago, with their events and injects. **Runs only at startup**, so a bot that never restarts never purges |
| Stale application rows | `commands/application.py:273-286` via `bot.py` | Removes `pending_applications` rows whose application is no longer pending |

## 3. Startup sequence (runs once per process start)

These steps run in order, in `on_ready` (`bot.py`). A startup gate stops them from running again on reconnects.

1. Initialise the applications DB and load the Opus voice library.
2. Register the general commands, load 29 extensions (which **starts J1–J6** and J8 if enabled), and add `/blackbird`.
3. Sync slash commands to the home guild and clear the global commands.
4. Load auto-responses and out-of-office data.
5. Re-register the persistent views: the Apply, ticket close, captcha, ticket and panel buttons.
6. Prune stale pending-application rows. Then backfill missing review cards from the **last 200 messages** of the staff review channel and re-attach their buttons.
7. Re-attach the Close buttons on claimed support tickets.
8. Announce recent commits (`announce_recent_commits`). **This does nothing in Docker**, because the image has neither `.git` nor git.
9. Start the control API on `127.0.0.1:8765`. After it binds, send the **startup status alert** ("Rentron: Bot started and ready (`<sha12>`)") to `DISCORD_STATUS_WEBHOOK_URL`, if that is set.
10. Start the bug reporter (J7).

If any step raises, the bot logs the error and closes itself. The container restart policy then starts it again (§4).

## 4. Container platform (Docker on `maynard-doc-vm`)

| Mechanism | Setting | Behaviour |
|---|---|---|
| Restart policy | `restart: unless-stopped` | The container restarts whenever the process exits, including after a startup failure, unless an administrator stopped it |
| Health check | Every **30 s**, 8 s timeout, **3** retries, **600 s** start period | Connects to the control API port. "Healthy" means startup finished |
| Unhealthy handling | — | **Plain Docker does not restart an unhealthy container.** It only reports the status. A bot that hangs without exiting stays down until someone acts, or until the next deploy |

## 5. CI/CD pipeline (GitHub Actions)

| Workflow | Trigger | Runs on | What it does |
|---|---|---|---|
| **Rentron CI**, job `verify` | Push to `local`, `dev` or `main`; PR to `dev` or `main` | GitHub-hosted runner | Unit tests, Compose config validation, image build, a tokenless startup smoke test, and a check that every extension loads |
| **Rentron CI**, job `publish` | Push to `main`, after `verify` passes | GitHub-hosted runner | Builds `ghcr.io/themilitaryhub/rentron:sha-<commit>`, smoke-tests that exact image, then pushes it and `:latest` |
| **Deploy Rentron production** | **Automatic** when Rentron CI succeeds for a push to `main` from this repo. Also manual (`workflow_dispatch` from `main`: `preflight` or `deploy`, plus a full SHA) | Self-hosted runner, group `rentron-production`, label `rentron-prod`, on `maynard-doc-vm`. Environment `production` | Runs `deploy/release.sh` (below). Concurrency group `rentron-production`, so deploys queue and never overlap |

### 5.1 What `deploy/release.sh` does

**Preflight** (both modes):

1. Checks that the SHA is 40 hex characters, the host is `maynard-doc-vm`, and `/srv/rentron/.env` and `/srv/rentron/state` exist.
2. Refuses if the SHA is no longer the tip of `origin/main`. This stops an older run from overwriting a newer release.
3. Pulls the image.
4. Runs `deploy/preflight.py` (core IDs, loopback API) and the status-webhook URL check, both without a token.
5. Validates the Compose file.

`preflight` mode stops here.

**Deploy:**

1. Records the current image and Compose file so the release can be rolled back.
2. **Stops Rentron** and writes `/srv/rentron/backups/state-<UTC>.tgz` (mode 600).
3. Installs the new Compose file and starts only the Rentron service.
4. Polls health every 5 s for up to **12 minutes**. If the container becomes unhealthy or the timeout passes, it rolls back to the previous image and Compose file.
5. On success, sends the **deploy status alert** ("Rentron: Production deploy healthy (`<sha12>`)") from inside the container.

**Expected downtime per deploy:** the time to stop and archive the state, plus a bot startup. Plan for a few minutes. Members see the bot go offline briefly.

## 6. Times and time zones

- **Interval jobs (J2–J4)** store their last run as a UTC epoch. Time zones do not affect them, but their time of day drifts to wherever the last run happened.
- **Scheduled messages (J1)** are stored in UTC. User input is read in the timezone the user typed, or else `SCHEDULER_DEFAULT_TZ`, or else the container's local zone (UTC in the image). **[VERIFY]** the `SCHEDULER_DEFAULT_TZ` value.
- Snapshot file names and backup archive names use UTC.

## 7. Operational notes and risks

1. **First boot on fresh state runs every interval job immediately.** With no `*_last.txt` files:
   - the content prune runs on the first check (in about 30 minutes or less);
   - the snapshot runs on the first check;
   - the attachment prune runs if `prune_schedule.json` exists.

   The cutover starts with fresh state, so expect this on the new host's first boot.
2. **Hardcoded channel defaults.** When the env vars are unset, these fall back to IDs from the old deployment:
   - `CONTENT_PRUNE_CHANNEL_ID` → `1458933078029238383`
   - `CONTENT_PRUNE_LOG_CHANNEL_ID` and `SNAPSHOT_LOG_CHANNEL_ID` → `1326497954324025364`
   - `TOP_MONEY_ROLE_ID` → `1529886419672240168`

   None of these are in `.env_sample`. **[VERIFY]** they are set explicitly, or that the defaults are correct for the TMH guild.
3. **The MC money sync fails closed in the worst way:**
   - If `MC_TOP_MONEY_FILE` is unset, the path resolves to `.`, a directory. Reading it raises an error every 90 s, which reaches the bug channel through J7, at most hourly.
   - If the file is missing, the top-10 list is empty, so the role is **removed from everyone**.
4. **The content prune deletes pinned messages.** Nothing exempts them.
5. **`/set_prune_config` runs the attachment prune immediately** when it saves. **`/forcerun` and `/content_prune_forcerun`** run immediately too.
6. **No retention on backups or snapshots.**
   - `/srv/rentron/backups/` gets a new archive on every deploy.
   - `snapshots/` gets a new file every week.
   - Nothing prunes either, so disk use grows without bound. Add a retention policy, or a cron on the VM.
7. **Scheduled messages are attempted once.** A failed send is deleted and the author is DMed. After an outage, every overdue row is sent at **10 per 30 s**.
8. **Overdue scheduled messages are not skipped.** To cancel them before the bot restarts, delete the rows from `data/scheduled_messages.db` while the bot is stopped.
9. **Drill timers are not enforced.** `ends_at` is informational. A drill stays active until someone runs `/drill end`.
10. **Unhealthy is not restarted** (see §4). Watch the status channel for a missing startup alert after a deploy or restart.
11. **The auto-deploy trusts `main`.** A merge to `main` reaches production without a human step. Branch protection (required PR plus the CI `verify` check) is the only gate. `docs/deployment.md` describes the runner-group restrictions, which **must** stay in place because the repository is public.

## 8. Configuration reference

| Variable | Default | Affects |
|---|---|---|
| `PRUNE_DEBUG` | unset | `1` makes the J2 and J3 checks run every 60 s instead of 30 min |
| `CONTENT_PRUNE_CHANNEL_ID` | `1458933078029238383` | J3 target |
| `CONTENT_PRUNE_LOG_CHANNEL_ID` | `1326497954324025364` | J3 log |
| `CONTENT_PRUNE_MAX_AGE_DAYS` | 14 | J3 cutoff |
| `CONTENT_PRUNE_CHECK_INTERVAL_DAYS` | 2 | J3 run interval |
| `SNAPSHOT_AUTO_INTERVAL_DAYS` | 7 | J4 run interval |
| `SNAPSHOT_LOG_CHANNEL_ID` | `1326497954324025364` | J4 output |
| `HOME_GUILD_ID` / `GUILD_ID` | 0 | J4 and J5 target guild (the job does nothing if 0) |
| `MC_TOP_MONEY_FILE` | `""` | J5 source (see §7.3) |
| `TOP_MONEY_ROLE_ID` | `1529886419672240168` | J5 role |
| `SCHEDULER_DEFAULT_TZ` | container local (UTC) | J1 input timezone |
| `BUG_REPORT_CHANNEL_ID` | 0 | J7 output (silent if 0) |
| `SHELL_SESSION_TIMEOUT` | 300 | J8 |
| `DISCORD_STATUS_WEBHOOK_URL` | unset | Startup and deploy alerts. **Required for deploys**: preflight fails without a valid URL |
| `prune_schedule.json` (file, set by `/set_prune_config`) | none | J2 channel, log channel and interval |

Hardcoded values (a code change is needed to alter them):

- check intervals: 30 s, 30 min, 90 s, 10 s
- batch sizes of 10
- drill retention of 30 days
- bug-report threshold of 5, and the one-hour repeat window
- health-check timings and the 12-minute deploy health timeout
