#!/usr/bin/env bash
# Runs only on the restricted maynard-doc-fed development runner.
set -Eeuo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/image_hygiene.sh"

mode=${1:?Use preflight or deploy}
sha=${2:?Provide the current full dev SHA}
[[ "$mode" == preflight || "$mode" == deploy ]] || { echo 'Invalid deployment mode'; exit 1; }
[[ "$sha" =~ ^[0-9a-f]{40}$ ]] || { echo 'Invalid release SHA'; exit 1; }
[[ $(hostname -s) == maynard-doc-fed ]] || { echo 'Wrong dev deployment host'; exit 1; }

git fetch --quiet origin dev
[[ $(git rev-parse origin/dev) == "$sha" ]] || { echo 'Release is no longer current dev'; exit 1; }

root=/srv/rentron-dev
env_file="$root/.env"
state="$root/state"
compose="$root/compose.yaml"
[[ -f "$env_file" && -d "$state" && -d "$root/backups" && -f "$compose" ]] || { echo 'Dev host configuration is missing'; exit 1; }
grep -q '^RENTRON_IMAGE=' "$env_file" || { echo 'Dev image setting is missing'; exit 1; }
image="ghcr.io/themilitaryhub/rentron:dev-sha-${sha}"

require_free_space
docker pull "$image"
docker run --rm --env-file "$env_file" -e DISCORD_BOT_TOKEN= \
  --entrypoint python "$image" /app/deploy/preflight.py
docker run --rm --env-file "$env_file" \
  --entrypoint python "$image" /app/deploy/dev_entrypoint.py --check-only
env RENTRON_IMAGE="$image" docker compose --env-file "$env_file" -f "$compose" config --quiet

if [[ "$mode" == preflight ]]; then
  echo "Development preflight passed for ${sha:0:12}"
  exit 0
fi

old_image=$(docker inspect --format '{{.Config.Image}}' rentron-dev-rentron-1)
[[ -n "$old_image" ]] || { echo 'Previous dev image is unknown'; exit 1; }
workdir=$(mktemp -d "${RUNNER_TEMP:-/tmp}/rentron-dev-release.XXXXXX")
trap 'rm -rf "$workdir"' EXIT
cp "$compose" "$workdir/previous.compose.yaml"

rollback() {
  trap - ERR
  echo 'Dev deployment failed; restoring the previous image'
  cp "$workdir/previous.compose.yaml" "$compose"
  sed -i "s|^RENTRON_IMAGE=.*|RENTRON_IMAGE=${old_image}|" "$env_file"
  docker compose --env-file "$env_file" -f "$compose" up -d --no-deps --pull never rentron || true
  exit 1
}
trap rollback ERR

docker stop rentron-dev-rentron-1
stamp=$(date -u +%Y%m%dT%H%M%SZ)
docker run --rm --user 0 \
  --mount type=bind,src="$state",dst=/state,readonly \
  --mount type=bind,src="$root/backups",dst=/backups \
  --entrypoint sh "$image" -c "umask 077; tar -C /state -czf /backups/state-${stamp}.tgz ."
cp deploy/compose.dev.yaml "$compose"
sed -i "s|^RENTRON_IMAGE=.*|RENTRON_IMAGE=${image}|" "$env_file"
docker compose --env-file "$env_file" -f "$compose" up -d --no-deps --pull never rentron

healthy=false
for attempt in $(seq 1 144); do
  status=$(docker inspect --format '{{.State.Health.Status}}' rentron-dev-rentron-1)
  if [[ "$status" == healthy ]]; then
    healthy=true
    break
  fi
  [[ "$status" != unhealthy ]] || { echo 'Dev bot became unhealthy'; false; }
  sleep 5
done
[[ "$healthy" == true ]] || { echo 'Dev bot did not become healthy within 12 minutes'; false; }
trap - ERR
echo "Development bot is healthy: ${sha:0:12}"
prune_rentron_images "$image" "$old_image"
