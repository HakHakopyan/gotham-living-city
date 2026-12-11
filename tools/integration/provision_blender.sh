#!/usr/bin/env bash
# Central integration: provision independent OS libraries and verified Blender archive concurrently.
set -euo pipefail
: "${BLENDER_VERSION:?}" "${RUNNER_TEMP:?}" "${GITHUB_PATH:?}"

install_libraries() (
  set -euo pipefail
  started=$SECONDS
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends libgl1 libegl1 libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libxext6 libxxf86vm1 libgomp1
  printf 'Blender OS libraries: %ss\n' "$((SECONDS - started))"
)

fetch_blender() (
  set -euo pipefail
  started=$SECONDS
  local_script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  if [[ "${GOTHAM_EXTRACTED_CACHE:-0}" == 1 ]]; then
    extracted="$(python3 "$local_script_dir/extracted_toolchain.py" blender "$BLENDER_VERSION" "$RUNNER_TEMP")"
    cp -a "$extracted/blender-${BLENDER_VERSION}-linux-x64" "$RUNNER_TEMP/"
  else
    archive="$(python3 "$local_script_dir/toolchain.py" blender "$BLENDER_VERSION" "$RUNNER_TEMP/gotham-toolchain/blender")"
    tar -xf "$archive" -C "$RUNNER_TEMP"
  fi
  test -f "$RUNNER_TEMP/blender-${BLENDER_VERSION}-linux-x64/blender"
  printf 'Verified Blender archive and extraction: %ss\n' "$((SECONDS - started))"
)

# Distinct output locations; do not execute Blender until BOTH children succeed.
started=$SECONDS
install_libraries &
libs_pid=$!
fetch_blender &
blender_pid=$!
libs_status=0
blender_status=0
wait "$libs_pid" || libs_status=$?
wait "$blender_pid" || blender_status=$?
printf 'Blender provisioning: %ss (libraries=%s, archive=%s)\n' "$((SECONDS - started))" "$libs_status" "$blender_status"
if (( libs_status != 0 || blender_status != 0 )); then
  exit 1
fi
echo "$RUNNER_TEMP/blender-${BLENDER_VERSION}-linux-x64" >> "$GITHUB_PATH"
