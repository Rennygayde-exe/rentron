# Custom emoji: staff guide

**Release availability:** CSV export and configurable import limits are deployed
with Rennybot_Dev in **tmh_dev**, using a **75-item** import limit. Production's
environment is prepared for **250 items** per CSV, pasted or message request;
CSV export and the new limit become available after v0.2.0 deploys. Confirm the
production image, health and active limit before posting the
[production announcement](emoji-staff-post-prod.md) or
[short update](emoji-csv-update-staff-post.md). `/clearemojis` remains dev-only.

Use this guide for the current emoji tools. The older Word manuals describe the
earlier `/importemoji` command; this guide covers the expansion.

## Import emoji with /yoink

Run the command **in the destination server**. You and the bot both need
**Manage Expressions**. Choose exactly one of these four inputs:

| Input | What to supply | Example |
|---|---|---|
| `emojis` | Custom emoji, raw emoji IDs, or Discord emoji CDN links; one or a list | `/yoink emojis:123456789012345678, 123456789012345679` |
| `message` | A Discord message link or message ID | `/yoink message:333333333333333333 channel:#emoji-source` |
| `csv` | An attached UTF-8 CSV with `url,name` columns | `/yoink csv:` then select your CSV attachment |
| `server_id` | A source server ID | `/yoink server_id:223456789012345678` |

All example IDs are placeholders; replace them with real Discord IDs. Enable
**Discord Settings → Advanced → Developer Mode** to use Copy ID actions. For a
message, Copy Message Link is usually easier than finding its ID and channel.

### Pasted emoji, IDs and links

Separate items with commas, spaces or newlines. You can mix formats:

```text
/yoink emojis:<:wave:123456789012345678>
/yoink emojis:123456789012345678 name:hello
/yoink emojis:123456789012345678, 123456789012345679
/yoink emojis:https://cdn.discordapp.com/emojis/123456789012345678.png
```

The bot builds image URLs for raw IDs. `name` is optional and works only with one
pasted item, including one raw ID. Batches cannot share a name override. Raw IDs
and CDN links use `emoji_<source-ID>` when no name is provided. Built-in Unicode
emoji such as 😀 cannot be imported.

### A message

Message mode scans custom emoji in text, embeds and reactions. A bare ID defaults
to the current channel; add `channel` if needed. A message link includes its channel.
You and the bot must both be able to view the source channel and read its history;
private-thread membership or Manage Threads may also be required.

`/importemoji message:<link-or-ID> channel:<optional-channel>` remains compatible.
In the expanded release it uses the same private preview and confirmed import flow as `/yoink`.

### A CSV attachment

Download [emoji-import-template.csv](templates/emoji-import-template.csv). It has
two example rows: one with a destination name and one with a blank name.

1. **Replace both example URLs** with real Discord emoji CDN URLs, or remove
   unused example rows. The sample IDs demonstrate the format only.
2. Keep the headers exactly `url,name`. Each row needs a URL; a blank name uses
   `emoji_<source-ID>`.
3. Save as UTF-8 CSV and attach it to `/yoink csv:`. Spreadsheet editors can open
   the template; select CSV rather than an Excel workbook when saving.
4. Review any invalid-row messages before confirming the ready items.

```csv
url,name
https://cdn.discordapp.com/emojis/123456789012345678.png,wave
https://cdn.discordapp.com/emojis/123456789012345679.gif,
```

CSV URLs must use `https://cdn.discordapp.com/emojis/ID.ext` or
`https://media.discordapp.net/emojis/ID.ext`. Supported link extensions are png,
gif, webp, jpg and jpeg. Raw IDs and message links belong in their own modes, not
the CSV `url` column. CSVs must be at most 64 KiB. The configured import limit
applies to CSV rows, pasted items and message emoji: **75 in dev**, and **250 in
production after this release deploys**. The bot's default is 50 when no setting
is provided. Image data must fit Discord's 256 KiB limit.

### A server ID

The bot fetches the source's current emoji if it belongs to that server. Otherwise
it tries Discord's official guild preview, available for Discoverable servers.
Some servers cannot be read this way; use pasted emoji, CDN links or CSV instead.

This mode considers the full discovered list, beyond the item limit for CSV,
pasted and message submissions.
Its preview shows the source name, static/animated totals, duplicates and free
destination slots. You cannot combine `server_id` with `name` or `channel`.

### Export a server list, choose emoji, then import

```text
/yoink server_id:<source-server-ID> export_csv:true
```

The bot returns a private CSV download with each discovered emoji's URL and
original name. Animated emoji use GIF URLs. The download includes the entire
catalog, sorted by name, and creates no emoji or import progress. The same source
access requirements apply as server-ID import: bot membership or an accessible
Discoverable preview. An empty source produces a header-only CSV.

1. Open the CSV and delete rows you do not want. You can edit the retained names.
2. Keep the `url,name` header and save as UTF-8 CSV.
3. Keep each file within the import item limit and 64 KiB. Split larger selections
   into multiple uploads.
4. Upload with `/yoink csv:`, review the private preview, then press **Import**.

`export_csv:true` only works alongside `server_id`. Both you and the bot still
need Manage Expressions. The export response shows the active import item limit.

## Preview and results

The preview is **private**. Only the person who ran the command can press
**Import** or **Cancel**. Cancel or a two-minute preview timeout creates nothing.
A restart invalidates old buttons; run a fresh command.

| Status | Meaning | What to do |
|---|---|---|
| Ready | Validated and fits the slots available at preview time; not created yet | Review, then press Import |
| Added | Successfully created | No action needed |
| Skipped | Duplicate, capacity limit, changed state, or work stopped before this item | Read the per-item reason |
| Rejected | Invalid row/name/image or an image that could not be retrieved safely | Correct the input or retry later |
| Deferred | Preparation ran out of time before finishing this image | Rerun; server mode advances to later items |
| Failed | Creation attempt failed | Read the reason; check server state if the outcome is uncertain |
| Pending | A request is still settling after the two-minute work deadline | Wait for its private update before rerunning |

**Ready is not the same as added.** Discord has separate static and animated
capacity and creation rate limits. A large preview can therefore create only part
of its ready list in one run. A pending request may complete in the background;
the server stays locked until it settles. Wait if an import or clear is already
in progress, then rerun for the rest. Successful imports are skipped automatically.
Server preparation also remembers its position so slow early images do not block
later emoji forever. Large reports are attached privately as text.

Names are preserved where possible, sanitized when necessary, and given `_2`,
`_3`, etc. suffixes for conflicts. Animation is checked from image data. A known
animated server emoji is rejected for retry if only a static fallback is available.
Deleting a mapped destination emoji permits its source to be imported again.

## Clear the dev library

In **tmh_dev only**, run `/clearemojis`. You and the bot need Manage Expressions.
Review the static/animated counts and select **Delete all** or **Cancel**.
**Deletion cannot be undone.** No emoji are deleted just by running the command;
cancel or preview timeout deletes nothing.

It shares the import lock, so wait for pending imports/clears to finish first.
New emoji added after the preview require a fresh preview. Rate limits or deadlines
can leave items for another run. Imported-source history is retained, and `/yoink`
can reimport a source after its destination emoji has been deleted. This command
is locked to the dev bot and server and is not a production cleanup tool.

[Production staff post](emoji-staff-post-prod.md) (publish only after healthy production deployment) ·
[CSV export update](emoji-csv-update-staff-post.md) ·
[Earlier dev testing post](emoji-staff-post.md) · [Technical details](../README.md#importing-custom-emoji)
