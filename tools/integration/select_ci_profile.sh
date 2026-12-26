#!/usr/bin/env bash
# CI adapter: Go SDK owns routing policy and asset proof.
set -euo pipefail
requested="${REQUESTED_PROFILE:-full}"
report="$RUNNER_TEMP/gotham-profile"
mkdir -p "$report"
if [[ "$requested" == full ]]; then
  printf '%s\n' '{"schema":1,"profile":"full","reason":"explicit/default full","release_authorized":false}' > "$report/route.json"
  echo "profile=full" >> "$GITHUB_OUTPUT"
  cat "$report/route.json" >> "$GITHUB_STEP_SUMMARY"
  exit 0
fi
if [[ "$requested" == auto ]]; then
  if python3 tools/integration/ci_route_prefilter.py "$BASE_SHA" > "$report/route.json"; then
    echo "profile=full" >> "$GITHUB_OUTPUT"
    echo full > "$report/selected.txt"
    cat "$report/route.json" >> "$GITHUB_STEP_SUMMARY"
    echo "Negative-only prefilter: no selector SDK compilation" >> "$GITHUB_STEP_SUMMARY"
    exit 0
  fi
fi
python3 tools/integration/verify_components.py
(cd sdk && go build -trimpath -o "$report/gotham" ./cmd/gotham)
if [[ "$requested" == auto ]]; then
  "$report/gotham" ci route auto "$BASE_SHA" > "$report/route.json"
else
  "$report/gotham" ci route "$requested" > "$report/route.json"
fi
selected="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["profile"])' "$report/route.json")"
case "$selected" in
  asset-build)
    # Test the actual selected source, then verify raw cold/warm/import bytes.
    (cd sdk && go test -count=1 -race ./... && go vet ./...)
    if [[ -n "${GOTHAM_CI_PROOF:-}" ]] && "$report/gotham" ci verify-asset "$GOTHAM_CI_PROOF" > "$report/asset-proof.json"; then
      cat "$report/asset-proof.json" >> "$GITHUB_STEP_SUMMARY"
    elif [[ "$requested" == auto ]]; then
      echo "No explicitly selected compatible content proof; retaining FULL validation" >> "$GITHUB_STEP_SUMMARY"
      "$report/gotham" ci route full > "$report/fallback.json"
      selected=full
    else
      echo "::error::Explicit Asset Build requires an explicitly selected compatible content proof"
      exit 1
    fi
    ;;
  full|art-production|engine-integration|apk-release) ;;
  *) echo "::error::Unknown profile $selected"; exit 1 ;;
esac
printf '%s\n' "$selected" > "$report/selected.txt"
echo "profile=$selected" >> "$GITHUB_OUTPUT"
cat "$report/route.json" >> "$GITHUB_STEP_SUMMARY"
printf '\nSelected profile: %s\n' "$selected" >> "$GITHUB_STEP_SUMMARY"
if [[ "$selected" == asset-build ]]; then
  echo "Asset-only proof passed; Blender and Godot checks deliberately not executed in this workflow. No release authorization." >> "$GITHUB_STEP_SUMMARY"
fi
