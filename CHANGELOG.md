# Changelog

## [0.2.0] - 2026-12-12

- `/yoink server_id:<ID> export_csv:true` privately exports the full server emoji list as an editable CSV with original names, ready to trim and upload through `/yoink csv:`.
- `EMOJI_IMPORT_MAX_ITEMS` configures the CSV, pasted and message import limit from 1 to 1000, defaulting to 50; existing file, time, rate and capacity limits still apply.

## [0.1.0] - 2026-12-11

- Startup alerts show the Rentron version, build commit, and release notes.
- Dev builds can post startup alerts to the separate test server.
- `/yoink` lets members with Manage Expressions preview and import custom emoji from raw emoji IDs (single or comma-separated lists), Discord CDN links, pasted emoji, messages, or CSV files.
- `/yoink server_id:` imports from bot-joined or Discoverable servers, with full-list previews, capacity counts and resumable preparation for large servers.
- Dev-only `/clearemojis` previews and confirms clearing tmh_dev's custom emoji library, with pinned identity checks, import locking and private results.
