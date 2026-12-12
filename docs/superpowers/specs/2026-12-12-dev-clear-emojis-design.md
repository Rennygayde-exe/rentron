# Dev-only custom emoji clearing

## Goal and boundary

Add `/clearemojis` to clear tmh_dev's custom static/animated emoji library. Creating
and deploying the command does not authorize this agent to execute a live clear.
Production remains held. No arbitrary server option, raw delete IDs, or production
configuration changes are provided.

Use existing pinned identities from `deploy/dev_entrypoint.py`: dev application
1580067978396049500 and guild 1580067605975269486. Require matching actual bot user
ID, HOME_GUILD_ID and DEV_BOT_USER_ID to register the cog, and register the command
only for the pinned dev guild. Repeat the identity/config/guild checks on invocation,
confirmation, worker startup and each deletion. Validate every fetched emoji's
guild_id before any deletion. Production bot/config/target combinations fail closed
even if someone manually invokes the callback or the source later reaches main.

## Flow

Requester and bot need fresh Manage Expressions permissions. Fetch the current
library under the existing ImportStore guild lock and show a private server name/ID,
total/static/animated count and irreversible-deletion warning. Buttons: red Delete
all and Cancel; only the initiator can act. Timeout after 120 seconds creates no
mutation. No confirmation controls for an empty library.

Confirm sets terminal state before awaiting, rechecks identity and permissions,
then starts a retained lock-owning worker. Fetch fresh library under the same lock
used by /yoink. If new IDs appeared, delete nothing and request a new preview.
Already-deleted approved IDs are skipped; only approved current IDs may be deleted.
Reject an active import/clear with a useful busy message, including an import still
settling after a deadline. Never cancel an in-flight SDK operation to acquire the lock.

## Execution and results

Sequential Emoji.delete calls use Discord's SDK limiter. Foreground deadline is
120 seconds; signal stop after the current request and report pending/remaining
items when exceeded. Retain worker ownership of the lock until the SDK request
settles. Send a private late update when possible and log failure to deliver it.
Explicit rate-limit interruptions stop the rest; rerun previews remaining library.
Forbidden stops remaining deletions, missing emoji count as already absent, and
individual definite errors retain prior successful results. Ambiguous transport/
server failures stop with a useful uncertainty warning; retrying a delete is safe
after a fresh preview. Final reports include per-item IDs/names and counts, attached
as text when long. No unhandled deferred interaction or view errors.

Preserve source→destination mappings and server preparation cursors. Existing
import duplicate logic already allows reimport when mapped destination IDs vanish;
retaining mappings protects any emoji that failed deletion. No database bulk reset.

## Structure and verification

`utils/emoji_clear.py`: identity checks, deletion results and retained worker,
using existing ImportStore.guard and cancellation-safe SDK helpers.
`commands/emoji_clear.py`: dev-only registration, permissions, preview, buttons,
reporting and error completion. Load after emoji_import in bot.load_extensions.
`tests/test_emoji_clear.py`: real SQLite and Discord command/view registration with
mocked remote operations. Cover production denial at registration/callback/helper,
configuration mismatch, malicious foreign emoji ownership, both permissions,
preview/cancel/timeout/foreign-user/repeated clicks, new/missing IDs, active imports,
partial errors/rate limits/deadline settlement, retained lock and mapping/reimport.

Update README and release notes; run full tests, compile/whitespace/Compose/schema
checks and code review. Promote through local → dev and verify dev deployment
health. Do not clear live emoji during automated verification or merge to main.
