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
  if [[ "${CORE_DIGEST:-}" =~ ^sha256:[0-9a-f]{64}$ || "${CORE_AUTO:-0}" == 1 ]] && command -v oras >/dev/null; then
    export DOCKER_CONFIG
    DOCKER_CONFIG="$(mktemp -d "$RUNNER_TEMP/core-auth.XXXXXX")"
    trap 'rm -rf -- "$DOCKER_CONFIG"' EXIT
    package="ghcr.io/${GITHUB_REPOSITORY,,}-core"
    digest="${CORE_DIGEST:-}"
    if printf '%s' "$GHCR_TOKEN" | oras login ghcr.io -u "$GITHUB_ACTOR" --password-stdin; then
      if [[ -z "$digest" && "${CORE_AUTO:-0}" == 1 ]]; then
        if key="$(python3 tools/integration/package_core.py key)"; then
          digest="$(oras resolve "$package:key-$key" 2>/dev/null || true)"
        fi
      fi
    else
      digest=""
    fi
    if [[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]] &&
       oras pull "$package@$digest" -o "$folder" &&
       python3 tools/integration/package_core.py verify-registry "$folder"; then
      origin=ghcr
      printf 'Core resolved immutable digest=%s\n' "$digest" | tee -a "$GITHUB_STEP_SUMMARY"
    else
      rm -rf -- "$folder"
    fi
    rm -rf -- "$DOCKER_CONFIG"
    trap - EXIT
  fi
  if [[ "$origin" == local-build ]]; then
    mkdir -p "$folder"
    python3 tools/integration/package_core.py build "$folder/gotham-sdk"
    python3 tools/integration/package_core.py create "$folder"
  fi
fi
python3 tools/integration/package_core.py verify "$folder"
install -m 755 "$folder/gotham-sdk" build/gotham-sdk
printf 'Core origin=%s seconds=%s\n' "$origin" "$((SECONDS-started))" | tee -a "$GITHUB_STEP_SUMMARY"
