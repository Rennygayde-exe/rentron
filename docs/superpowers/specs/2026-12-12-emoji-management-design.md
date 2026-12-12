# Emoji management expansion

Implement the user's agreed specification: `/yoink` becomes the main entry point;
`/importemoji message: channel:` remains compatible and shares the same pipeline.
No merges or deployment are part of delivery. Feature branch starts at current main,
which contains all current dev commits. No applicable AGENTS.md was present.

## Approach

Extend the current cog, retaining message extraction and GIF-first image detection.
Separate parsing, naming, image validation, preview planning, and SQLite persistence
into `utils/emoji_import.py`; leave Discord interactions and permissions in the cog.
A second importer pipeline would diverge; name-only duplicate detection cannot prove
source identity. SQLite is already used by the project and supports durable mappings.

## Inputs and validation

`/yoink emojis: message: csv: name: channel:` requires exactly one of emojis,
message, csv. Name is only allowed with one pasted item, counted before deduplication;
channel only with message. Pasted input accepts custom markup and HTTPS links to
cdn.discordapp.com or media.discordapp.net `/emojis/<id>.(png|gif|webp|jpg|jpeg)`.
URLs are parsed and converted to canonical CDN ID requests; redirects are disabled.
Comma/space/newline lists are accepted; unexplained text is rejected.
CSV is UTF-8 (optional BOM), exact headers `url,name` (either order), two cells per
nonblank row, CDN URLs only. Blank names use `emoji_<source-id>`. Explicit names
are sanitized to Discord's 2–32 ASCII word characters; names with no usable
characters are rejected. All row errors carry line numbers. Invalid rows remain
visible as rejected items; valid rows may be confirmed after the whole submission
has been validated. Maximum 50 submitted items and 64 KiB CSV bound work and memory.

Extract custom emoji from message content, all embed textual fields, and reactions.
Message links must reference a guild channel matching the link. Resolve source guild
members, require View Channel and Read Message History for requester and bot, and
verify private thread membership (or Manage Threads). Fail closed on missing access.
Recheck source access on confirmation as well as destination Manage Expressions.

## Preview and confirmation

Before creation, fetch destination emoji and validate every candidate. Deduplicate
by source ID; skip IDs already in the destination or mapped to an existing destination
ID. Download remaining images with bounded reads and timeouts. Retain GIF-first,
actual multiframe GIF detection; verify image data with Pillow and enforce 256 KiB.
Calculate separate static/animated slots and deterministic names (`_2`, `_3`, ...).
Preview identifies IDs, renames, animation, skips, rejections, and proposed names.
Provide complete private text reports as attachments when too long for Discord text.

Only the initiator can Import/Cancel. A terminal state is set before awaiting any
network work, so repeated clicks cannot create again. Cancel and 120-second timeout
disable controls and create nothing. Unexpected command/button errors close deferred
responses with useful private errors. No executable view if there is nothing ready.

## Import and persistence

Use `data/emoji_imports.db` (under the existing container persistent data symlink),
with primary key `(guild_id, source_id)` and destination ID stored as text. Record
only after successful creation. Deleted destinations invalidate the mapping and allow
reimport. No name matching for duplicates; names only prevent naming collisions.

A nonblocking per-server POSIX flock held across fresh state reads and all creates
serializes concurrent imports, including multiple cog instances/processes sharing
the same persistent directory. Busy confirmations return a useful result and can be
retried with a new command. On Import refresh requester/bot members, source access,
destination emoji, mappings, names and capacity. Only previously approved ready items
may create; if a planned name has become occupied, skip and request a fresh preview.
Refresh changes may skip items but never silently approve new ones or change names.

Sequential creates respect discord.py's rate limiter, with a 120-second foreground
deadline. Retry explicit short rate-limit waits up to three attempts; long waits stop
further attempts. SDK reads are shielded and retained to prevent cancellation during
discord.py 2.7.1's global 429 sleep from stranding the shared REST gate. A retained
worker owns the per-server lock. At the deadline an in-flight create may finish in
the background: report pending, stop remaining items, save any success before
unlocking, and send a private final update when possible. Thus the deadline bounds
the interaction wait, not settlement of an accepted SDK request. Individual definite
failures preserve earlier successes and continue. Ambiguous transport/server failures
stop the batch and warn to inspect server emoji before retrying. Do not invent a
mapping. Successful mappings are committed immediately. Discord creation and SQLite cannot be one atomic
transaction: a crash between them may leave an unmapped created emoji; document this
limitation. Disk failures stop further creation and clearly identify the created ID.

## Verification

Mock all Discord/CDN network calls. Use real temporary SQLite stores and real Pillow
fixtures. Test all input forms, malformed CSV/URLs, names, actual animation, duplicate
lifecycle/server isolation/concurrency, permissions, preview/cancel/timeout/repeated
clicks, fresh state, capacity, rate limiting, time budget and partial failures.
Install only pinned importer dependencies before CI unittest discovery. Run the full
suite, compilation, whitespace checks, Compose validation and tokenless cog loading
where available. Live Discord preview, permissions, animation and command sync remain
dev-server validation for Stephanie following merge to dev.
