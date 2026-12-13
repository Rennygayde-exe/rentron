# Rentron development and VM deployment

## Branch path

Use `local` for ordinary code and push it to GitHub. Promote reviewed changes `local` → `dev` → `main` with pull requests or merges. The separate test bot and server now run on maynard-doc-fed; a successful `dev` CI run publishes a `dev-sha-<full-commit>` image and triggers its own deployment workflow. A successful `main` CI run publishes a SHA-tagged production image and triggers the production deploy workflow on maynard-doc-vm. The exception for documentation and agent instruction files can be handled by repository administrators; GitHub's ordinary branch rules cannot safely permit direct pushes by file path alone. Keep required PR checks for code on both `dev` and `main`.

In GitHub repository **Settings → Rules → Rulesets**, create a branch ruleset targeting `dev` and `main`. Require a pull request, require the `verify` status check from **Rentron CI**, and block force pushes and deletion. If administrators need to make the stated documentation/agent-file exception, grant them ruleset bypass and use it only for those files; GitHub cannot enforce that file restriction on the bypass itself. A normal PR remains the safer way to update documentation.

### Enforced repository settings (verified December 2026)

| Setting | Value |
|---|---|
| Ruleset **Protect dev and main** | `dev` and `main`: pull request required, `verify` check required, no force push, no deletion, no bypass actors |
| Ruleset **Require approval on main** | `main`: 1 approving review, stale approvals dismissed on push, last push must be approved by someone else, review threads resolved. Repository admins (currently only the owner) may bypass **through a pull request only**; direct pushes stay blocked |
| `production` environment | Deployments allowed only from `main` |
| Runner groups | `rentron-production` and `rentron-dev` each hold one runner, are limited to this repository, and only run `deploy.yml` / `deploy-dev.yml` at `refs/heads/main` |
| Secret scanning | Enabled, with push protection |
| Dependabot | Weekly version-update PRs against `local` (`.github/dependabot.yml`) |

Any change to these settings should be made deliberately and reflected in this table in the same session.

The `Rentron CI` workflow runs standard-library tests and builds/imports the image without a Discord token. Its publish job runs only after checks pass on `main` and publishes `ghcr.io/themilitaryhub/rentron:sha-<40-character-commit>`. `:latest` is no longer published (since v0.2.1); both hosts deploy by SHA tag only.

## One-time VM preparation

These commands are for an administrator logged into `maynard-doc-vm`. Confirm the host name is `maynard-doc-vm` and that Docker Compose is available. TVP uses the shared Compose project at `/mnt/containers/compose/docker-compose.yml` and keeps its `.env` under `/mnt/containers/tvp-bot`. Rentron deliberately uses its own Compose project and `/srv/rentron` storage. `/mnt/containers` is an NFS mount on this VM; keep Rentron's SQLite state on the local ext4 filesystem. Before pulling the image, confirm that the local filesystem has enough free space. At initial inspection it had only about 1.2 GB free, although the LVM volume group had about 39.5 GB unallocated. Expand the existing root logical volume/filesystem or otherwise provide sufficient local storage before proceeding. Do not prune TVP or other running services to make room.

