<p align="center">
  <img src="https://img.shields.io/badge/python-3.11+-blue?style=for-the-badge&logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/discord.py-2.7.1-5865F2?style=for-the-badge&logo=discord&logoColor=white">
  <img src="https://img.shields.io/badge/platform-linux-brightgreen?style=for-the-badge&logo=linux&logoColor=white">
  <img src="https://img.shields.io/badge/license-MIT-purple?style=for-the-badge">
</p>

<h1 align="center">Rentron</h1>

<p align="center">
  A Discord bot for member onboarding, moderation, ticketing and OSINT.
</p>

---

## Features

| Area | What it does |
|---|---|
| **Applications** | DM-based application flow with staff review, approve / deny / open-ticket actions and pending tracking |
| **Tickets** | Private channels created on demand, with transcript export |
| **Verification** | Captcha gate on join, backed by a persistent view |
| **Moderation** | Kick, ban, timeout, audit log access, mass actions, keyword alerts, regex history search |
| **Roles** | Self-service role panels, reaction role menus and per-member colour roles |
| **XP** | Message-based levelling with cooldowns, leaderboard and opt-out |
| **Feedback** | Anonymous submission panels |
| **OSINT** | Optional [Blackbird](https://github.com/p1ngul1n0/blackbird) integration with argument passthrough |
| **Media** | Music playback (yt-dlp + FFmpeg) and TTS via edge-tts |
| **Encryption** | Fernet encode / decode with PGP-wrapped output and per-user GPG key linking |
| **Scheduling** | Scheduled messages, content pruning and guild snapshots |
| **Calendar** | Google Calendar view via a service account |
| **Minecraft** | Whitelist management and top-balance role sync |
| **Resources** | Airtable-backed resource directory with a submission flow |
| **Emoji** | `/yoink` previews custom emoji imports from pasted emoji/raw IDs/CDN links, messages, CSV, or a server ID, and exports server emoji as editable CSV; `/importemoji` remains available |

## Importing custom emoji

**v0.2.0 rollout:** CSV export and configurable import limits are deployed in
**tmh_dev**, where the active item limit is **75**. Production's environment is
prepared for **250** items per CSV, pasted or message request; that setting and
CSV export become active when the v0.2.0 production release deploys. Confirm the
production image, health and active setting before announcing availability in
TMH. `/clearemojis` remains dev-only, including after production promotion.
See the [staff guide](docs/emoji-staff-guide.md),
[CSV template](docs/templates/emoji-import-template.csv), and
[production staff post](docs/emoji-staff-post-prod.md) (publish after deployment).
For the CSV export update, use the [short staff announcement](docs/emoji-csv-update-staff-post.md).
The earlier [dev testing post](docs/emoji-staff-post.md) is also retained.

Run `/yoink` in the destination server with **exactly one** of `emojis`, `message`,
`csv`, or `server_id`. Both you and the bot need **Manage Expressions**. Every import starts with
a private preview listing source IDs, proposed names, animation, skips and rejected
items. Only you can click **Import** or **Cancel**. Cancel or a two-minute preview
timeout creates nothing. A bot restart invalidates pending previews; run the command
again. Import rechecks permissions, names, duplicates and separate static/animated
capacity. If the preview name becomes occupied, run a fresh preview for that item.

Examples (replace the example IDs with real Discord IDs):

```text
/yoink emojis:123456789012345678 name:hello
/yoink emojis:123456789012345678, 123456789012345679, 123456789012345680
/yoink emojis:<:wave:123456789012345678> name:hello
/yoink emojis:<:wave:123456789012345678> <a:dance:123456789012345679>
/yoink emojis:https://cdn.discordapp.com/emojis/123456789012345678.png
/yoink emojis:https://cdn.discordapp.com/emojis/123456789012345678.png https://cdn.discordapp.com/emojis/123456789012345679.gif
/yoink message:https://discord.com/channels/111111111111111111/222222222222222222/333333333333333333
/yoink message:333333333333333333 channel:#emoji-source
/yoink csv:<attach emoji-list.csv>
/yoink server_id:223456789012345678
/yoink server_id:223456789012345678 export_csv:true
```

Pasted lists may use spaces, commas or newlines and may mix raw emoji IDs, custom
emoji and CDN links. Raw IDs must contain 15–25 ASCII digits; a single pair of angle
brackets is optional. The bot builds the image URL automatically. `name` only applies to a single
pasted item, before deduplication. Image links must use HTTPS on `cdn.discordapp.com`
or `media.discordapp.net` with an `/emojis/ID.png`, `.gif`, `.webp`, `.jpg` or `.jpeg`
path. Animation is detected from the image bytes, so a `.png` URL can still import
the original animated emoji. Message mode scans custom emoji in text, embed text
(including fields, footer and author), and reactions. Both you and the bot must have
View Channel and Read Message History in the source channel, and membership for a
private thread unless Manage Threads permits access. Cross-server message links
require both of you to be members of that source server.

With `server_id`, the bot fetches the source server's **current** emoji list if it
belongs to that server. Otherwise it tries Discord's official [guild preview
endpoint](https://docs.discord.com/developers/resources/guild#get-guild-preview),
which exposes emoji for Discoverable servers. A failed member-server lookup also
tries this fallback. If neither route is accessible, the private error suggests
pasted emoji, CDN links, or CSV. Server mode doesn't require you to belong to the
source. `name` and `channel` cannot be used with `server_id`.

The server preview identifies the source name/ID, total/static/animated emoji,
duplicates and destination static/animated slots available at preview time. It
includes **all discovered emoji**, beyond the configured item limit for other inputs, and
imports every ready item you confirm. Names and animation use the same validation,
name-conflict suffixes and image-data checks. Empty sources show zero counts and
an explanation without an Import button.
If Discord identifies a source as animated but its GIF is unavailable, the item is
rejected for retry instead of importing a static PNG fallback.

Large servers may need several runs because capacity and time/rate limits still
apply. Every item is accounted for in the private report, including deferred
images and interrupted creates. Rerun the same `server_id` to continue; successful
imports are skipped through the stored mappings. A persistent preparation cursor,
separate for each destination/source server pair, rotates past attempted images
so slow or failing early images cannot permanently block later sources. Cancelling
a preview creates nothing, though the preparation cursor may advance. Freeing
destination slots allows previously capacity-limited items to become eligible.

To choose only some emoji from a server, run
`/yoink server_id:<source-server-ID> export_csv:true`. The bot privately attaches
`emoji-<server-ID>.csv` containing the full discovered list, sorted by name then
ID, with each emoji's Discord CDN URL and original name. Animated emoji use `.gif`
URLs; static emoji use `.png`. Discovery has the same bot membership or
Discoverable preview requirements as server import. Export uses metadata only,
so it creates no emoji and does not advance import progress. An empty server
returns a header-only CSV.

Delete rows you do not want, optionally edit the names, keep the `url,name`
header, and save as UTF-8 CSV. Upload the edited file with `/yoink csv:` and
review its normal private preview before confirming. The export includes the
whole catalog even when it is larger than the upload limits; split your edited
selection into files within the configured item limit and 64 KiB each.
`export_csv:true` requires `server_id` and cannot be combined with other inputs,
`name`, or `channel`. Both you and the bot still need Manage Expressions.

CSV attachments must be UTF-8, at most 64 KiB, with exactly these headers (either
order). Each nonblank row contains one Discord emoji CDN URL and a name:

```csv
url,name
https://cdn.discordapp.com/emojis/123456789012345678.png,wave
https://cdn.discordapp.com/emojis/123456789012345679.gif,
```

The [CSV template](docs/templates/emoji-import-template.csv) contains format examples.
Replace its sample URLs with real emoji CDN URLs or delete unused sample rows before
uploading; its example IDs are placeholders. Keep the header and save as UTF-8 CSV.

A blank CSV name, raw ID or pasted CDN link uses `emoji_<source-ID>`. Names are sanitized
to 2–32 ASCII letters, digits or underscores; a name with no usable characters is
rejected. Conflicts use deterministic `_2`, `_3`, … suffixes. Invalid CSV rows are
identified by row number in the preview; Import confirms only valid ready rows.
Malformed headers/CSV reject the submission. Pasted, message and CSV requests allow
at most 50 items each by default; server-ID discovery considers the full fetched list.

Operators can change the per-request limit with `EMOJI_IMPORT_MAX_ITEMS` in the
bot's environment file, for example:

```dotenv
EMOJI_IMPORT_MAX_ITEMS=250
```

The setting accepts integers from 1 through 1000 and is read from the process
environment when the emoji command cog loads. Restart the bot after editing its
environment file; Docker deployments must recreate the container to load the change.
An unset value defaults to 50; invalid values log a warning and fall back to 50.
It applies consistently to pasted, message and CSV inputs, including
`/importemoji`. The export response shows the active upload limit. Full-server
imports and exports always consider the whole discovered list. Larger batches
still use the same 64 KiB CSV size limit, work budgets, rate handling and Discord
capacity checks, so raising the item limit does not guarantee every item can be
imported in one run. Configure development and production independently.
For this rollout, development uses `75` and production is configured to use `250`
when the feature release deploys. These host settings do not change the default
of `50` in the sample environment files. Catalog downloads include all discovered
emoji; the configurable limit governs import submissions.

Images must be at most 256 KiB. Large private reports are attached as text so every
item remains visible. Preview preparation and creation each have a two-minute work
budget for the command's wait; slow CDN responses or Discord rate limits may require
a smaller batch. If an accepted creation is still in flight at the deadline, it may
finish in the background. The server stays locked until that request settles and
its successful mapping is saved; remaining items stop. A private result update follows
when possible. This also avoids cancelling discord.py while it holds a global
rate-limit gate.
Individual failures preserve successful imports and appear in the final counts.

`/importemoji message:<link-or-ID> channel:<optional-channel>` uses the same preview
and import logic. A bare message ID defaults to the current channel for both commands.

Duplicate identity is tracked per destination server in `data/emoji_imports.db`,
inside the existing persistent container state, along with server preparation
cursors. Keep this database in state backups.
Sources already in the server or mapped to an existing imported emoji are skipped;
deleting the mapped destination permits reimport. Matching names alone never prove
a duplicate. Concurrent imports for a server are serialized; a busy confirmation
asks you to retry. Mappings are saved after each successful creation. Discord and
SQLite cannot commit atomically: a crash, disk failure, or uncertain network timeout
around creation may leave an unmapped emoji. The result warns when this is detected;
check server emoji before retrying an uncertain source.

For development validation, use Rennybot_Dev in tmh_dev and
check slash-command sync/headroom, all four input modes, joined-server and Discoverable
server discovery, static and animated imports,
Cancel/timeout, permission denial, duplicate skips and delete/reimport. Confirm restart
persistence and private result visibility. Production merge/deployment stays with Stephanie.

### Clear the dev emoji library

In **tmh_dev**, run `/clearemojis` to preview clearing all custom static and animated
emoji. Both you and Rennybot_Dev need **Manage Expressions**. The private preview
shows the server and counts; only its initiating user can choose **Delete all** or
**Cancel**. Deletion cannot be undone. Cancel or a two-minute preview timeout deletes
nothing. An empty library gets an informational response.

This command is registered only for the pinned dev bot and server. The bot identity,
dev configuration, target server and emoji ownership are checked before deletion;
it cannot be used to clear the production server. There is no target-server option.

Clearing shares `/yoink`'s server lock. Wait for any pending import or clear to settle
before trying again. Confirmation rechecks permissions and the live library; if new
emoji appeared, start a fresh preview. Only approved emoji are deleted. A two-minute
work deadline or rate limit can leave items for another run, and an accepted deletion
may settle later in the background while the server remains locked. Private per-item
results and a late update report what happened; large reports are attached as text.

Import mappings and preparation cursors are retained. `/yoink` can reimport a source
once its mapped destination emoji has been deleted; failed/surviving deletions keep
their duplicate protection. Deploying this command does not itself clear any emoji.

## Layout

```
bot.py        Core: client, startup wiring, control API
commands/     Cogs, one per feature area
utils/        Shared helpers
tools/        Standalone maintenance scripts
deploy/       Compose definitions, preflight, release, and dev server tools
docs/         Operations guides and current-session handoff
web_assets/   Ticket verification example image
data/         Runtime state and config (gitignored)
```

## Requirements

- Python 3.11+
- FFmpeg (for music)
- GPG (for encode / decode)
- Blackbird (optional, for OSINT)

## Setup

```bash
git clone https://github.com/TheMilitaryHub/rentron.git
cd rentron

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env_sample .env
```

Fill in `.env` using `.env_sample`. Production also needs the application review,
ticket, and role IDs listed in the [deployment guide](docs/deployment.md). Run its
preflight before connecting a token to a new host.

Set roles by ID rather than name. Without an ID the bot falls back to matching on role name, and it
refuses to act when the name is ambiguous.

```bash
python bot.py
```

## Container development and deployment

Work on the `local` branch and promote code through pull requests to `dev`, then `main`, in **TheMilitaryHub/rentron**. `Rentron CI` runs tests and image checks. A successful `dev` push publishes an immutable development image and automatically deploys it to `maynard-doc-fed`; a successful `main` push does the same for production on `maynard-doc-vm`. The two bots have separate Discord applications, tokens, Compose projects, and SQLite state. Manual preflight and deploy runs remain available. See the [development and VM guide](docs/deployment.md), [dev server guide](docs/dev-server-setup.md), and [Discord cutover guide](docs/discord-cutover.md). Tokens and webhook URLs stay in the hosts' private `.env` files, never in GitHub.

### Application behavior

Joining sends a verification DM; it does **not** grant `Pending Application`. After a completed application submission, the bot grants that role only when `ASSIGN_PENDING_ROLE_ON_SUBMISSION=1`. Both live hosts had the flag enabled when the [session handoff](docs/session-handoff.md) was written; the sample files default it to `0`. Approval adds `Verified` and the selected branch role, removes `Pending Application`, updates the nickname, and sends a DM. The Current / Former / DEP answer does not assign a status role. A declined application blocks another attempt until a staff member with Manage Server runs `/app_reset user:@member reason:<reason>`; edit neither the SQLite row nor the old review card directly.

The dev server uses a deliberate `#start-here` gate, while production directs new members to `#check-in`. This is a known channel-path difference, documented in the [dev gate guide](docs/dev-entry-gate.md).

### Continue work in another chat

Read [AGENTS.md](AGENTS.md) and the dated [session handoff](docs/session-handoff.md). The handoff includes the live deployment snapshot, verified behavior, open checks, and a ready-to-paste starting prompt. Recheck live status before changing either host.

### As a service

```ini
# /etc/systemd/system/rentron.service
[Unit]
Description=Rentron
After=network.target

[Service]
User=YOUR_USER
WorkingDirectory=/path/to/rentron
ExecStart=/path/to/rentron/.venv/bin/python /path/to/rentron/bot.py
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

## Notes

**Use the container health check, not Discord presence alone.** Startup registers commands and
persistent views before the loopback control API binds. A healthy container therefore indicates
those startup steps completed. Check logs when the container is restarting or unhealthy.

**Discord caps global slash commands at 100.** Check headroom before adding a flat command. An
`app_commands.Group` costs one slot regardless of how many subcommands it holds.

**Never run `git add -A` here.** Databases, logs and credentials live alongside the source and a
blanket add will stage them. Use explicit paths.

## Troubleshooting

**Music is broken.** Check the environment before the code. Every outage so far has been one of
three things: FFmpeg missing, `yt-dlp` out of date, or `discord.py-self` installed over `discord.py`
(clobbers the voice gateway, surfaces as WebSocket 4017).

**Buttons stopped working after a restart.** Persistent views were not re-registered, which usually
means startup died early.

## License

MIT.
