**Custom emoji tools — staff quick guide**

**Live in tmh_dev with Rennybot_Dev for testing. Production rollout is pending.**

Use `/yoink` in the server that should receive the emoji. You and the bot both need **Manage Expressions**. Choose **one** input:

• **Paste emoji, raw IDs or CDN links:** `/yoink emojis:123456789012345678, 123456789012345679` (replace example IDs). Commas, spaces and newlines work. Add `name:` only for a single item.
• **From a message:** `/yoink message:<message link or ID>` — add `channel:` for an ID in another channel. Both you and the bot need access to the source.
• **CSV batch:** `/yoink csv:` and attach your file. Use the attached template: keep `url,name`, replace the sample URLs with real Discord emoji CDN URLs, and leave names blank for automatic names. Up to 50 rows / 64 KiB.
• **From a server:** `/yoink server_id:<source server ID>` — works when the bot belongs to it or Discord exposes its Discoverable preview.

Review the **private preview**, then choose **Import** or **Cancel**. Only you can confirm. Cancel or a two-minute preview timeout creates nothing. Names/animation are preserved where possible; name conflicts get suffixes.

**Big batches:** “ready” means eligible, not already imported. Static/animated slots and rate limits can stop a run. If an item is **pending**, wait for its update before rerunning. Successful imports are skipped automatically. Full item reports are private attachments.

`/importemoji` still works for messages. In **dev only**, `/clearemojis` previews clearing the custom library and requires **Delete all** confirmation; deletion cannot be undone.
