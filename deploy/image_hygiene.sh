# Shared image housekeeping for the release scripts. Source this file; do not run it.
#
# Each deploy pulls a ~1.3-1.7 GB SHA-tagged image and nothing removed the old
# ones, which filled maynard-doc-fed's root filesystem in December 2026. These
# helpers check free space before a pull and prune superseded Rentron images
# after a healthy deploy.
#
# Callers may set RENTRON_DOCKER to the docker command (e.g. "sudo docker").

RENTRON_IMAGE_REPO="ghcr.io/themilitaryhub/rentron"
RENTRON_MIN_FREE_GB="${RENTRON_MIN_FREE_GB:-4}"

_rentron_docker() {
  # shellcheck disable=SC2086 # RENTRON_DOCKER may intentionally be "sudo docker".
  ${RENTRON_DOCKER:-docker} "$@"
}

# Fail before pulling if any filesystem holding Docker image data is short on space.
require_free_space() {
  local min_gb=${1:-$RENTRON_MIN_FREE_GB}
  [[ "$min_gb" =~ ^[0-9]+$ ]] || { echo "Invalid minimum free space: $min_gb"; return 1; }
  local min_kb=$((min_gb * 1024 * 1024))
  local path avail_kb checked=0
  for path in ${RENTRON_DOCKER_DATA_PATHS:-/var/lib/containerd /var/lib/docker}; do
    [[ -e "$path" ]] || continue
    checked=1
    avail_kb=$(df -Pk "$path" | awk 'NR==2 {print $4}')
    if [[ -z "$avail_kb" || "$avail_kb" -lt "$min_kb" ]]; then
      echo "Not enough disk space to pull the image: $((${avail_kb:-0} / 1024)) MiB free under $path, need ${min_gb} GiB."
      echo "Remove superseded ${RENTRON_IMAGE_REPO} images or grow the filesystem, then rerun the deployment."
      return 1
    fi
  done
  [[ "$checked" == 1 ]] || echo "Warning: no Docker data path found; skipped free-space check."
  return 0
}

# Remove SHA-tagged Rentron images except the ones named. Never forces removal,
# never touches other repositories' images, and never fails the caller.
prune_rentron_images() {
  local keep=("$@") ref tag k removed=0 skipped=0
  local refs
  refs=$(_rentron_docker images --format '{{.Repository}}:{{.Tag}}' "$RENTRON_IMAGE_REPO" 2>/dev/null) || {
    echo "Warning: could not list Rentron images; skipping cleanup."
    return 0
  }
  while IFS= read -r ref; do
    [[ -n "$ref" ]] || continue
    [[ "${ref%:*}" == "$RENTRON_IMAGE_REPO" ]] || continue
    tag=${ref##*:}
    [[ "$tag" =~ ^(dev-)?sha-[0-9a-f]{40}$ ]] || continue
    for k in "${keep[@]}"; do
      [[ "$ref" == "$k" ]] && continue 2
    done
    if _rentron_docker rmi "$ref" >/dev/null 2>&1; then
      removed=$((removed + 1))
    else
      skipped=$((skipped + 1))
    fi
  done <<< "$refs"
  echo "Image cleanup: removed ${removed} superseded Rentron image(s), ${skipped} still in use or not removable."
  return 0
}
