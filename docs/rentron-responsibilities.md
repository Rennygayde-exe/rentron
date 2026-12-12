# What Rentron does while it is running

Source: code at commit `5be1c82`. Lists only features the running bot actually loads. Files that are in the repo but never loaded are excluded.

For architecture, data stores, outage behavior and known defects, see `rentron-overview.md`.

Some features are fully automatic: the bot acts on an event or a timer with no one asking. The rest only happen when someone runs a command or presses a button. In the sections below, "Automatic" lists the first kind and "On request" the second.

---

## 1. Member onboarding and verification

Rentron is the front door of the server. It decides who gets in.

**Automatic**
- DMs every new member a "Welcome to TMH" verification message with a **Verify** button.
- Verify asks a simple math question, then records the member as human-verified.
- Closes a member's pending or approved application when they leave the server.
  - A denial is kept on record even after the member leaves.

**Member-facing**
- **Apply** button: sends the application form by DM. It refuses if the member:
  - has not verified,
  - already has an application pending, approved or denied, or
  - is on cooldown.
- The application form asks for:
  - preferred name
  - pronouns
  - referral source
  - who invited them
  - community connection
  - branch: Army, Navy, Marines, Air Force, Coast Guard, Space Force or Family
  - status: Current, Former or DEP/Future Warrior

**Staff-facing**
- Posts each submitted application to the staff review channel. The card includes screening signals:
  - account age, flagged if under 30 days
  - when they joined the server
  - whether they have a default avatar
  - whether the inviter they named matches a real member
- Review card buttons:

  | Button | What it does |
  |---|---|
  | Approve | Grants the branch role and Verified. Removes Pending. Sets the nickname to `Name (pronouns)`. DMs the applicant the decision and reason. Posts a welcome in the welcome channel. Logs the decision and a CSV to the ticket log channel. |
  | Deny | Removes Pending. DMs the applicant the decision and reason. Logs the decision. |
  | Open Ticket | Creates a private `ticket-<username>` channel for the applicant and Staff, and posts the ID-verification greeting. |
  | View Application | Shows the full record privately. |

- Ticket **Close** button (staff): exports the text transcript to the ticket log channel, then deletes the channel.
- Staff commands:

  | Command | What it does |
  |---|---|
  | `/app_repost` | Posts the Apply button. |
  | `/list_pending` | Shows the queue, flags applicants who have left, and can close them in bulk. |
  | `/app_reset` | Clears an application, including a denial. |
  | `/verify_user` | Manually verifies a member whose DMs are closed. |
  | `/app_gaps` | Finds members who joined but never verified, never applied, or never finished the form. |
  | `/refreshview` | Repairs dead buttons on a review card. |
  | `/remove_pending` | Removes a card's record. |

- On every restart, re-attaches buttons to pending review cards. Rebuilds missing records from the staff review channel's history.

Welcome message: the text comes from the file named by `MOTD_FILE`. In the container, the default (`/app/motd.md`) does not exist, so until `MOTD_FILE` points at a real file (for example `/state/data/motd.md`), the bot posts `Please welcome @member!`.

## 2. Support tickets

- **Create Ticket** panel (posted with `/setup_ticket_panel`): a member picks a type and describes the issue. The ticket is queued.

  | Type | Who can claim it |
  |---|---|
  | Staff | Staff |
  | Ember | Ember, Staff |
  | Medic | Medic, Staff |

- Pings the matching role in the ticket waiting channel when a ticket arrives.
- `/viewtickets`: the handler picks an open ticket and claims it. The bot creates a private channel for the member, the role and the handler.
- **Close Ticket** (Admin, Moderator or Staff only): posts a CSV transcript to the ticket log channel, then deletes the channel.

## 3. Modmail

**Automatic**
- Forwards any DM from a non-staff user into the modmail channel and pings Staff.
- Confirms receipt to the user.

**Staff**
- Staff answer by using Discord's **Reply** on the forwarded message. The bot relays the reply to the user's DMs and marks it delivered (✅) or failed (❌).

## 4. Roles

- **Role panels** (current system): a "Choose your roles" button opens a private picker. There are three panels:
  - Community & Interests: pick any number.
  - Service Branch: pick any number.
  - Name Colour: pick one.

  Admins manage panels with `/roles setup | add | remove | post | panels | migrate`.
- **Legacy role menus** (older system, still active):
  - dropdown menus built with `/rolemenu`
  - reaction-role messages built with `/reactrole`. Adding a reaction grants the role and removing it takes the role away.
- **Personal colour**: `/rolecolor` creates or recolours a personal `clr-<id>` role. `/resetcolor` removes it.
- **Automatic**: keeps the "top money" role in sync with the Minecraft top-10 balances, every 90 seconds.

## 5. Moderation and safety

**Automatic**
- **Exit log**: posts every leave, kick or ban to the exit-log channel. The post includes the member's name, ID and time in the server.
- **Keyword alerts**: posts matching messages to an alert channel and pings Staff. Staff manage the rules with `/keyword alert add | remove | list`.

**On request**
- **Moderation notes**: `/note add | list | edit | remove | search | export` keeps private staff notes per member.
- **Mass actions**:

  | Command | What it does |
  |---|---|
  | `/massshadowgenerator` | Bans everyone on an uploaded JSON list. |
  | `/parse_zip` | Builds that ban list from a zip of text dumps. |
  | `/massmove` | Moves everyone from one voice channel to another. |

