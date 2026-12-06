# Rentron development and VM deployment

## Branch path

Use `local` for ordinary code and push it to GitHub. Promote reviewed changes `local` → `dev` → `main` with pull requests or merges. `dev` is an integration branch for now; it does not deploy until a separate Discord test application, test server, and VM state exist. `main` publishes a GHCR image but does not deploy automatically. The exception for documentation and agent instruction files can be handled by repository administrators; GitHub's ordinary branch rules cannot safely permit direct pushes by file path alone. Keep required PR checks for code on both `dev` and `main`.

The `Rentron CI` workflow runs standard-library tests and builds/imports the image without a Discord token. Its publish job runs only after checks pass on `main` and publishes `ghcr.io/themilitaryhub/rentron:sha-<40-character-commit>` and `:latest`. Production always uses a SHA tag, never `latest`.

## One-time VM preparation

These commands are for an administrator logged into `maynard-doc-vm`. Confirm the host name is `maynard-doc-vm` and that Docker Compose is available. TVP's self-hosted GitHub runner must be on this VM and allowed to run the same `sudo docker compose` commands it already uses for TVP.

```bash
hostname -s
docker compose version
sudo install -d -m 0755 -o root -g root /srv/rentron
sudo install -d -m 0750 -o 10001 -g 10001 /srv/rentron/state
sudo touch /srv/rentron/.env
sudo chown root:root /srv/rentron/.env
sudo chmod 600 /srv/rentron/.env
sudoedit /srv/rentron/.env
```

Copy the variable names from `.env_sample`. Set `HOME_GUILD_ID`, `STAFF_ROLE_ID`, and the channel/category/role IDs for applications, verification, and tickets. Leave `DISCORD_BOT_TOKEN` empty until the guided cutover. `BOT_CONTROL_HOST` stays `127.0.0.1`, `BOT_CONTROL_TOKEN` can stay empty, and `SHELL_ALLOWED_USER_ID` should stay unset. Save the file with no quotes or spaces around `=`. Keep third-party credentials empty until each integration is ready. Confirm permissions with `sudo stat -c '%a %U:%G %n' /srv/rentron/.env /srv/rentron/state` without printing the file.

The container runs as UID 10001. The image stores source under `/app`, uses `/state` as its working directory, and links `/app/data` into persistent `/state/data`. The entrypoint copies tracked default JSON files only when absent. Files created after startup and root-level SQLite databases live under `/state`. No host port is published for the control API.

## Manual production release

1. Merge the reviewed change to `main` and wait for both jobs in **Rentron CI** to succeed. Copy the full `main` commit SHA from GitHub.
2. In GitHub Actions, open **Deploy Rentron production**, select branch `main`, choose **Run workflow**, and enter that SHA. The workflow rejects malformed or non-`main` commits, checks the host and VM prerequisites, pulls that exact image, and recreates only the `rentron` service.
3. For the first release, do not run the workflow until the Discord token has been reset and placed in `/srv/rentron/.env` using [the cutover guide](discord-cutover.md). The token step is manual.
4. Check the workflow result and inspect the container on the VM:

```bash
sudo docker compose -p rentron -f /path/to/checked-out/rentron/deploy/compose.yaml ps
sudo docker logs --tail 100 rentron-rentron-1
```

The self-hosted runner checks out the repo for the workflow, so `/path/to/checked-out/rentron` above is only needed for manual VM inspection. `sudo docker ps --filter name=rentron-rentron-1` and `sudo docker logs` work without the checkout. A healthy container requires completed command sync and a listening loopback control API, not just an `Up` status.

## Backup and rollback

Before later deploys, stop the container briefly to make a consistent state archive:

```bash
sudo docker stop rentron-rentron-1
sudo tar -C /srv/rentron -czf "/srv/rentron/rentron-state-$(date -u +%Y%m%dT%H%M%SZ).tgz" state
sudo docker start rentron-rentron-1
```

Store a copy of the archive off the VM using your normal backup system. It contains member data and potentially credentials, so restrict access. To roll back code, run the manual deploy workflow with the last known good `main` SHA. Preserve `/srv/rentron/state`; restore a state archive only when a data change requires it. The newly rotated Discord token remains in `/srv/rentron/.env` throughout rollback.

## Future dev deployment

Create a separate Discord application and test server for `dev`, then add a separate Compose project, state directory, and token on the VM. Only then change workflows so merges into `dev` deploy dev automatically and merges into `main` deploy production automatically. Never share one bot token or state directory between the two instances.
