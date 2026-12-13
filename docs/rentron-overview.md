# Rentron: system overview and SOP baseline

Status: draft for review
Source: code at commit `3f7e9b6` (branch `local`), updated for `5be1c82` (`/botpython` removed, automatic deploys, status alerts). Every behavior below comes from reading the code, not from observing the live server. Items marked **VERIFY** must be confirmed on the live host or in Discord before an SOP relies on them.

## 1. Purpose of this document

Rentron runs most day-to-day member operations for the TMH Discord server. This document records:

- what the bot does
- which workflows depend on it
- where its state lives
- what breaks when it is gone

It is the baseline for a set of SOPs. Those SOPs let staff run the server by hand if the bot is down for a long time, lost, or must be disabled.

How to read it:

- Section 3 ranks every feature by how much an outage hurts. Write SOPs in that order.
- Section 5 describes each critical workflow as it runs today, followed by a draft manual procedure.
- Section 10 covers what happens when the bot comes back. Recovery causes as much trouble as the outage.
- Section 11 lists risks and bugs found while reading the code. They are kept separate so the SOPs stay factual.

## 2. What Rentron is

| Item | Value |
|---|---|
| Type | Single-process discord.py 2.x bot (Python 3.11+), prefix `!`, mostly slash commands |
| Scope | One "home" guild (`HOME_GUILD_ID`). Most IDs are global env vars, so it is effectively single-server |
| Intents | All intents. Server Members, Message Content and Presence must be enabled in the Developer Portal |
| Production host | Docker container `rentron-rentron-1` on `maynard-doc-vm`, image `ghcr.io/themilitaryhub/rentron:sha-<commit>` |
| Config | `/srv/rentron/.env` on the VM (root-only, mode 600) |
| Persistent state | `/srv/rentron/state` on the VM, mounted as `/state` in the container (UID 10001) |
| Deploy | **Automatic** on merge to `main`: "Deploy Rentron production" runs on a self-hosted runner after CI publishes the image. It backs up state, deploys, waits for health, and rolls back on failure. Also runnable by hand (preflight/deploy). See `docs/deployment.md` and `docs/rentron-scheduled-jobs.md` §5 |
| Token rotation / cutover | `docs/discord-cutover.md` |
| Health signal | Container healthcheck connects to the control API on `127.0.0.1:8765`. The API binds only after startup finishes, so a healthy container means commands synced and buttons were registered |
| Error reporting | ERROR log lines that repeat 5 or more times are posted to `BUG_REPORT_CHANNEL_ID` (at most hourly). One-off errors only appear in `docker logs` |

### 2.1 Startup sequence (why "online" is not "working")

All startup runs in `on_ready` (`bot.py:1198-1294`), once per process:

1. Initialise the applications DB and load Opus (voice).
2. Register the general commands, load 29 cogs, and add `/blackbird`.
3. Sync slash commands to the home guild only (global commands are cleared).
4. Load auto-responses and out-of-office data.
5. Re-register persistent buttons: Apply, ticket close, captcha Verify, panels.
6. Re-attach review buttons to pending application cards. The bot rebuilds missing records by scanning the last 200 messages in the staff review channel.
7. Start the control API and the bug reporter.

If any step raises, the bot closes itself and Docker restarts it. The bot can show as online in Discord while buttons are dead if it is stuck before step 7. In that case the container never reports healthy.

### 2.2 Integrations

| Integration | Used by | Needed for |
|---|---|---|
| Airtable (`AIRTABLE_TOKEN`, `AIRTABLE_BASE_ID`) | Resource submissions | Public resource map on themilitaryhub.org (a Cloudflare Worker reads the base directly) |
| Minecraft whitelist bridge (`MC_WHITELIST_HOST:PORT`, token) | `/whitelist` | Players getting onto the MC server. The bridge code is not in this repo |
| Mojang / GeyserMC public APIs | `/whitelist` | UUID lookup |
| Google Calendar service account | `/calendar` | Display only |
| GitHub API | `/gitissue`, commit announcements | Issue filing |
| yt-dlp, FFmpeg, edge-tts | Music, TTS | Novelty |
| GPG | `/encode` family | Novelty |
| Blackbird (OSINT) | `/blackbird` | Not in the image. Fails unless mounted |

## 3. Feature criticality map

Tiers:

- **T1 (critical):** members are blocked or staff lose a core process. Needs a manual SOP.
- **T2 (important):** degraded service, workable with a short procedure.
- **T3 (cosmetic / reporting):** accept the outage.
- **Dormant:** in the repo but not loaded.

