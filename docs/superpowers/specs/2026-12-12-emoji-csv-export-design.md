# Server emoji CSV export for /yoink

Status: export approved by the user on December 12; configurable import limit
requested in the same approval. Environment configuration is the implementation
choice, keeping a consistent operator-controlled limit across command inputs.

## Intent

Let staff obtain a server's custom emoji URLs and original names, remove unwanted
rows, and feed the remaining rows into the existing CSV import mode.

## Approaches

Recommended: add `export_csv:true` alongside `/yoink server_id:<ID>`. This reuses
server discovery and the current CSV format while keeping the workflow in /yoink.
A separate export command would duplicate the entry point. A download button on
the import preview would require preparing images before staff can obtain the
catalog. Neither is needed for this request.

## Proposed behavior

- `/yoink server_id:<ID> export_csv:true` returns a private CSV attachment named
  `emoji-<server-ID>.csv`, plus the source name, ID, total count and editing guidance.
- The UTF-8 CSV contains exactly `url,name` headers. Each row contains a canonical
  Discord CDN URL (`.gif` for animated emoji, `.png` for static emoji) and the
  original source name. The emoji ID is preserved inside the URL. Sort by source
  name, then ID, for easy editing. Use the existing `emoji_<ID>` fallback if a
  source name is absent.
- Export all discovered emoji, including lists larger than 50. The response
  explains the configured item limit and the 64 KiB file limit; split larger
  selections into multiple CSV uploads. Keep the header.
- An empty source returns a header-only CSV with a clear zero-emoji explanation.
- `export_csv` defaults to false. True is valid only with `server_id`; other
  inputs and the existing name/channel validation retain their current rules.
- Reuse the current guild-only command permissions and live Manage Expressions
  checks. Reuse current server discovery: fetch current emoji from a bot-joined
  server, otherwise try Discord's Discoverable guild preview, with the same
  bounded lookup and fallback behavior.
- Export reads metadata only: no image downloads, import preparation, import
  confirmation, emoji creation, import mappings or preparation cursor writes.
- Ordinary `/yoink server_id:` and all existing imports keep their behavior.

## Configurable import limit

`EMOJI_IMPORT_MAX_ITEMS` is read when the emoji command cog loads. It defaults to
50 and accepts whole numbers from 1 through 1000. Missing configuration uses the
default; invalid configuration logs a warning and uses 50. Restart the bot after
editing its environment file; recreate Docker containers to load the new setting.
The setting applies consistently to
CSV, pasted and message imports, including parsing and preparation. Full-server
imports and exports remain independent of this limit. The 64 KiB CSV size limit,
256 KiB image limit, work budgets, rate handling and Discord slot checks remain.
There is no per-invocation override. Document the setting in both environment
samples and the README, including an example value of 200.

## Scope and validation

Update command help, README workflow examples and release notes. Test CSV
serialization, static/animated URLs, original names, deterministic ordering,
empty and large catalogs, valid round trips through the current CSV parser,
option validation, permissions, lookup failure and absence of import side
effects. Run `python -m unittest discover -s tests -v` for implementation.

Implementation stays on `local`. Deployment is outside this change until
authorized through the repository's promotion workflow.

## Reconnaissance

On December 12, GitHub reported local/dev at `24c0d9971fa19737d46964cdc5c3b60a5576f062`
and main at `337ac9a688d8e8c40bfe3b1deef80b51aa7a96d6`; the worktree was clean on
local before this proposal. The dev host answered SSH but its scoped account
could not run the requested Docker status query without a sudo password.
Production SSH rejected the default account. Live container state is unverified;
no host changes were made or dated deployment snapshots relied upon.
