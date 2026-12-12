# Server-ID emoji discovery

## Scope and approach

Add `/yoink server_id:<ID>` as a fourth mode, mutually exclusive with `emojis`,
`message` and `csv`. Existing optional `name` stays pasted-single-item only;
`channel` stays message-only. Use a string option because Discord integer options
cannot safely represent full snowflakes. Validate ASCII numeric IDs within uint64.

Keep one importer. Discovery converts official Discord Emoji objects to the same
Candidate IDs/names as pasted, message and CSV inputs. A separate import pipeline
would duplicate preview, animation, naming, capacity and persistence behavior.

Resolve `bot.get_guild(id)` first. For a joined source fetch current emoji with
`Guild.fetch_emojis()`; never rely on its cached emoji list. If not joined or that
fetch fails, call `Client.fetch_guild_preview(id)` (official GET guild preview).
Discoverable sources expose emoji there. Bound each discovery attempt to ten
seconds, shield SDK requests with the existing cancellation-safe helper, and fail
with a clear server-ID-unavailable error plus pasted emoji, CDN links and CSV
alternatives. No third-party scraping or source-channel access is introduced.

## Shared planning and preview

Server mode considers every discovered emoji, sorted by source ID and starting
after its saved preparation cursor for deterministic cyclic allocation. Preserve source names and use the existing GIF-first,
actual-image animation detection. The 50-item limit stays on user-supplied pasted,
message and CSV submissions; server discovery can pass the full official list into
the same planner. Preparation/creation retain their bounded foreground budgets.
If preparation or creation cannot finish, explicitly report deferred/rejected
items and instruct rerunning server_id; successful source mappings are skipped on
the next run. A separate SQLite cursor keyed by destination/source server advances
past the last attempted download, so repeatedly slow/failing early images cannot
starve later eligible sources. Preview/cancel may advance this cursor but cannot
create emoji or write source→destination mappings. Completed full-list passes wrap
around. Every deferred item remains in the complete report. No silent truncation
or override of capacity limits.

Discovery, destination permissions and snapshot reads share a bounded 60-second
setup phase (each discovery route is limited to ten seconds). Image preparation
then has its own full 120-second budget, so lookup latency cannot discard complete
per-item accounting. Non-server destination snapshot fetches are separately bounded
to twenty seconds. Sending the private preview has a fifteen-second deadline.

Take one fresh destination emoji snapshot for both planning and preview counts.
Show source name/ID, discovery route, total/static/animated source counts, duplicate
count, and available static/animated destination slots before Import/Cancel.
Carry the source context into private result reports, including late results.
Large lists keep complete text reports as existing attachments. Empty sources
produce a private zero-count preview and explanation without executable controls.

Destination Manage Expressions and fresh confirmation-state checks remain shared.
Server mode doesn't require requester membership in the source: user explicitly
allows a bot-joined source or public preview; message-mode access checks stay intact.
Existing terminal view guards, flock, successful-only SQLite mappings and reimport
after destination deletion stay unchanged. Rate limits and deadlines preserve
successes; no implicit confirmation or automatic follow-on batches.

## Tests and delivery

Test mode exclusivity and optional modifiers; joined current-list retrieval;
Discoverable fallback including failed joined fetch; inaccessible and empty sources;
malformed IDs; preview context/capacity/duplicate counts; over-50 full discovery;
source names and actual animation; capacity limits; confirmation/cancel/timeout;
rate-limited partial success followed by rerun skips, and preparation timeout
followed by a restart/cursor resume reaching later emoji. Mock Discord/CDN and use the
real planner/store. Update command help, README, and the current release entry.
Run full unittest, compilation/whitespace, tokenless schema loading and required
CI. Promote through local and dev using the continuing dev-only authorization;
verify the dev deployment health. Do not merge to main or deploy production.