| Feature | Cog / file | Tier | If Rentron is down |
|---|---|---|---|
| Join verification (captcha DM) | `captcha.py`, `bot.py:on_member_join` | T1 | New members get no verification DM and cannot apply |
| Membership application + staff review + approve/deny | `application.py` | T1 | No applications, no role grants, no welcome. The front door is closed |
| Application ID-verification tickets | `application.py` | T1 | Staff cannot open or close applicant tickets. Existing channels still work |
| Support tickets (Staff / Ember / Medic queues) | `tickets.py` | T1 | No ticket creation, claiming, closing or transcripts |
| Modmail (DM relay to staff) | `modmail.py` | T1 | DMs to the bot are lost permanently, with no backlog |
| Self-assign role panels | `role_panels.py` (+ legacy `role_menu.py`) | T2 | Members cannot change interest, ping, branch or colour roles. Some roles gate channel access |
| Minecraft whitelist | `whitelist.py` | T2 | New players cannot join the MC server |
| Resource submissions → Airtable | `resource_submit.py` | T2 | Submissions stop. Site content freezes |
| Scheduled messages / `!remind` | `scheduler.py` | T2 | Announcements and pings do not go out. Backlog floods on return |
| Keyword alerts | `keyword_alerts.py` | T2 | No alerts. Missed messages are never re-scanned (no rules are configured today) |
| Anonymous feedback panels | `feedback_panel.py` | T2 | No submissions. Delayed submissions in flight are lost |
| Auto pruning (attachments, content channel) | `pruning_logic.py` | T2 | Pruning pauses and catches up on return |
| Exit log (member left/kicked/banned) | `regexsearch.py` listener | T2 | No record of voluntary leaves. Kicks and bans are still in the native audit log |
| Weekly server snapshots | `audit.py` | T2 | No structural backups. Use a native Server Template instead |
| Moderation notes (`/note`) | `moderation.py` | T2 | Notes unreadable unless someone has host access to `data/mod_notes.json` |
| High-risk roster | `general.py`, `utils/risk_roster.py` | T2 (sensitive) | Admins lose bot access. The source spreadsheet remains the system of record |
| `/say`, `/massmove`, `/importemoji`, `/snapshot`, `/restore` | various | T3 | Do by hand |
| XP / leaderboard | `xp.py` | T3 | No XP earned. Nothing to catch up |
| Colour roles (`/rolecolor`) | `color_roles.py` | T3 | Cosmetic |
| MC "top money" role sync | `mc_money_role.py` | T3 | Role goes stale |
| Member join/leave metrics | `member_metrics.py` | T3 | Reporting gap |
| Calendar, out-of-office, auto-responses | various | T3 | Cosmetic |
| Deadweight (usage stats), drills | `deadweight.py`, `drill.py` | T3 | Internal tooling |
| Music, TTS, encode, VSP calc, Pentagon Pizza | various | T3 | Novelty |
| OSINT | `osint.py` | Risk | See section 11. Should not have SOPs (`/botpython` was removed in `185db72`) |
| `e2simulator`, `mod_notes`, `responses` cog | not loaded | Dormant | None |

## 4. Roles, channels and permissions the bot relies on

Many features match roles and channels **by name**, not ID. Renaming any of these silently breaks the bot and changes who can do what.

| Name-matched item | Used by |
|---|---|
| Role `Staff` | Ticket claim/close, application ticket fallback, keyword alert ping, XP exclusion, `/say`, `/restart_bot`, `/blackbird` |
| Roles `Ember`, `Medic` | Ticket types and who can claim them |
| Roles `Admin`, `Moderator` | Ticket close |
| Role `S6 Professional` | `/restart_bot`, `/blackbird` |
| Categories `Staff Tickets`, `Ember Tickets`, `Medic Tickets` | Created by name if missing |
| 42 colour role names | Colour panel |

ID-based (from `.env`):

- staff role
- review, ticket and log channels
- ticket category
- verified and pending roles
- the seven branch roles
- welcome, XP, exit-log, bug-report and snapshot-log channels

Role panels also hardcode role IDs in `role_panels.py:36-64`: 14 community roles and 6 branch roles.

Who can do what:

- Application review buttons (Approve / Deny / Open Ticket / View): Administrator, Manage Server, or the `STAFF_ROLE_ID` role.
- Application slash commands (`/list_pending`, `/app_reset`, …): **Manage Server** only. Holding only the Staff role is not enough.
- Most moderation and admin commands: Administrator.

The bot's own role must sit above every role it grants (branch, Verified, panel roles, colour roles).

## 5. Critical workflows

### 5.1 Member onboarding (T1)

The full journey from join to approved member. This is the most important SOP.

