# Rentron development and VM deployment

## Branch path

Use `local` for ordinary code and push it to GitHub. Promote reviewed changes `local` → `dev` → `main` with pull requests or merges. `dev` is an integration branch for now; it does not deploy until a separate Discord test application, test server, and VM state exist. `main` publishes a GHCR image but does not deploy automatically. The exception for documentation and agent instruction files can be handled by repository administrators; GitHub's ordinary branch rules cannot safely permit direct pushes by file path alone. Keep required PR checks for code on both `dev` and `main`.

In GitHub repository **Settings → Rules → Rulesets**, create a branch ruleset targeting `dev` and `main`. Require a pull request, require the `verify` status check from **Rentron CI**, and block force pushes and deletion. If administrators need to make the stated documentation/agent-file exception, grant them ruleset bypass and use it only for those files; GitHub cannot enforce that file restriction on the bypass itself. A normal PR remains the safer way to update documentation.

The `Rentron CI` workflow runs standard-library tests and builds/imports the image without a Discord token. Its publish job runs only after checks pass on `main` and publishes `ghcr.io/themilitaryhub/rentron:sha-<40-character-commit>` and `:latest`. Production always uses a SHA tag, never `latest`.

## One-time VM preparation

These commands are for an administrator logged into `maynard-doc-vm`. Confirm the host name is `maynard-doc-vm` and that Docker Compose is available. TVP's self-hosted GitHub runner must be on this VM and allowed to run the same `sudo docker compose` commands it already uses for TVP.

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

Copy the variable names from `.env_sample`. Replace the `0` placeholders for `HOME_GUILD_ID`, `STAFF_ROLE_ID`, `STAFF_REVIEW_CHANNEL_ID`, `TICKET_CATEGORY_ID`, `TICKET_LOG_CHANNEL_ID`, `VERIFIED_ROLE_ID`, and `PENDING_ROLE_ID` with real Discord IDs. Optional numeric IDs stay `0` when unused; do not leave them blank. Leave `DISCORD_BOT_TOKEN` empty until the guided cutover. `BOT_CONTROL_HOST` stays `127.0.0.1`, `BOT_CONTROL_TOKEN` can stay empty, and `SHELL_ALLOWED_USER_ID` should stay unset. Save the file with no quotes or spaces around `=`. Keep third-party credentials empty until each integration is ready. Confirm permissions with `sudo stat -c '%a %U:%G %n' /srv/rentron/.env /srv/rentron/state` without printing the file.

The container runs as UID 10001. The image stores source under `/app`, uses `/state` as its working directory, and links `/app/data` into persistent `/state/data`. The entrypoint copies tracked default JSON files only when absent. Files created after startup and root-level SQLite databases live under `/state`. No host port is published for the control API.

## Manual production release

1. Merge the reviewed change to `main` and wait for both jobs in **Rentron CI** to succeed. Copy the full `main` commit SHA from GitHub.
2. In GitHub Actions, open **Preflight or deploy Rentron production**, select branch `main`, choose **Run workflow**, set mode **preflight**, and enter that SHA. This verifies the selected image, the real VM runner, Docker access, core IDs, and a tokenless container start. It does not connect to Discord or replace the running service. Resolve every failure before rotating the token.
3. For the first release, follow [the cutover guide](discord-cutover.md) to reset the token yourself and place it in `/srv/rentron/.env`. Run the same workflow with mode **deploy** and the tested SHA. The workflow checks the selected commit is on `main`, uses that commit's Compose file, and recreates only Rentron.
4. Check the workflow result and inspect the container on the VM:

```bash
sudo docker ps --filter name=rentron-rentron-1
sudo docker logs --tail 100 rentron-rentron-1
```

The self-hosted runner checks out the selected commit for the workflow. A healthy container requires completed command sync and a listening loopback control API, not just an `Up` status.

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

To roll back code, run the workflow in **deploy** mode with the last known good `main` SHA. Preserve `/srv/rentron/state` unless a data change requires a state restore. The newly rotated Discord token remains in `/srv/rentron/.env` throughout rollback.

## Future dev deployment

Create a separate Discord application and test server for `dev`, then add a separate Compose project, state directory, and token on the VM. Only then change workflows so merges into `dev` deploy dev automatically and merges into `main` deploy production automatically. Never share one bot token or state directory between the two instances.