- **Channel cleanup**: `/purgechannel` either deletes non-pinned messages or recreates the whole channel. `/cleanup_exit_buttons` is a one-time cleanup of old exit-log buttons.
- **Investigation reports** (each produces a CSV):

  | Command | What it reports |
  |---|---|
  | `/regexscan` | Pattern search across all channel history. |
  | `/trace_act` | Inactive members. |
  | `/attach_search` | Attachments by name, type, size or author. |

- **High-risk roster**: admin-only welfare roster. Admins can view, add, edit and remove entries and keep journal notes on each. It syncs from the source spreadsheet.

## 6. Content retention (automatic)

| Job | What it deletes | When it runs |
|---|---|---|
| Attachment prune | Messages that have attachments, older than the configured interval | On the schedule set with `/set_prune_config` |
| Content prune | Every message older than 14 days in the content-prune channel | Every 2 days |

- Both jobs post a CSV of what they deleted to a log channel.
- Manual commands:
  - `/prune`, `/forcerun`, `/prune_attachments`, `/next_prune`
  - `/content_prune_forcerun`, `/content_prune_next`

## 7. Server backup

- **Automatic**: once a week, saves a snapshot of the server's roles, channels and permission overwrites, and posts the JSON to the snapshot log channel.
- `/snapshot name` takes a snapshot on demand.
- `/restore name` recreates roles and channels that are missing from a snapshot.

## 8. Community resources directory

- **Submit a resource** panel (posted with `/resource panel`): members submit a name, state, address, contact details and notes.
- The bot cleans up the submission and posts a review card for staff.
- Staff choose the Airtable table and approve. The bot creates or updates the Airtable row, which feeds the public resource map on themilitaryhub.org. It then DMs the submitter.
- Deny DMs the submitter.
- `/resource tables` lists the available tables.

## 9. Anonymous feedback

- `/feedback_panel create | close | list`: staff post a feedback box that delivers to a separate channel.
- Submissions are posted with no attribution, optionally after a random delay.
- The bot has rate limits, a duplicate check and a minimum length.
- The submitter's identity goes only to a restricted audit log on the host.

## 10. Announcements and scheduling

- `/schedulemsg`: schedule a message to a channel for a date and time.
- `!remind @Role HH:MM text`: schedule a role ping for later today, or tomorrow if that time has passed.
- **Automatic**: checks every 30 seconds and sends any messages that are due.
- `/say`: staff post a message, optionally with files, as the bot.

## 11. Minecraft

- `/whitelist username [java|bedrock]`: looks up the account's ID, adds it to the server whitelist, records the Discord↔Minecraft link, and logs it.
- Each Discord account can link only one Minecraft account. Changes go through staff.

## 12. Engagement

- **XP** (automatic):
  - 5-15 XP per message, with a 60-second cooldown.
  - A new level every 500 XP. Level-ups are announced in the XP channel.
  - Staff are excluded.
- XP commands: `/leaderboard`, `/xp_optout`, `/xp_optin`. Admins can reset it with `/clearleaderboard`.
- **Calendar**: `/calendar [month]` shows events from the Google Calendar.
- **Out of office**: `/outofoffice`. While it is on, the bot replies with your away note whenever someone mentions you.
- **Auto-responses** (automatic): canned replies to certain words, from `responses.json`.
- **Music**: `/play` plus queue and voice controls.
- **TTS**: `/tts`, `/tts_voices`.
- **Custom emoji tools (current expansion is on dev; production rollout pending):**
  `/yoink` previews imports from pasted emoji, raw IDs/CDN links, messages, CSV, or
  a server ID. `/importemoji` remains compatible for messages. Both need Manage
  Expressions. Private confirmation, animation, name conflicts, capacity and
  persistent duplicate protection are shared on dev. `/clearemojis` clears the
  dev library only after a separate destructive confirmation; it is never a
  production command. See the [staff guide](emoji-staff-guide.md) and
  [CSV template](templates/emoji-import-template.csv).
- `/vsp`: Army separation-pay calculator.
- `/encode`, `/decode` and the GPG key commands.

## 13. Staff tooling and metrics

- **Member metrics** (automatic):
  - records every join and leave
  - `/unique_users` counts distinct members in a date range
  - `/backfill_mee6_logs` imports older history from MEE6 logs
- **Usage tracking** (automatic): records which commands and auto-responses get used.
  - `/deadweight scan | report` finds unused features.
  - `/deadweight sunset` warns users that a feature is going away.
- **Drills**: `/drill start | inject | action | end | report` runs tabletop incident-response rehearsals for staff, then produces a debrief.
- `/gitissue`: file a GitHub issue against the bot's repo.
- `/help`, `/botstats`, `/privacy`, `/sync`, `/restart_bot`.

## 14. Operations (automatic)

- **Error reporting**: posts repeating errors to the bug-report channel.
- **Startup checks**: if startup fails, the bot shuts itself down so the container restarts.
- **Status alerts**: posts "Bot started and ready" to the status channel (webhook) after every start. The deploy pipeline posts "Production deploy healthy" after each release.
- **Scheduled jobs**: see `rentron-scheduled-jobs.md` for every timer, its schedule and its effects.
- **Health check**: the local control API (`127.0.0.1:8765`) is the container's health check. It also serves the optional application/decision API, the music portal and the Pentagon Pizza page. The API endpoints need `BOT_CONTROL_TOKEN`; without it, every API request is refused.