```
join ─► DM: "Welcome to TMH" + [Verify]
          └► modal: simple math (e.g. "What is 7 + 4?") ─► captcha_verified
in server: [Apply] (posted with /app_repost)
          ├─ checks: not already pending/approved/denied, captcha done, 60s cooldown
          └► DM: application form (5 text answers + branch + status) ─► [Submit]
staff review channel: "New Application" card
          [Approve] [Deny] [Open Ticket] [View Application]
Approve ─► +branch role, +Verified, −Pending, nickname "Name (pronouns)",
           DM applicant (with reason), welcome post, log + CSV to ticket log channel
Deny    ─► −Pending, DM applicant (with reason), log + CSV
```

**Application questions** (keep wording identical in the manual process):

1. What is your preferred first name?
2. What are your pronouns?
3. Where did you hear about us?
4. Discord username of the person who invited you (or `NONE`).
5. What is your connection to the trans service member / veteran / family community?
6. Branch: Army, Navy, Marines, Air Force, Coast Guard, Space Force, Family.
   Status: Current, Former, DEP/Future Warrior.

**What the review card shows staff:**

- the answers
- whether the inviter matches a real member
- account age (⚠️ NEW if under 30 days)
- time since joining
- default-avatar flag

Flags are advisory only. Staff judgement is the real gate. The captcha only stops drive-by bots.

**Facts that matter for SOPs:**

- **The reason staff type is always DMed to the applicant**, for approvals and denials alike. Write reasons accordingly.
- Status (Current/Former/DEP) grants no role. Only branch does.
- The bot **never grants** the "Pending Application" role; it only removes it. **VERIFY** what grants it (Discord onboarding, another bot, or staff).
- Welcome text comes from `motd.md` on the host. It is gitignored and not in the repo. **VERIFY:** copy it into the SOP. If missing, the bot posts `Please welcome @member!`.
- Denials are sticky. A denied member who leaves and rejoins stays blocked until staff run `/app_reset`.
- Pending and approved applications are closed automatically when the member leaves.
- Captcha verification never expires and survives leave/rejoin.

**Application ID-verification ticket** ("Open Ticket" on a review card):

- **Channel:** `ticket-<username>` in `TICKET_CATEGORY_ID`. Visible to the applicant, the bot and the Staff role.
- **Greeting:** one picked at random from `data/ticket_greetings.json`. Every variant asks the applicant to photograph their military ID, VA card or DD-214, with a note showing their Discord username, today's date and branch, and everything else covered.
- **Close Ticket** (staff, reason required):
  1. Exports up to 1000 messages of **text only** to the ticket log channel. Bot messages and **photos are not saved**.
  2. Deletes the channel.
- Closing a ticket does **not** decide the application. It stays pending.

**Staff commands** (Manage Server):

| Command | Use |
|---|---|
| `/app_repost [channel]` | Post the Apply button |
| `/list_pending` | Queue view. Flags members who left; bulk "close departed" |
| `/app_reset user [reason]` | Clear any application to `closed`. The only way to undo a denial |
| `/verify_user member` | Mark captcha done (for members with DMs closed) |
| `/app_gaps [days] [since] [until]` | Joined but never verified / never applied / abandoned the form |
| `/refreshview message_id` | Re-attach dead buttons to a review card |
| `/remove_pending message_id` | Removes the card record only. The member stays blocked. Prefer `/app_reset` |

**Draft manual procedure (bot down):**

1. **Intake.**
   - Pin a notice in the landing channel: "Our bot is offline. DM a staff member or post in #<intake> to apply."
   - Assign an intake rota.
2. **Screen.** Check the profile: account creation date (flag under 30 days), avatar, join date, mutual servers.
3. **Collect** the six answers word for word, in DM or a manual ticket. Record them in the application log sheet (see step 7).
4. **ID verification ticket (if required):**
   - In the ticket category, create `ticket-<username>`, topic `Application of <display name>`.
   - Permissions: @everyone, View off. Applicant: View, Send, Read History. Staff role: View and Send.
   - Paste a greeting from `data/ticket_greetings.json`.
5. **Approve.** In Server Settings → Members → member:
   - add the branch role and `Verified`
   - remove `Pending Application`
   - set the nickname to `Name (pronouns)` (32 characters max; shorten pronouns first)

   Then DM: `Your application has been approved.` plus a reason if any. Post the `motd.md` welcome in the welcome channel.
6. **Deny.** Remove `Pending Application`. DM `Your application has been denied.` plus the reason.
7. **Record.**
   - Post in the ticket log channel: `Application approved/denied for @member by <you>. Reason: …`
   - Add a row to the application log sheet: user_id, submitted, status, decided_by, decided_at, reason, answers.
8. **Close the ticket.** Copy the text transcript to the ticket log channel. **Do not keep ID photos.** Delete the channel.

### 5.2 Support tickets (T1)

Separate from application tickets. Configured by `tickets.py:20-32`.

