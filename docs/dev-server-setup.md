# Set up a separate Rentron development server

The production JSON export is an inventory, not a restorable backup. Use `deploy/bootstrap_dev_server.py` to create a small test layout with fresh Discord IDs. The existing `/restore` command is not suitable for this: it copies production permission values and does not translate old role IDs in channel overwrites.

This page records the **initial bootstrap**. The larger production role and channel structure was subsequently mirrored into `tmh_dev`; see [dev-server-mirror.md](dev-server-mirror.md) and [dev-entry-gate.md](dev-entry-gate.md) before changing the current server. Do not rerun the bootstrap just to reconcile a channel mismatch.

## 1. Create the Discord resources

1. The separate **tmh_dev** server already exists; its server ID is `1580067605975269486`. Keep it invite-only.
2. The separate **Rentron Dev** application already exists; its application ID is `1580067978396049500`. Save its token privately; do not paste it in chat or GitHub.
3. On that application's Bot page, enable **Presence**, **Server Members**, and **Message Content** privileged intents. The current bot requests all three when connecting. The development app must use its own token and application ID.
   Keep **Public Bot** off if the portal allows it, so only the app owner or team can invite it.
4. Invite the dev bot only to the dev server with `bot` and `applications.commands` scopes. For initial setup in this isolated server, grant Administrator permission. The invite URL is `https://discord.com/oauth2/authorize?client_id=DEV_APPLICATION_ID&permissions=8&scope=bot%20applications.commands` with the real dev application ID substituted.

## 2. Prepare isolated VM files

Use `/srv/rentron-dev` on **maynard-doc-fed**, separate from production on maynard-doc-vm. The tokenless directories, Compose file, bootstrap script, source export, and pinned image have already been staged on maynard-doc-fed. Keep SQLite state on this host's local filesystem, not its `/mnt/containers` network mount. To recreate the directories later:

```sh
install -d -m 700 /srv/rentron-dev
install -d -m 700 -o 10001 -g 10001 /srv/rentron-dev/state /srv/rentron-dev/bootstrap
```

The private export is staged at `/srv/rentron-dev/input/source-export.json` with owner `10001:10001` and mode `600`. The runner-owned `/srv/rentron-dev/.env` has the dev bot ID and dev guild ID. Reset the **dev** bot token and enter it there as `DISCORD_BOT_TOKEN`; leave resource ID placeholders at zero until the bootstrap completes.

## 3. Review the dry run

Run this on maynard-doc-fed. Replace `DEV_SERVER_ID` with `1580067605975269486`. The commands use the image the dev bot is currently running (`:latest` is no longer published):

```sh
RENTRON_IMAGE=$(docker inspect -f '{{.Config.Image}}' rentron-dev-rentron-1)
docker run --rm --env-file /srv/rentron-dev/.env \
  --mount type=bind,src=/srv/rentron-dev/input/source-export.json,dst=/input/export.json,readonly \
  --mount type=bind,src=/srv/rentron-dev/bootstrap_dev_server.py,dst=/bootstrap.py,readonly \
  --entrypoint python "$RENTRON_IMAGE" \
  /bootstrap.py /input/export.json --guild-id DEV_SERVER_ID
```

This only reads Discord. It lists the missing resources it would create. The script refuses the production guild ID and production bot identity.

## 4. Apply to the dev server

After reviewing the dry run, run the same command with an output mount and explicit apply:

```sh
docker run --rm --env-file /srv/rentron-dev/.env \
  --mount type=bind,src=/srv/rentron-dev/input/source-export.json,dst=/input/export.json,readonly \
  --mount type=bind,src=/srv/rentron-dev/bootstrap_dev_server.py,dst=/bootstrap.py,readonly \
  --mount type=bind,src=/srv/rentron-dev/bootstrap,dst=/output \
  --entrypoint python "$RENTRON_IMAGE" \
  /bootstrap.py /input/export.json --guild-id DEV_SERVER_ID --apply --output-dir /output
```

The script creates ten zero-permission test roles and five category/channel resources. It does not copy production tickets, member overwrites, messages, administrator roles, onboarding, or AutoMod rules. It writes `dev-id-map.json` and `dev-ids.env` under `/srv/rentron-dev/bootstrap`. Rerunning reuses matching resources; duplicate names stop the operation.

Copy the values from `dev-ids.env` into the corresponding keys in `/srv/rentron-dev/.env` without creating duplicate keys. In **tmh_dev → Server Settings → Roles**, move the managed **Rennybot_Dev** role above all ten newly created roles and save. Discord may initially give them the same numeric position; the bot cannot assign a role at or above its own place in the hierarchy. Rerun the dry run to confirm that it reports no missing resources or hierarchy error. Then assign yourself the new **Staff** role. Use test accounts and dummy application data only.

## 5. Start the separate container

After the dev `.env` has the new IDs, keep its token and storage separate from production:

```sh
docker compose --env-file /srv/rentron-dev/.env -f /srv/rentron-dev/compose.yaml config --quiet
docker compose --env-file /srv/rentron-dev/.env -f /srv/rentron-dev/compose.yaml pull
docker compose --env-file /srv/rentron-dev/.env -f /srv/rentron-dev/compose.yaml up -d
docker compose --env-file /srv/rentron-dev/.env -f /srv/rentron-dev/compose.yaml ps
```

The separate Compose project is `rentron-dev`; its state lives at `/srv/rentron-dev/state` on maynard-doc-fed. Before opening the Discord gateway, its entrypoint verifies that the token belongs to application `1580067978396049500` and that the bot belongs **only** to server `1580067605975269486`. These IDs are pinned in code as well as `.env`; replacing the dev application or server requires updating the guard. The first start used a manually pinned main image. Later releases use immutable `dev-sha-<commit>` images from the `dev` branch.

## Verify the application flow

Invite a test account. Confirm the bot DMs its verification step, the application lands in `#discord-applications`, staff can open a private ticket, and approval assigns the new **Verified** and branch roles. Do not submit real identity or service documents in the development server.

## Automatic dev releases

`Rentron CI` publishes an immutable `ghcr.io/themilitaryhub/rentron:dev-sha-<full-commit>` image after a successful `dev` push. A separate `Deploy Rentron development` workflow on `main` then uses its short-lived GitHub token to pull the private GHCR package and runs the guarded release script on maynard-doc-fed. It refuses stale commits, other hosts, a production bot token, and a bot installed in any other guild. It backs up the local dev state, updates only `rentron-dev`, waits for health, and restores the prior image if the release fails.

The host's dedicated `rentronrunner` account belongs to the Docker group and owns `/srv/rentron-dev/.env`, `/srv/rentron-dev/compose.yaml`, and `/srv/rentron-dev/backups`. Its `.env` stays mode `600`. The GitHub runner is registered in the `rentron-dev` organization group, restricted to this repository and `TheMilitaryHub/rentron/.github/workflows/deploy-dev.yml@refs/heads/main`, with custom label `rentron-dev`. The unrelated Ganteva runner is not used.
