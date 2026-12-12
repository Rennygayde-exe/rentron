<!-- Copy the announcement below after v0.2.0 is deployed and healthy in production with the 250-item setting verified. -->

**Custom emoji imports — staff quick guide**

Staff can now use `/yoink` to add custom emoji to TMH. You and the bot both need **Manage Expressions**. Choose **one** input:

• **Paste emoji, raw IDs or CDN links:** `/yoink emojis:123456789012345678, 123456789012345679` (replace example IDs). Commas, spaces and newlines work. Add `name:` only for a single item.
• **From a message:** `/yoink message:<message link or ID>` — add `channel:` for an ID in another channel. Both you and the bot need access to the source.
• **CSV batch:** `/yoink csv:` and attach your file. Keep `url,name`, use real Discord emoji CDN URLs, and leave names blank for automatic names. Up to **250 rows / 64 KiB**.
• **From a server:** `/yoink server_id:<source server ID>` — works when the bot belongs to it or Discord exposes its Discoverable preview.
• **Choose from a server's emoji list:** `/yoink server_id:<source server ID> export_csv:true` downloads its full emoji catalog with original names. Delete unwanted rows, optionally rename the ones you keep, then upload the edited CSV with `/yoink csv:`.

CSV, pasted and message requests allow up to **250 items** each. The catalog download includes the full discovered list; split your edited selection into files of at most 250 rows and 64 KiB each.

Review the **private preview**, then choose **Import** or **Cancel**. Only you can confirm. Cancel or a two-minute preview timeout creates nothing. Animation is checked from the image; name conflicts get suffixes.

**Big batches:** “ready” means eligible, not already imported. Static/animated slots and rate limits can stop a run. If an item is **pending**, wait for its update before rerunning. Successful imports are skipped automatically. Large item reports are private attachments.

`/importemoji` still works for messages. `/clearemojis` is **dev-only** and is unavailable in production.