| Type | Category | Who can claim | Who can close |
|---|---|---|---|
| staff | Staff Tickets | Staff | Admin, Moderator, Staff |
| ember | Ember Tickets | Ember, Staff | Admin, Moderator, Staff |
| medic | Medic Tickets | Medic, Staff | Admin, Moderator, Staff |

Flow:

1. **Create.** The member clicks **Create Ticket** on the panel (`/setup_ticket_panel`), picks a type, and enters a title and description. The ticket is queued as OPEN.
2. **Notify.** If configured, the bot pings the type's role in `TICKET_WAITING_CHANNEL_ID`. The ping does not include the ticket contents.
3. **Claim.** Staff run `/viewtickets` and pick a ticket. The bot creates a private channel `<type>-<username>-<id>` for the opener, the type's role and the claimer, and marks the ticket CLAIMED.
4. **Close.** Close Ticket exports a CSV transcript (attachment links included) to `TICKET_LOG_CHANNEL_ID` and deletes the channel 5 seconds later.

Notes:

- Ember and Medic members can claim but **cannot close** their own tickets.
- If the log channel is unset or unreachable, **the channel is deleted with no transcript**.

**Draft manual procedure:**

1. Announce where to ask for help (a named contact or a help channel).
2. The handler creates `<type>-<username>-manual` in the matching category. Permissions: @everyone hidden; opener, type role and handler can view and send.
3. Work the ticket.
4. On close, copy the conversation and post a summary (type, opener, handler, outcome) to the ticket log channel.
5. Delete the channel.

### 5.3 Modmail (T1)

- **Inbound.** A non-staff user DMs the bot. The bot posts an embed in the modmail channel (author name and ID, text, attachments) and pings the Staff role. It confirms to the user: "Your message has been sent to staff."
- **Replies.** Staff answer with Discord's **Reply** on the forwarded message. The bot DMs the reply to the user as "Reply from <staff name>", showing the staff member's name and avatar. ✅ or ❌ marks delivery.
- **Gotcha:** *any* reply to a forwarded message goes to the user, including staff side-chat. Discuss in a thread.
- Modmail channel: `MODMAIL_CHANNEL_ID`. It defaults to a hardcoded ID and is **not in `.env_sample`**. **VERIFY** the live value.
- **When the bot is down,** DMs to it are lost permanently. They are not queued.

**Draft manual procedure:**

1. Post an announcement naming staff contacts for DMs.
2. For open modmail threads, get the user ID from the embed author line and DM the user from a staff account.
3. Post a one-line summary in the modmail channel so it stays the single record.

### 5.4 Self-assign roles (T2)

Two systems are live at once:

- **Current: `role_panels`.** Panels are posted with `/roles post`. A "Choose your roles" button opens a private picker.
  - Community/interest: multi-select, 14 roles.
  - Service branch: multi-select.
  - Name colour: exactly one.
  - Admins manage panels with `/roles add|remove|post|setup|panels` (Manage Roles).
- **Legacy: `role_menu`.** Dropdown menus and reaction-role messages from `data/role_menus.json` and `react_roles.json`.
  - Reactions added while the bot is down are **never** processed later.
  - Removing a reaction while the bot is down does not remove the role.

**Draft manual procedure:**

1. The member asks in a help channel or ticket.
2. Staff with Manage Roles add or remove the role (Members → member → Roles).
3. For colours, remove the existing palette colour first.
4. After an outage, compare the reaction lists on legacy react-role messages against role holders.

Long term, consider Discord's native Onboarding "Channels & Roles", which needs no bot.

### 5.5 Minecraft whitelist (T2)

- **Command:** `/whitelist username [java|bedrock]`.
- **How it works:**
  1. Looks up the UUID via Mojang (Java) or GeyserMC (Bedrock).
  2. Refuses if the Discord account or the MC account is already linked.
  3. POSTs to the bridge on the MC server.
  4. Records the link in `data/whitelist.db` and logs to the `BLACKBIRDLOGS_ID` channel.
- One account per Discord user. There is no self-service change, so changes go to staff.

**Draft manual procedure:**

1. Confirm the member's Discord identity and exact MC name.
2. On the MC console:
   - Java: `whitelist add <name>`
   - Bedrock: `fwhitelist add <gamertag>` (Floodgate). **VERIFY** this matches the server's Floodgate setup.
3. Log who / name / UUID / staffer in the log channel.
4. When the bot returns, add the link row so duplicate checks and the money role work:

   `INSERT INTO whitelist_links VALUES(<discord_id>,'<dashed-uuid>','<name>','<ISO time>');`

### 5.6 Resource submissions → Airtable (T2)

