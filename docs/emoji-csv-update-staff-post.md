<!-- Ready to copy after v0.2.0 is deployed and healthy in production and the running bot reports a 250-item limit. Do not post this note. -->

**/yoink update: pick the emoji you want from a server**

You can now download a server's emoji list with its original names:
`/yoink server_id:<source-server-ID> export_csv:true`

Open the CSV, delete anything you do not want, optionally rename the emoji you
keep, then upload it with `/yoink csv:`. Keep the `url,name` header and save as
UTF-8 CSV. Review the private preview and press **Import** when ready.

TMH now accepts up to **250 emoji per CSV, pasted or message request**. CSV files
must still be **64 KiB or smaller**; split larger selections into multiple files.
Catalog downloads include the full discovered list. You and the bot need
**Manage Expressions**, and the source must be a server the bot belongs to or one
with an accessible Discoverable preview.

Discord slot and rate limits still apply, so a large batch may take several runs.
Successful imports are skipped automatically when you retry.
