#!/usr/bin/env bash
# Runs only on the dedicated, restricted maynard-doc-vm production runner.
set -Eeuo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/image_hygiene.sh"
RENTRON_DOCKER="sudo docker"

mode=${1:?Use preflight or deploy}
sha=${2:?Provide the current full main SHA}
[[ "$mode" == preflight || "$mode" == deploy ]] || { echo 'Invalid deployment mode'; exit 1; }
[[ "$sha" =~ ^[0-9a-f]{40}$ ]] || { echo 'Invalid release SHA'; exit 1; }
[[ $(hostname -s) == maynard-doc-vm ]] || { echo 'Wrong deployment host'; exit 1; }
[[ -f /srv/rentron/.env && -d /srv/rentron/state ]] || { echo 'Rentron host configuration is missing'; exit 1; }

git fetch --quiet origin main
[[ $(git rev-parse origin/main) == "$sha" ]] || { echo 'Release is no longer current main'; exit 1; }

image="ghcr.io/themilitaryhub/rentron:sha-${sha}"
export RENTRON_IMAGE="$image"
export RENTRON_ENV_FILE=/srv/rentron/.env
export RENTRON_STATE_DIR=/srv/rentron/state
compose="$RUNNER_TEMP/rentron-${sha}.compose.yaml"
cp deploy/compose.yaml "$compose"

require_free_space
sudo docker pull "$image"
sudo docker run --rm --env-file "$RENTRON_ENV_FILE" -e DISCORD_BOT_TOKEN= \
  --entrypoint python "$image" /app/deploy/preflight.py
sudo docker run --rm --env-file "$RENTRON_ENV_FILE" -e DISCORD_BOT_TOKEN= \
  --entrypoint python "$image" /app/utils/status_webhook.py check
sudo env RENTRON_IMAGE="$image" RENTRON_ENV_FILE="$RENTRON_ENV_FILE" \
  RENTRON_STATE_DIR="$RENTRON_STATE_DIR" \
  docker compose -p rentron -f "$compose" config --quiet

if [[ "$mode" == preflight ]]; then
  echo "Production preflight passed for ${sha:0:12}"
  exit 0
fi

old_compose="$RUNNER_TEMP/rentron-previous.compose.yaml"
sudo cp /srv/rentron/compose.yaml "$old_compose"
sudo chmod 0644 "$old_compose"
old_image=$(sudo docker inspect --format '{{.Config.Image}}' rentron-rentron-1)
[[ -n "$old_image" ]] || { echo 'Previous image is unknown'; exit 1; }

rollback() {
  trap - ERR
  echo 'Deployment failed; attempting to restore the previous image'
  sudo install -m 0644 -o root -g root "$old_compose" /srv/rentron/compose.yaml
  sudo env RENTRON_IMAGE="$old_image" RENTRON_ENV_FILE="$RENTRON_ENV_FILE" \
    RENTRON_STATE_DIR="$RENTRON_STATE_DIR" \
    docker compose -p rentron -f /srv/rentron/compose.yaml up -d --no-deps --pull never rentron || true
  exit 1
}
trap rollback ERR

sudo docker stop rentron-rentron-1
backup="/srv/rentron/backups/state-$(date -u +%Y%m%dT%H%M%SZ).tgz"
sudo tar -C /srv/rentron -czf "$backup" state
sudo chmod 0600 "$backup"
sudo install -m 0644 -o root -g root "$compose" /srv/rentron/compose.yaml
sudo env RENTRON_IMAGE="$image" RENTRON_ENV_FILE="$RENTRON_ENV_FILE" \
  RENTRON_STATE_DIR="$RENTRON_STATE_DIR" \
  docker compose -p rentron -f /srv/rentron/compose.yaml up -d --no-deps --pull never rentron

healthy=false
for attempt in $(seq 1 144); do
  status=$(sudo docker inspect --format '{{.State.Health.Status}}' rentron-rentron-1)
  if [[ "$status" == healthy ]]; then
    healthy=true
    break
  fi
  [[ "$status" != unhealthy ]] || { echo 'Rentron became unhealthy'; false; }
  sleep 5
done
[[ "$healthy" == true ]] || { echo 'Rentron did not become healthy within 12 minutes'; false; }
trap - ERR
echo "Rentron is healthy: ${sha:0:12}"
prune_rentron_images "$image" "$old_image"
sudo docker exec rentron-rentron-1 python /app/utils/status_webhook.py deploy