1. A member clicks **Submit a resource** (panel from `/resource panel`) and enters name, state (or National), address, phone/website and notes.
2. The bot cleans the input and posts a review card in `RESOURCE_REVIEW_CHANNEL_ID` (falls back to the staff review channel).
3. Staff pick the Airtable table and click Approve. The bot creates a row, or **updates an existing row that matches by name or website**, then DMs the submitter.
4. Deny DMs a polite no.

Airtable tables and their name columns:

| Table | Name column |
|---|---|
| Affirming Homeless Shelters | Shelter Name |
| Food Resources | Organization Name |
| Other Resources | Organization Name |
| Affirming Hospitals | Hospital Name |
| Mental Health Resources | Clinic Name |
| LGBTQ+ Centers | Center Name |
| Healthcare Resources | Clinic Name |
| National Help | Organization |

**Draft manual procedure:**

1. Collect submissions through an Airtable Form or a pinned message.
2. A staffer with Airtable access searches for an existing row (by name and website) before adding a new one.
3. Fill in:
   - **Location:** full state name(s), or "National". Never a city.
   - Address: street only.
   - Phone Number.
   - Website: full https URL.
   - Notes.
4. Never leave a row that has only a Location. The site cannot render it.
5. Annotate any still-pending Discord review card as "handled manually". Otherwise someone may approve it twice later.

### 5.7 Scheduled messages and reminders (T2)

- `/schedulemsg [channel]` uses a date picker and a message modal.
- `!remind @Role HH:MM text` schedules a role ping for today, or tomorrow if that time has passed.
- A loop checks every 30 seconds. The default timezone is `SCHEDULER_DEFAULT_TZ`, otherwise the container clock (likely UTC). **VERIFY.**
- There is **no list or cancel command.** Cancelling means SQL against `data/scheduled_messages.db`.

**Manual procedure:**

- Staff post time-critical announcements themselves.
- Use Discord Scheduled Events for event reminders.

### 5.8 Keyword alerts (T2)

- `/keyword alert add|remove|list` (Manage Messages).
- On a match, the bot posts to the rule's alert channel and pings the role named `Staff`.
- Rules live in `data/keyword_alerts.json`. **No rules are currently configured.**

**Manual fallback:** Discord AutoMod keyword or regex rules with "send alert to channel". This works whether or not the bot is up. Worth doing now regardless.

### 5.9 Anonymous feedback panels (T2)

- `/feedback_panel create|close|list` (Manage Server).
- Submissions are posted to a destination channel with no attribution, optionally after a random delay:
  - short: 1-10 minutes
  - long: 15-90 minutes
- **De-anonymization:** the submitter's identity is written to `feedback_audit.log` on the host (`/srv/rentron/state/feedback_audit.log`, mode 600). It is also inside state backups.
  - Only host admins can read it.
  - SOP must define who may read it and when.
- Submissions still inside their delay window when the bot stops are never delivered. They exist only in that log.

**Manual fallback:** an external anonymous form (for example Google Forms with sign-in and email collection off).

### 5.10 Automatic pruning (T2)

Two background jobs, both checking every 30 minutes:

| Job | Deletes | Where | Interval |
|---|---|---|---|
| Attachment prune | Whole messages that have attachments, older than one interval | Channel in `prune_schedule.json` (set by `/set_prune_config`) | Configured |
| Content prune | **All** messages older than 14 days, **pinned included** | `CONTENT_PRUNE_CHANNEL_ID` (has a hardcoded default) | Every 2 days |

Both post a CSV log of what they deleted. Discord has no native auto-delete, so the manual SOP is "let it wait": both jobs catch up when the bot returns.

**Warning:** `/set_prune_config` runs a prune immediately. `/content_prune_forcerun` deletes immediately.

### 5.11 Exit log and structural snapshots (T2)

- **Exit log.** Every leave, kick or ban posts an embed to `USEREXITLOGS`: name, ID, time in server. It does not tell the three apart.
  - Manual fallback: the native Audit Log covers kicks and bans only. Voluntary leaves are not logged natively.
- **Snapshots.** `/snapshot name` and a weekly automatic job write `snapshots/*.json` (roles, channels, overwrites) and post them to the snapshot log channel. `/restore name` recreates missing roles and channels by name.
  - Restore does not restore role positions, member role assignments, forum or stage channels, or overwrites for deleted roles.
  - Manual fallback: generate a native **Server Template** (Server Settings → Server Template) on a schedule.

## 6. Moderation and admin toolkit (reference)

Emoji-tool rows below describe the expanded workflow. Availability follows the
server's deployed release; `/clearemojis` is always dev-only. See the
[staff guide and CSV template](emoji-staff-guide.md) for current usage.

