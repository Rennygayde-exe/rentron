# Changelog

## [0.2.1] - 2026-12-12

- Security hardening: privileged commands (`/restart_bot`, `/blackbird`, `/say`, ticket close, ticket claiming for Staff, `/gitissue`) now authorize by `STAFF_ROLE_ID`, Discord permissions, or the new `BOT_OPERATOR_ROLE_IDS`, never by role name. Application ticket channels no longer fall back to a role named "Staff".
- Removed the Discord DM shell (`/shellstart`), and dormant `massdata`, `dblookup` and Signal modules.
- Logs now go to stdout (`docker logs`) instead of an unread in-memory buffer; `LOG_LEVEL` sets verbosity.
- Unhandled slash-command errors are logged with tracebacks and users get a clear private reply.
- Release scripts check for at least 4 GiB free (`RENTRON_MIN_FREE_GB`) before pulling and, after a healthy deploy, remove superseded Rentron images while keeping the current and previous ones for rollback.
- CI no longer publishes `:latest`. A weekly **GHCR image retention** workflow keeps the newest 10 production and 10 dev images in the registry and deletes older ones.
- Runtime dependencies trimmed to what the bot imports, with a fully pinned lock; Dependabot opens weekly update PRs against `local`.

## [0.2.0] - 2026-12-12

- `/yoink server_id:<ID> export_csv:true` privately exports the full server emoji list as an editable CSV with original names, ready to trim and upload through `/yoink csv:`.
- `EMOJI_IMPORT_MAX_ITEMS` configures the CSV, pasted and message import limit from 1 to 1000, defaulting to 50; existing file, time, rate and capacity limits still apply.

## [0.1.0] - 2026-12-11

- Startup alerts show the Rentron version, build commit, and release notes.
- Dev builds can post startup alerts to the separate test server.
- `/yoink` lets members with Manage Expressions preview and import custom emoji from raw emoji IDs (single or comma-separated lists), Discord CDN links, pasted emoji, messages, or CSV files.
- `/yoink server_id:` imports from bot-joined or Discoverable servers, with full-list previews, capacity counts and resumable preparation for large servers.
- Dev-only `/clearemojis` previews and confirms clearing tmh_dev's custom emoji library, with pinned identity checks, import locking and private results.
