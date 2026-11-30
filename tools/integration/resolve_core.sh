#!/usr/bin/env bash
# Exact same-run handoff, optional trusted GHCR digest, verified fresh fallback.
set -euo pipefail
started=$SECONDS
mkdir -p build
folder=build/core-package
origin=local-build
if [[ -d "$folder" ]] && python3 tools/integration/package_core.py verify "$folder"; then
  origin=same-run
else
  # Only runner-owned generated paths; never execute a rejected binary.
  rm -rf -- "$folder"
  if [[ "${CORE_DIGEST:-}" =~ ^sha256:[0-9a-f]{64}$ ]] && command -v oras >/dev/null; then
    export DOCKER_CONFIG
    DOCKER_CONFIG="$(mktemp -d "$RUNNER_TEMP/core-auth.XXXXXX")"
    trap 'rm -rf -- "$DOCKER_CONFIG"' EXIT
    if printf '%s' "$GHCR_TOKEN" | oras login ghcr.io -u "$GITHUB_ACTOR" --password-stdin &&
       oras pull "ghcr.io/${GITHUB_REPOSITORY,,}-core@$CORE_DIGEST" -o "$folder" &&
       python3 tools/integration/package_core.py verify "$folder"; then
      origin=ghcr
    else
      rm -rf -- "$folder"
    fi
    rm -rf -- "$DOCKER_CONFIG"
    trap - EXIT
  fi
  if [[ "$origin" == local-build ]]; then
    mkdir -p "$folder"
    (cd sdk && CGO_ENABLED=0 GOOS=linux GOARCH=amd64 go build -trimpath -buildvcs=false -o ../build/core-package/gotham-sdk ./cmd/gotham)
    python3 tools/integration/package_core.py create "$folder"
  fi
fi
python3 tools/integration/package_core.py verify "$folder"
install -m 755 "$folder/gotham-sdk" build/gotham-sdk
printf 'Core origin=%s seconds=%s\n' "$origin" "$((SECONDS-started))" | tee -a "$GITHUB_STEP_SUMMARY"
