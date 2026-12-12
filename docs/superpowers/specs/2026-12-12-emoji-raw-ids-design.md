# Raw emoji IDs in /yoink

Extend the existing `emojis:` input to accept one or more raw Discord emoji IDs,
including comma-separated lists requested by the user. Reuse the existing token
splitter (commas, whitespace, newlines), source-ID candidates, canonical GIF/PNG
downloads, private preview and confirmed importer. Do not introduce another pipeline.

Accept ASCII IDs of 15–25 digits, matching the existing source-ID length rules.
An optional single pair of angle brackets may surround an ID. Reject malformed
numeric tokens. Raw IDs default to `emoji_<ID>` and may mix with custom markup or
CDN URLs. One raw ID may use `name:`; batches cannot, even with repeated IDs.
CSV continues to require CDN URLs. Message IDs still belong to `message:`.

Plan: add parser tests for single/multiple/mixed IDs, separators, invalid numeric
tokens, and name overrides; run red. Add a command-level test for preview,
duplicate-source skips, actual animation, confirmation and cross-run mapping reuse.
Implement the minimal token branch, update command help, README and current release
notes, then run the full suite and syntax/whitespace checks. Request focused review,
commit/push the feature branch, promote by PR into local and then dev, respecting
the user's existing dev-only authorization. Do not merge to main or deploy production.
