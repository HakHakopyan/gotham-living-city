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
  cd "$RUNNER_TEMP"
  archive="blender-${BLENDER_VERSION}-linux-x64.tar.xz"
  verified=0
  for base in \
    https://download.blender.org/release/Blender4.2 \
    https://mirror.clarkson.edu/blender/release/Blender4.2 \
    https://mirrors.ocf.berkeley.edu/blender/release/Blender4.2 \
    https://mirror.dotsrc.org/blender/release/Blender4.2; do
    echo "Trying published Blender mirror: $base"
    rm -f "$archive" blender.sha256
    if curl -fL --retry 2 --connect-timeout 20 --max-time 240 "$base/blender-${BLENDER_VERSION}.sha256" -o blender.sha256 && \
       curl -fL --retry 2 --connect-timeout 20 --max-time 300 "$base/$archive" -o "$archive" && \
       grep -F "$archive" blender.sha256 | sha256sum --check --strict; then
      verified=1
      break
    fi
  done
  test "$verified" = 1
  tar -xf "$archive"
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