The existing `/opt/actions-runner` is registered only to `bjmaynard01/tvp_discord_bot`; GitHub cannot route Rentron jobs to it. The automatic deploy needs a **second** runner for `TheMilitaryHub/rentron`, in its own directory and systemd service, with the custom label `rentron-prod`. Because this repository is public and the deploy runner has Docker privileges, GitHub [warns against using self-hosted runners with public repositories](https://docs.github.com/en/actions/reference/security/secure-use). Before registering it, create an organization runner group named `rentron-production`, limited to this repository and to the selected workflow `TheMilitaryHub/rentron/.github/workflows/deploy.yml@refs/heads/main`. Require reviewed PRs and the CI `verify` check on `dev` and `main`; block force pushes and deletion. Restrict the `production` environment to `main`. If these restrictions cannot be enforced, keep using manual SSH releases and do not register a Docker-capable public-repository runner.

The runner directory is already prepared as `/opt/actions-runner-rentron`, owned by `bryan`. In **TheMilitaryHub organization Settings → Actions → Runners → New self-hosted runner**, choose Linux x64, and run GitHub's current download and registration commands as `bryan` in that directory. Register at the organization URL with `--runnergroup rentron-production --labels rentron-prod`; a repository-level registration cannot join the organization group. Keep the short-lived registration token in your shell; do not put it in chat or repository files. Install its service with `sudo ./svc.sh install bryan`, then start it with `sudo ./svc.sh start`. Leave the TVP runner alone. Confirm that the new runner is online and in the restricted group before using the deployment workflow. The `bryan` user has passwordless `sudo docker` access on this VM, which the workflow needs.

Create an incoming webhook in a private Discord operations channel. Save its URL only as `DISCORD_STATUS_WEBHOOK_URL` in `/srv/rentron/.env` with `sudoedit`; keep the file root-owned and mode `600`. The URL is a credential. It is not a GitHub Actions secret and must not appear in Actions logs, chat, or the repository. The workflow reads it through Docker on the VM. A missing or invalid URL stops deployment before the running bot is touched. The bot posts a startup alert after command setup and its control API are ready; the workflow posts a separate deploy alert after the new container is healthy. Neither alert includes member or application data, and Discord mentions are disabled.

```bash
hostname -s
docker compose version
sudo install -d -m 0755 -o root -g root /srv/rentron
sudo install -d -m 0750 -o 10001 -g 10001 /srv/rentron/state
sudo install -d -m 0700 -o root -g root /srv/rentron/backups
sudo touch /srv/rentron/.env
sudo chown root:root /srv/rentron/.env
sudo chmod 600 /srv/rentron/.env
sudoedit /srv/rentron/.env
```

Copy the variable names from `.env_sample`. Replace the `0` placeholders for `HOME_GUILD_ID`, `STAFF_ROLE_ID`, `STAFF_REVIEW_CHANNEL_ID`, `TICKET_CATEGORY_ID`, `TICKET_LOG_CHANNEL_ID`, `VERIFIED_ROLE_ID`, and `PENDING_ROLE_ID` with real Discord IDs. Optional numeric IDs stay `0` when unused; do not leave them blank. The initial token cutover is complete; preserve the current `DISCORD_BOT_TOKEN`. `BOT_CONTROL_HOST` stays `127.0.0.1` and `BOT_CONTROL_TOKEN` can stay empty. Set `BOT_OPERATOR_ROLE_IDS` to any non-staff role IDs (for example S6 Professional) that should keep `/restart_bot` and `/blackbird`; privileged commands no longer match role names. Save the file with no quotes or spaces around `=`. Keep third-party credentials empty until each integration is ready. Confirm permissions with `sudo stat -c '%a %U:%G %n' /srv/rentron/.env /srv/rentron/state` without printing the file.

The container runs as UID 10001. The image stores source under `/app`, uses `/state` as its working directory, and links `/app/data` into persistent `/state/data`. The entrypoint copies tracked default JSON files only when absent. Files created after startup and root-level SQLite databases live under `/state`. No host port is published for the control API.

## Manual production release over SSH

1. Merge the reviewed change to `main` and wait for both jobs in **Rentron CI** to succeed. Copy the full `main` commit SHA from GitHub. On `maynard-doc-vm`, set `RELEASE_SHA` to that full 40-character value. Confirm it matches the published `main` commit before pulling.
2. Fetch the Compose file from that exact commit and pull its matching image. The GHCR package is private; Docker on maynard-doc-vm must have an authorized read-only registry login. The current root Docker account is authenticated, which the production workflow uses:

```bash
RELEASE_SHA=<full-40-character-main-commit>
export RENTRON_IMAGE="ghcr.io/themilitaryhub/rentron:sha-${RELEASE_SHA}"
export RENTRON_ENV_FILE=/srv/rentron/.env
export RENTRON_STATE_DIR=/srv/rentron/state
curl -fsSL "https://raw.githubusercontent.com/TheMilitaryHub/rentron/${RELEASE_SHA}/deploy/compose.yaml" -o /tmp/rentron-compose.yaml
sudo install -m 0644 -o root -g root /tmp/rentron-compose.yaml /srv/rentron/compose.yaml
sudo docker pull "$RENTRON_IMAGE"
```

3. Validate the core IDs and start a disposable, tokenless container. The `-e DISCORD_BOT_TOKEN=` override prevents it from connecting to Discord, regardless of the live token in the VM `.env` file. It may seed files under `/srv/rentron/state` but does not replace the running bot:

```bash
sudo docker run --rm --env-file /srv/rentron/.env -e DISCORD_BOT_TOKEN= --entrypoint python "$RENTRON_IMAGE" /app/deploy/preflight.py
sudo docker run --rm --env-file /srv/rentron/.env -e DISCORD_BOT_TOKEN= -v /srv/rentron/state:/state "$RENTRON_IMAGE"
sudo env RENTRON_IMAGE="$RENTRON_IMAGE" RENTRON_ENV_FILE="$RENTRON_ENV_FILE" RENTRON_STATE_DIR="$RENTRON_STATE_DIR" docker compose -p rentron -f /srv/rentron/compose.yaml config -q
```

4. After preflight passes, deploy the pinned image using the existing token in `/srv/rentron/.env`:

```bash
sudo env RENTRON_IMAGE="$RENTRON_IMAGE" RENTRON_ENV_FILE="$RENTRON_ENV_FILE" RENTRON_STATE_DIR="$RENTRON_STATE_DIR" docker compose -p rentron -f /srv/rentron/compose.yaml up -d --no-deps --pull never rentron
```

5. Inspect the container on the VM:

```bash
sudo docker ps --filter name=rentron-rentron-1
sudo docker logs --tail 100 rentron-rentron-1
```

The Actions workflow runs automatically after the `Rentron CI` workflow succeeds for a `main` push. It ignores pull-request runs and old SHAs, validates the new image and webhook, makes a private state backup while Rentron is stopped, recreates only the Rentron container, waits for health, and posts the deploy alert. It attempts to restore the previous image if the release fails. You can also run **Deploy Rentron production → Run workflow** from `main` with `mode=preflight` or `mode=deploy` and the full current main SHA. A healthy container requires completed command sync and a listening loopback control API, not just an `Up` status.

## Backup and rollback

Before later deploys, stop the container briefly to make a consistent state archive in the private backup directory:

```bash
sudo docker stop rentron-rentron-1
sudo tar -C /srv/rentron -czf "/srv/rentron/backups/state-$(date -u +%Y%m%dT%H%M%SZ).tgz" state
sudo docker start rentron-rentron-1
```

Store a copy of the archive off the VM using your normal backup system. It contains member data and potentially credentials, so restrict access. To restore one, stage it first and keep the current state as an untouched fallback:

```bash
archive=/srv/rentron/backups/state-YYYYMMDDTHHMMSSZ.tgz
restore_dir="/srv/rentron/restore-$(date -u +%Y%m%dT%H%M%SZ)"
sudo install -d -m 0700 -o root -g root "$restore_dir"
sudo tar -C "$restore_dir" -xzf "$archive"
sudo test -d "$restore_dir/state"
sudo docker stop rentron-rentron-1
sudo mv /srv/rentron/state "/srv/rentron/state-before-restore-$(date -u +%Y%m%dT%H%M%SZ)"
sudo mv "$restore_dir/state" /srv/rentron/state
sudo chown -R 10001:10001 /srv/rentron/state
sudo docker start rentron-rentron-1
```

To roll back code, repeat the [manual SSH release](#manual-production-release-over-ssh) with the last known good published `main` SHA. Preserve `/srv/rentron/state` unless a data change requires a state restore. The newly rotated Discord token remains in `/srv/rentron/.env` throughout rollback.

## Disk space and image cleanup

Each release pulls a new SHA-tagged image of roughly 1.3–1.7 GB. Before v0.2.1 nothing removed superseded images; on December 13, 2026 maynard-doc-fed accumulated 15 of them, filled its root filesystem and the v0.2.1 dev pull failed. The running bot was unaffected because the pull happens before the container is stopped.

Both release scripts now source `deploy/image_hygiene.sh`:

- Before pulling, `require_free_space` stops the release with a clear message if the filesystem holding `/var/lib/containerd` or `/var/lib/docker` has less than 4 GiB free. Set `RENTRON_MIN_FREE_GB` in the workflow environment to change the threshold.
- After the new container is healthy, `prune_rentron_images` removes `ghcr.io/themilitaryhub/rentron` images tagged `sha-<40 hex>` or `dev-sha-<40 hex>`, except the new image and the one it replaced (kept for rollback). It never forces removal, never touches other repositories' images, and cannot fail a healthy release.

The **GHCR image retention** workflow (`.github/workflows/ghcr-retention.yml`, script `tools/ghcr_retention.py`) runs every Monday at 06:17 UTC on a GitHub-hosted runner. It keeps the newest 10 production (`sha-…`) and newest 10 dev (`dev-sha-…`) image versions in the registry and deletes older ones. Each image is an OCI index whose platform and attestation manifests GHCR lists as separate **untagged** versions; deleting those would break the image. The script therefore reads every tagged index: parts of kept images are never deleted, parts of deleted images go with them, and other untagged versions are removed only when nothing references them and they are over 7 days old. If any index cannot be read, no untagged version is deleted that run. Versions with any other tag are never deleted. Because every `main` and `dev` push is deployed, each host's running image is always the newest of its family, so at least nine rollback targets remain. **Deleted registry versions cannot be recovered.** Run it manually from the Actions tab: it is a dry run unless **delete** is checked. The workflow token needs the repository to have **Admin** access in the package's *Manage Actions access* settings; without it, deletions fail with HTTP 403 and the run reports how to fix it.

The deploy workflows always run these scripts from `main`, so a change to them reaches both hosts only after it is merged to `main`.

To clean up by hand, list Rentron images with `sudo docker images ghcr.io/themilitaryhub/rentron`, confirm the running image with `sudo docker inspect -f '{{.Config.Image}}' <container>`, and remove superseded tags with `sudo docker rmi <image:tag>` (no `--force`). On December 13, 2026 maynard-doc-fed's root logical volume was also grown from 35 GB to 55 GB (`lvextend -r -L +20G /dev/fedora_maynard-doc-fed/root`, XFS online); about 23 GB remains unallocated in its volume group.

The same day, maynard-doc-vm (root filesystem 90% full, 6.1 GB free) was cleaned by hand: 10 superseded `sha-` images and an unused `:latest` tag were removed, keeping the running `sha-a15da4c…` and previous `sha-337ac9a…`. It now has about 17 GB free; its volume was not resized (about 19.5 GB remains unallocated in `ubuntu-vg`). Nothing on that host uses `:latest`; production deploys by SHA only.

## Development deployment

The separate `tmh_dev` server and `Rennybot_Dev` application are documented in [dev-server-setup.md](dev-server-setup.md). The bot runs as the `rentron-dev` Compose project on maynard-doc-fed, with its token, SQLite files, backups, and source export under `/srv/rentron-dev`. A dedicated organization runner in the `rentron-dev` group handles only `.github/workflows/deploy-dev.yml@refs/heads/main`; it does not use the Ganteva runner or any production files.

The dev release script checks that the image SHA is still the current `dev` tip, verifies the token belongs to the dev bot installed only in `tmh_dev`, makes a private state backup, replaces only the dev container, and waits for its health check. The workflow also offers manual `preflight` and `deploy` modes for the current dev SHA. Keep the runner group limited to `TheMilitaryHub/rentron` and that selected workflow. A public repository's Docker-capable self-hosted runner needs this restriction and reviewed branch changes before registration.

For dev startup alerts, create a webhook in the private `#staff-bot-operations` channel in `tmh_dev`. Store its URL only as `DISCORD_STATUS_WEBHOOK_URL` in `/srv/rentron-dev/.env`. Back up the file privately before editing it and keep it mode `600`. The next container recreation loads the setting. After deploying, look for the readiness message in that channel and compare its short SHA to the image running on `maynard-doc-fed`.

## Versioning and release notes

The first dated release heading in [CHANGELOG.md](../CHANGELOG.md) sets the version bundled into the image. Start each release on `local` with a heading of the form `## [MAJOR.MINOR.PATCH] - YYYY-MM-DD`, followed by concise bullets describing the changes. Use patch for fixes, minor for compatible features, and major for breaking releases. When several PRs make up one release, add their notes to the same entry before promotion. Keep historical entries below the newest version. An optional `## [Unreleased]` section holds work in progress and is skipped by the alerts.

Dev displays `vMAJOR.MINOR.PATCH-dev` and production displays `vMAJOR.MINOR.PATCH`. Both include the short SHA, so builds of the same version remain distinguishable. Promote the same release entry from `local` through `dev` to `main`. A startup alert shows the bundled release notes and links to the changelog at the exact image commit. Restarting the same image repeats its version and notes.

## Emoji import limits and v0.2.0 rollout

`EMOJI_IMPORT_MAX_ITEMS` controls the CSV, pasted and message item limit, including
`/importemoji`. Valid values are 1–1000; absent or invalid settings use 50
(invalid settings log a warning). The samples retain the default of 50.
Full-server imports and CSV catalog exports consider the entire discovered list.
CSV files remain limited to 64 KiB, and existing image, time, rate and Discord
capacity checks still apply.

The December 12 rollout uses separate host settings:

| Environment | Private environment file | Item limit | Rollout state |
|---|---|---|---|
| Development | `/srv/rentron-dev/.env` on maynard-doc-fed | 75 | Loaded and verified in v0.2.0-dev |
| Production | `/srv/rentron/.env` on maynard-doc-vm | 250 | Loaded and verified in v0.2.0 after PR #41 deployed |

The production environment file was privately backed up before setting the key
to 250. [PR #41](https://github.com/TheMilitaryHub/rentron/pull/41) was merged and
the [production deployment](https://github.com/TheMilitaryHub/rentron/actions/runs/49042396083)
succeeded. Read-only checks confirmed the running environment and command cog
use 250, CSV parsing accepts 250 and rejects 251, and Discord command sync
completed. The dev equivalents remained 75/76. These checks created no emoji.

For future changes, editing this file does not update an existing container.
The normal release workflow recreates the container with its environment. A plain
`docker restart` or cog reload cannot load a changed Compose environment file.

After deployment, verify the exact main SHA, successful CI/deployment, container
health and completed Discord command sync. Check only the nonsecret setting and
its parser in the running production container:

```bash
sudo docker exec -e PYTHONPATH=/app rentron-rentron-1 python -c 'import os; from utils.emoji_import import import_max_items; print("EMOJI_IMPORT_MAX_ITEMS=" + os.getenv("EMOJI_IMPORT_MAX_ITEMS", "unset")); print("effective_item_limit=" + str(import_max_items()))'
```

Both values must be 250. In TMH, `/yoink server_id:<source-ID> export_csv:true`
should return a private CSV and state the 250-item upload limit. Keep the header,
trim a populated catalog and test its private import preview; 251-item CSV,
pasted and message submissions must be rejected. Confirm before creating emoji.
Post the [staff update](emoji-csv-update-staff-post.md) only after these rollout
checks. For future releases, production merging and deployment remain separate
from preparing the PR.