| Command | Permission | What it does | Destructive? |
|---|---|---|---|
| `/note add/list/edit/remove/search/export` | Manage Messages | Staff notes per member in `data/mod_notes.json` | Remove is a hard delete |
| `/massshadowgenerator file.json` | Ban Members | Mass ban from a JSON list (IDs, with a username fallback) | **Yes.** No confirmation (see section 11) |
| `/parse_zip file.zip` | Ban Members | Extract IDs and usernames from text dumps into banlist JSON/XLSX | No (posts PII publicly) |
| `/massmove from to` | Move Members | Move everyone between voice channels | No |
| `/purgechannel confirm …` | Administrator | Delete non-pinned messages (CSV log), or "nuke" mode: clone and delete the channel | **Yes.** Irreversible |
| `/regexscan file.json` | Administrator | Regex search of all channel history → CSV | No (heavy) |
| `/trace_act days log_channel` | Administrator | Inactivity report CSV. No kicks | No |
| `/attach_search channel …` | (see section 11) | Attachment search → CSV | No |
| `/highriskroster*` (6 commands) | Administrator | Welfare roster: view, add, edit, remove, notes | Sync **overwrites notes** |
| `/snapshot`, `/restore` | Administrator | See 5.11 | Restore creates |
| Prune commands | Administrator | See 5.10 | **Yes** |
| `/say` | Manage Messages or `Staff` | Post as the bot | No |
| `/yoink` | Manage Expressions | Private preview/import from pasted emoji, raw IDs/CDN links, messages, CSV or server ID | Creates emoji after confirmation |
| `/importemoji` | Manage Expressions | Copy custom emoji from a message; shares `/yoink`'s preview and duplicate protection | Creates emoji |
| `/clearemojis` | Manage Expressions | Dev-only custom library clearing with pinned bot/server guards | **Yes**, private Delete all confirmation |
| `/clearleaderboard` | Administrator | Wipe XP | Yes |
| `/restart_bot` | Role named Admin, S6 Professional or Staff | Re-exec the process | Availability |
| `/sync` | Administrator | Global sync. Effectively a no-op (commands are guild-synced) | No |
| `/botstats`, `/help`, `/privacy` | Anyone | Uptime, latency and member counts / command list / privacy policy | No |

High-risk roster notes:

- Data is plaintext JSON under `riskroster/` on the host.
- Menus show only the first 25 entries.
- Running `/highriskroster` sync rewrites entries from `data/High Risk TMH.xlsx` and **deletes their journal notes**.
- The spreadsheet should stay the system of record. Back up `riskroster/` before any sync.

## 7. Community, engagement and novelty features

| Feature | Commands | Notes |
|---|---|---|
| XP / levels | `/leaderboard`, `/xp_optout`, `/xp_optin` | 5-15 XP per message, 60 s cooldown, level every 500 XP. Staff excluded. Grants no roles |
| Colour roles | `/rolecolor`, `/resetcolor` | Creates a personal `clr-<userid>` role. Overlaps with the colour panel |
| MC top-money role | (loop, 90 s) | Syncs a role to the top 10 balances from `MC_TOP_MONEY_FILE`. **If that file is missing or empty, it strips the role from everyone** |
| Member metrics | `/unique_users`, `/backfill_mee6_logs` | Join/leave intervals for unique-member counts |
| Calendar | `/calendar [month]` | Google Calendar via service account. Public reply |
| Out of office | `/outofoffice` | Bot replies when an away member is mentioned. Never expires |
| Auto-responses | (on message) | `responses.json`. Joke content. Pattern-style triggers do not actually match |
| Drills | `/drill start/inject/action/end/report` | Tabletop incident rehearsal for staff. Touches no real systems |
| Deadweight | `/deadweight scan/sunset/report` | Usage statistics to find unused commands. "Sunset" only warns users |
| Music / TTS | `/play` etc., `/tts` | No permission checks. TTS interrupts music |
| Encode / GPG | `/encode`, `/decode`, `/gpg_*`, `/exportkey`, `/rotatekey` | Novelty. Keys stored plaintext server-side |
| VSP | `/vsp` | Army separation-pay calculator |
| GitHub issue | `/gitissue` | Anyone can file an issue with the bot's token |
| Commit announcements | (startup) | Cannot work in Docker (no `.git`, no git binary) |

## 8. Background jobs

Full detail (timings, state files, startup sequence, CI/CD, risks): `docs/rentron-scheduled-jobs.md`.

| Job | Interval | Effect |
|---|---|---|
| Attachment prune | 30 min check | Deletes per schedule |
| Content prune | 30 min check, runs every 2 days | Deletes messages older than 14 days in the content channel |
| Auto snapshot | 30 min check, runs every 7 days | Writes and posts snapshot JSON. No retention limit |
| Scheduler dispatch | 30 s | Sends due scheduled messages (10 per tick) |
| Drill injects | 10 s | Delivers drill injects |
| MC money role sync | 90 s | Adds/removes the top-money role |
| Shell session timeout | 60 s | Only if the shell cog is enabled |
| Bug reporter | continuous | Posts repeated errors to the bug channel |

