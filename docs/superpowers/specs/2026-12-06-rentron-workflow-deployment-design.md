# Rentron workflow and deployment design

## Intent

Take operational control of the existing Rentron Discord bot after the prior maintainer became unavailable. Build a repeatable container workflow modeled on TVP Bot, deploy a single production instance on `maynard-doc-vm`, and guide the administrator through Discord token rotation and cutover. The present deployment uses a fresh local state because the old host and its files are inaccessible.

## Goals

- A reproducible Linux image that starts the current bot and includes its actual Python and system dependencies.
- A separate Compose project and persistent storage on `maynard-doc-vm`; secrets stay on the VM, outside Git and images.
- CI checks changes and builds/publishes a GHCR image. Production deployment is manually triggered for now.
- A documented `local` → `dev` → `main` merge path. Only `local` receives ordinary direct commits; `dev` and `main` receive code through merges. Documentation or agent instruction files may be committed directly to either protected branch by the user's stated exception.
- A safe cutover checklist for the existing Discord application, role and intent checks, token reset, startup verification, and recovery if startup fails.
- Core Discord features work at first cutover: onboarding and verification, moderation, tickets, roles, and logging. Staff can configure panels and settings whose prior state is unavailable.
- A layout that can later support a separate dev bot application and Discord server, with automatic deployments from `dev` and `main`, without mixing their secrets or writable state.

## Current state and constraints

The TVP repository uses GitHub Actions to build and push to GHCR, then a self-hosted runner to update a Compose service on the VM. Rentron currently has no Dockerfile or Actions workflow. The local checkout is on `main`; the `local` and `dev` branches do not yet exist. Rentron's code stores SQLite databases and JSON state both in `data/` and at the working-directory root. It also reads files under the source directory, initializes a ticket database during import, loads many extensions during `on_ready`, and uses a local HTTP control API. Its requirements list omits at least `python-gnupg`, which the `encode` extension imports unconditionally. The bot uses GPG, FFmpeg/Opus, and optional integrations. The Discord application is owned by a developer team to which the user has admin or developer access; exact role and team ownership need to be checked in the portal. The old host and data are unavailable, and the user accepts fresh local state.

## Approaches

1. **Chosen: build automatically, deploy production manually.** CI validates the image and publishes it to GHCR; a separately triggered deployment updates only Rentron on the VM. This adds a release step but limits accidental production changes on the large server.
2. **TVP-style automatic production deployment.** Every merge to `main` builds and deploys. Simpler, but offers no pause between a bad merge and production. The user wants this only after a dev instance and server exist.

For hosting, use a separate Compose project and storage directory rather than editing TVP's shared Compose file. The user chose this isolation. The eventual dev instance is a later phase, not required for the initial production cutover.

## Design

### Repository workflow

Create `local` and `dev` from the reviewed baseline. Develop and push ordinary code on `local`; promote with pull requests or merges into `dev`, then `main`. Add branch rules where repository permissions allow, with reviews and CI required for code promotions; document the direct-documentation exception. CI must be runnable without a Discord token. Build and publish immutable commit tagged images, plus a moving branch tag if useful. A manual production deployment selects a known `main` image digest or commit tag and records what was deployed. It must not publish an unreviewed `local` image as production.

### Container and state

Use a Linux Python image with FFmpeg, GPG, libopus, and other verified runtime dependencies. Keep source in the image, run as a non-root user, and place persistent state in a single VM directory mounted into the container. Adapt paths or initialize state so that root-level databases and JSON files, `data/`, snapshots, risk roster files, and GPG home survive container replacement. Seed tracked default JSON only when the corresponding state file does not exist; do not overwrite edits during upgrades. Keep `.env` and third-party credentials in the VM storage with restricted permissions. The HTTP control API binds only inside the container and is not published unless an explicitly authorized integration needs it. The Discord shell command is disabled by default for this deployment unless the administrator explicitly supplies an allowlisted user ID.

Add a startup check that confirms all required extensions and command synchronization completed, rather than treating a running container alone as healthy. Make startup safe on reconnect so it does not register extensions twice. Provide a backup and restore procedure for the new persistent state, especially SQLite files, before subsequent deploys.

### VM deployment

Use the existing self-hosted runner only after confirming its labels, permissions, Docker access, and filesystem paths on `maynard-doc-vm`. Keep Rentron's Compose and state separate from TVP's. Deployment pulls the selected GHCR image and recreates only the Rentron service. Verify the container logs, command sync, and a harmless command in Discord before declaring cutover complete. Document rollback to the prior image; the old token will be invalid after reset, so rollback uses the new token and persistent state.

### Discord control and cutover

In the Developer Portal, verify the application ID matches the bot already in the server, check the user's team role and who owns the team, and confirm privileged intents needed by the bot. Do not invite another bot if the same application is retained. Prepare the VM secret file and the image before resetting the token. At the cutover, reset the existing bot token in the Portal, copy it directly to the VM secret file, then start the new container. Resetting invalidates the previous token and disconnects the old host; it does not transfer ownership of the developer team. Never paste the token into chat, GitHub, CI logs, or a tracked file. If the user's team role cannot reset the token or the missing admin is the team owner, document the access/ownership issue and use Discord Developer Support rather than attempting to take over an account.

The old databases cannot be migrated. Staff must re-create any panels or settings whose persistent IDs are lost, check pending applications and tickets manually in Discord, and expect XP/history to start empty. Reconnect optional integrations only with credentials the current team controls.

Calendar, Airtable resources, Minecraft, OSINT, music services, and GPG encryption do not block day-one cutover. Each may need its own credentials, files, or verification after core features are live. Missing optional configuration should leave core startup and command sync working, with a clear message when the optional feature is used.

## Non-goals and failure conditions

- No automatic production deploy in the initial phase; no dev bot or dev Discord server until that application and server exist.
- No copying old host data, credentials, or encryption keys that the team cannot access.
- No promise that optional third-party integrations work at first cutover.
- Do not rotate the token before a tested image, configured VM state, and a cutover window are ready.
- Do not run two Rentron instances simultaneously against the same Discord application and state.
- Do not expose the control API or grant the container host Docker access.

## Verification

Validate the image build and dependency imports without contacting Discord. Check Compose configuration and persistence with a temporary state directory. Run targeted startup and reconnect checks. During cutover, confirm Discord login, command sync, persistent views, writable state, and a harmless command. Record the image version and VM state backup location.

## Open items for implementation

- Confirm VM runner labels, writable locations, Compose version, and GHCR read access; the current sandbox cannot SSH to the VM.
- Confirm the user's exact Developer Portal role, team owner, application ID, and whether the existing bot has all required privileged intents.
- Inventory each runtime write path and optional integration before finalizing mounts and environment variables.
- Decide the eventual dev bot application and test server IDs when that phase begins.