## 9. Data stores

All under `/srv/rentron/state` on the VM. Container paths are relative to `/state`; `data/` means `/state/data`.

| File | Contents | Sensitivity |
|---|---|---|
| `applications.db` | applications, pending cards, application tickets, form sessions, captcha | Member PII (application answers) |
| `tickets.db` | Support ticket queue | Member issues |
| `xp.db` | XP and opt-outs | Low |
| `modmail_threads.json` | Forwarded message → user map | Low |
| `feedback_audit.log` | **Identity behind every anonymous submission** | High |
| `riskroster/*.json`, `data/High Risk TMH.xlsx` | Welfare roster and notes | **Very high** |
| `data/mod_notes.json` | Staff notes on members | High |
| `data/whitelist.db` | Discord ↔ MC account links | Low |
| `data/resources.db` | Resource submission queue | Low |
| `data/role_panels.db`, `data/role_menus.json`, `data/react_roles.json`, `data/color_roles.json` | Panel definitions | Low |
| `data/scheduled_messages.db` | Pending scheduled posts | Low |
| `data/feedback_panels.db` | Panel config (no identities) | Low |
| `data/keyword_alerts.json`, `data/out_of_office.json`, `data/ticket_greetings.json`, `responses.json`, `motd.md` | Config / content | Low |
| `data/member_history.db`, `data/usage_log.db`, `data/command_log.json`, `data/drills.db` | Metrics and logs | Medium (user IDs) |
| `snapshots/*.json` | Server structure and permissions | Medium |
| `user_keys.json`, `gpg_users.json`, `.gnupg/` | Encode feature keys | Medium |
| `data/yt_cookies.txt` | Live Google login for music | High (use a throwaway account) |

Backups: `docs/deployment.md` describes a stop, tar, start archive into `/srv/rentron/backups` (mode 700). Archives contain everything above, so treat them at the highest sensitivity level in the table.

## 10. Outage and recovery behavior

### 10.1 What happens while the bot is down

- Members who join get no verification DM.
- Every button, select and modal fails with "This interaction failed".
- DMs to the bot (modmail) are lost.
- Reactions on legacy react-role messages are ignored, and never processed later.
- No XP, metrics, exit log or keyword alerts. None of these catch up.

### 10.2 What happens when it comes back (reconciliation checklist)

1. **Scheduled messages.** Everything overdue posts at once, 10 every 30 seconds.
   - Decide first whether you want that.
   - To cancel the backlog: stop the container, then delete overdue rows from `data/scheduled_messages.db`.
2. **Pruning.** Both prune jobs run on the first check (within about 30 minutes).
3. **Applications.**
   - Pending review cards get their buttons back. If the database was lost, the bot rebuilds the last 200 messages' worth from the staff review channel.
   - Members handled by hand during the outage have no record. They can press Apply again; approving again just re-applies roles.
   - Run `/app_gaps since:<outage start>` to find people who joined during the outage.
   - Run `/verify_user` for anyone whose DMs are closed.
4. **Resource review cards** posted before the restart **do not get their buttons back** (bug). Handle them in Airtable by hand.
5. **Delayed feedback submissions** in flight at shutdown are lost. They are recoverable only from `feedback_audit.log` (de-anonymizing; restricted).
6. **Panels.** Panels whose message IDs were stored only on a lost host must be re-posted:
   - `/roles post`
   - `/setup_ticket_panel`
   - `/app_repost`
   - `/resource panel`
   - `/feedback_panel create`
7. **MC whitelist.** Back-fill `whitelist_links` rows for anyone whitelisted by hand.
8. **Legacy react roles.** Audit reactions against role holders.

### 10.3 Total loss of the bot (host gone, no backup)

What survives in Discord:

- every role, channel and message
- review cards (as plain messages)
- ticket and application logs
- snapshot JSONs posted to the snapshot log channel

What is lost:

- every item in section 9
- most importantly: application history (who was denied), the support ticket queue, mod notes, the risk roster journal, whitelist links, and scheduled posts

Mitigation:

- Off-host backups of `/srv/rentron/state`, already called for in `docs/deployment.md`.
- An exported copy of `motd.md` and `ticket_greetings.json` attached to the SOPs.

## 11. Risks and defects found during review

Not SOP content. Listed so they can be triaged separately, roughly most serious first.

1. **`/botpython`: resolved in `185db72`.** The command and the unused exec toolkit were removed, and `tests/test_no_discord_python.py` guards against them being reintroduced.
2. **`/massshadowgenerator`** mass-bans with no dry run or confirmation. Its username substring fallback can ban the wrong person. The audit log does not record who ran it.
3. **`/purgechannel` nuke mode** deletes the channel with no content log. Non-nuke mode posts deleted content publicly in the invoking channel.
4. **Name-based authorization: resolved in v0.2.1** for staff/operator checks (now `STAFF_ROLE_ID`, permissions or `BOT_OPERATOR_ROLE_IDS`). Ember/Medic ticket tiers still match by name. Previously gated `/restart_bot`, `/blackbird`, `/say`, ticket closing and others. Anyone able to create or rename a role to one of those names gains those powers.
5. **`/attach_search`** checks permissions in the invoking channel, not the target channel, so it can leak private-channel attachment links.
6. **Scheduler:** any member who can talk in a channel can schedule bot posts or role pings there, with no mention restrictions.
7. **High-risk roster:** sync wipes journal notes, the 25-entry menu cap hides entries, and the data is plaintext.
8. **Support tickets:**
   - A missing log channel means the channel is deleted with no transcript.
   - Ember and Medic cannot close their tickets.
   - Claiming is not atomic.
9. **Resource review buttons** die on restart. Matching by name or website can overwrite the wrong Airtable row.
10. **MC money role:** an empty or missing money file strips the role from everyone. An unset path logs an error every 90 seconds.
11. **Content prune** has hardcoded default channel IDs, deletes pinned messages, and runs without explicit configuration.
12. **`/set_prune_config`** has a destructive side effect: it prunes immediately.
13. **`/gitissue`: staff-only since v0.2.1.** `/botstats` now reports only bot metrics (uptime, latency, counts).
14. **Dormant dangerous code: removed in v0.2.1** (`massdata`, `dblookup`, `signal_handler`, and the `ssh.py` DM shell).
15. **Minor:**
    - `WELCOME_CHANNEL_ID=0` blocks the XP-channel fallback.
    - `/cookies` crashes after saving (missing `import logging`).
    - XP opt-outs still appear on the leaderboard.
    - Auto-response pattern triggers never match.
    - Commit announcements cannot run in Docker.
    - `/sync` is a no-op.
    - Two self-role systems and two colour systems run in parallel.

## 12. Proposed SOP series

In priority order:

1. **SOP-01 Onboarding without the bot:** intake, screening, ID ticket, approve/deny, records (from 5.1).
2. **SOP-02 Support tickets and modmail without the bot** (5.2, 5.3).
3. **SOP-03 Role management by hand:** self-roles, branch and colour roles (5.4).
4. **SOP-04 Bot outage response:** detect (container health, bug channel), communicate (member notice template), triage, restart or roll back (`docs/deployment.md`).
5. **SOP-05 Bot recovery reconciliation:** the section 10.2 checklist.
6. **SOP-06 Minecraft whitelist by hand** (5.5).
7. **SOP-07 Resource directory maintenance in Airtable** (5.6).
8. **SOP-08 Announcements and reminders without the scheduler** (5.7).
9. **SOP-09 Safety tooling without the bot:** AutoMod rules, native bans, audit log, server templates (5.8, 5.11, section 6).
10. **SOP-10 Sensitive data handling:** feedback audit log access, risk roster, mod notes, backups.

## 13. Open questions to verify before writing SOPs

- [ ] Who or what grants the `Pending Application` role?
- [x] `motd.md`: the old instance is not accessible, so the original welcome text is lost. In the container the default path is `/app/motd.md`. That path is inside the image, and the file is gitignored, so it is never present. The bot therefore posts `Please welcome @member!` until `MOTD_FILE=/state/data/motd.md` is set in `/srv/rentron/.env` and that file is created. Placeholders: `{member}`, `{name}`, `#channel-name`. The SOP should define the welcome text itself.
- [ ] Is `TICKET_GREETING_IMAGE` set? The greetings reference "the example below".
- [ ] Live values of `MODMAIL_CHANNEL_ID`, `SCHEDULER_DEFAULT_TZ`, `CONTENT_PRUNE_CHANNEL_ID`, `SNAPSHOT_LOG_CHANNEL_ID`, and `MC_TOP_MONEY_FILE`. Some of these have hardcoded defaults and are not in `.env_sample`.
- [x] Shell cog removed in v0.2.1; `SHELL_ALLOWED_USER_ID` is no longer read.
- [ ] Is `BOT_CONTROL_TOKEN` set? If not, the external application/decision API and the music portal are effectively off. Is anything external (a web application form) expected to call `/applications/submit`?
- [ ] Minecraft: where the whitelist bridge runs, and the correct Bedrock/Floodgate console command.
- [ ] Which legacy role menus and react-role messages are still posted in the server.
- [ ] Whether the Staff role's category permissions let staff type in application tickets. The bot only grants View.
